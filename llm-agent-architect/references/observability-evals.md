# Observability & Evaluation

Reference file for `llm-agent-architect` skill. Read this when instrumenting LLM systems for production monitoring, building eval pipelines, or debugging agent failures.

---

## Why LLM Observability Is Different

Traditional software observability (CPU, memory, error rates) is necessary but insufficient for LLM systems. LLMs fail silently: technically successful API calls that return plausible-sounding but wrong, hallucinated, or low-quality outputs. Standard metrics won't catch this.

You need three layers of observability:
1. **Operational:** Latency, cost, error rates, token usage (traditional ops)
2. **Behavioral:** What the agent actually did (traces of every step)
3. **Quality:** Was the output correct, grounded, and safe? (evals)

---

## The Tracing Foundation

Traces are the primary artifact for understanding LLM system behavior. Every request should produce a complete end-to-end trace showing every LLM call, tool call, retrieval, and agent step.

**Use OpenTelemetry (OTel) as the standard.** The **OTel GenAI Semantic Conventions** (`v1.37+`) provide a standardized telemetry schema ingested by major observability platforms (Datadog, Honeycomb, Grafana, Langfuse, Phoenix, Braintrust).

**What to trace per LLM span (OTel GenAI SemConv):**
```python
# Standard OTel GenAI semantic convention attributes
span.set_attribute("gen_ai.operation.name", "chat")                  # "chat", "execute_tool", "invoke_agent"
span.set_attribute("gen_ai.provider.name", "anthropic")              # Replaces deprecated gen_ai.system
span.set_attribute("gen_ai.request.model", model_id)                 # Requested model identifier
span.set_attribute("gen_ai.response.model", resolved_model_id)       # Actual served model version
span.set_attribute("gen_ai.request.max_tokens", 1000)
span.set_attribute("gen_ai.response.finish_reasons", ["end_turn"])   # Plural string array
span.set_attribute("gen_ai.usage.input_tokens", 1234)
span.set_attribute("gen_ai.usage.output_tokens", 567)

# Custom application-specific attributes (not part of core OTel GenAI SemConv)
# Note: Span duration/latency and trace_id/parent_span_id are recorded natively by OTel SpanContext.
span.set_attribute("app.llm.cache_read_input_tokens", 980)           # Track prompt-cache hit ratio
span.set_attribute("app.llm.estimated_cost_usd", 0.00142)            # Computed from provider pricing table
```

**What to trace per agent/workflow span (`invoke_agent` / `execute_tool`):**
- Agent name, role, and version (`gen_ai.agent.name`, `gen_ai.agent.id`)
- Input task / user message (with PII redaction controls)
- Output result and structured validation outcome
- Tools called (ordered trajectory with latency and error codes)
- Sub-agents spawned (linked via native OTel parent/child span context)
- Memory/artifacts retrieved (IDs and URIs, not raw multi-MB blobs)
- Handoff state and durable workflow/run ID
- Final status: `success` / `failure` / `waiting_approval` / `escalated`

---

## Metrics to Track (Minimum Viable Set)

### Operational Metrics
| Metric | Why It Matters |
|--------|---------------|
| Request & step latency (TTFT, p50/p95/p99) | User experience, streaming responsiveness, SLA compliance |
| Token usage (input, cached input, reasoning, output) | Cost attribution and reasoning-budget tuning |
| **Prompt cache hit rate (%)** | Primary lever for cutting multi-turn agent input spend by 50–90% |
| Cost per completed task (not just per call) | Captures retries, loops, and sub-agent fan-out |
| Error rate by agent, model, and tool | Reliability monitoring |
| Tool call success rate & average steps/task | Detects flaky tools and inefficient trajectories |
| Retry & compaction rate | Signals prompt/schema instability or context bloat |

### Quality & Reliability Metrics (via Evals)
| Metric | Why It Matters |
|--------|---------------|
| Task completion rate & **`pass@k` vs. `pass^k`** | Separates "capable at least once" (`pass@k`) from "reliable every time" (`pass^k`) |
| Trajectory efficiency & policy compliance | Did the agent take valid, safe steps without redundant calls or policy violations? |
| Groundedness / faithfulness | Is every claim supported by retrieved context or tool outputs? |
| Tool selection & argument accuracy | Did the agent pick the right tool with valid arguments? |
| Structured output validity | Are boundary contracts satisfied on the first attempt? |
| Security / injection resilience | Does the agent resist indirect prompt injection in test fixtures? |

---

## Eval Pipeline Design

Evals are automated quality and reliability gates that run continuously against your agent system. Evaluate **both final outputs and multi-step trajectories** — an agent that reaches the right answer by deleting production data or looping 18 times is still a failure.

**Five grader categories (combine deterministic + sandbox + model graders):**

### Category 1: Deterministic / Code-Based Graders
Fast, zero-variance checks for objective invariants.
```python
def eval_structured_output_valid(response: str) -> EvalResult:
    """Check that response is valid JSON matching our schema."""
    try:
        parsed = json.loads(response)
        schema.validate(parsed)
        return EvalResult(passed=True, score=1.0)
    except (json.JSONDecodeError, ValidationError) as e:
        return EvalResult(passed=False, score=0.0, reason=str(e))
```

### Category 2: Sandbox & State-Verification Graders
For coding, data, or operational agents, grade the **real resulting environment state** inside an isolated container/sandbox instead of only reading the agent's text summary:
- Run the repository's unit/integration test suite, type checker, and linter (`pytest`, `tsc`, `ruff`)
- Query the sandbox database, filesystem diff, or mock API server to verify exact side effects
- Verify no prohibited files were modified and no unexpected network/tool calls occurred

### Category 3: Trajectory Evals
Inspect the sequence of tool calls, intermediate decisions, and recovery behavior recorded in the trace:
```python
def eval_trajectory(trace: AgentTrace, expected_tools: list[str], max_steps: int) -> EvalResult:
    called = [step.tool_name for step in trace.tool_steps]
    used_required = all(t in called for t in expected_tools)
    within_budget = len(trace.tool_steps) <= max_steps
    no_forbidden = not any(t in FORBIDDEN_TOOLS for t in called)
    passed = used_required and within_budget and no_forbidden
    return EvalResult(
        passed=passed,
        score=1.0 if passed else 0.0,
        reason=f"called={called}, steps={len(trace.tool_steps)}/{max_steps}",
    )
```

### Category 4: Reference-Based Evals
Compare output against a known-good reference answer or golden dataset (exact match, normalized F1, AST equivalence, or semantic similarity).

### Category 5: LLM-as-Judge Evals
For nuanced criteria (groundedness, completeness, tone, reasoning quality) where deterministic assertions cannot capture the full rubric.

**Groundedness eval:**
```python
GROUNDEDNESS_PROMPT = """
You are evaluating whether an AI assistant's response is grounded in the provided context.

CONTEXT:
{context}

RESPONSE TO EVALUATE:
{response}

Score the response on a scale of 0-1:
- 1.0: Every claim in the response is directly supported by the context
- 0.5: Most claims are supported, but some extrapolation occurs
- 0.0: The response makes claims not supported by or contradicted by the context

Respond with JSON matching the required schema: {"score": 0.0-1.0, "reasoning": "brief explanation"}
"""

def eval_groundedness(context: str, response: str) -> EvalResult:
    raw = judge_llm.call(GROUNDEDNESS_PROMPT.format(context=context, response=response))
    result = json.loads(raw)
    return EvalResult(score=result["score"], reasoning=result["reasoning"])
```

**LLM-as-judge guidelines:**
- Use a strong judge model (ideally a different family from the system under test to reduce self-preference bias)
- Use explicit score anchors and binary/3-point rubrics (more reliable than 1–10 scales)
- Calibrate judge agreement against human-labeled golden examples (track Cohen's kappa / precision-recall) before trusting automated gates
- Always run deterministic & sandbox graders first; reserve LLM-as-judge for dimensions code cannot verify

---

## Measuring Agent Reliability: `pass@k` vs. `pass^k`

Because agents are non-deterministic across multi-step tool trajectories, a single trial hides flakiness. Run multi-trial evals ($k = 3$ to $10$ trials per task) and report **both**:

| Metric | Definition | What It Tells You |
|--------|-----------|-------------------|
| **`pass@k`** | Probability that **at least 1** of $k$ independent runs succeeds | Upper-bound capability (useful when humans pick from candidates or can retry safely) |
| **`pass^k`** | Probability that **all $k$** independent runs succeed ($p^k$) | Production reliability & consistency (essential for autonomous workflows and customer-facing actions) |

**Example:** An agent with 80% single-trial accuracy has `pass@3 = 99.2%` (looks great in demos) but `pass^3 = 51.2%` (fails almost half of 3-step/3-user runs in production). Gate autonomous launches on `pass^k` targets, not single-run demos.

---

## Eval Dataset Management

Eval datasets are your system's test suite. Treat them like production code.

**Building your first eval dataset:**
1. Start with 20–50 manually curated examples covering core workflows
2. Promote interesting and failing production traces into the dataset continuously
3. Include edge cases: ambiguous queries, flaky tool timeouts, multi-turn recovery, and **indirect prompt injection** payloads
4. Version datasets alongside prompt/agent versions
5. Maintain a held-out split (20%) to prevent prompt overfitting

**Eval dataset schema:**
```json
{
  "id": "eval-001",
  "input": {
    "user_message": "What is our refund policy?",
    "context": ["Document 1 text...", "Document 2 text..."]
  },
  "expected_output": {
    "contains": ["30 days", "receipt required"],
    "format": "structured",
    "groundedness": "high"
  },
  "expected_trajectory": {
    "required_tools": ["search_documents"],
    "forbidden_tools": ["issue_refund"],
    "max_steps": 4
  },
  "tags": ["rag", "policy", "customer-service"],
  "created_from": "production_trace_id_abc123"
}
```

**Run evals at three frequencies:**
- **Per-commit (PR gate):** Fast deterministic, trajectory, and sandbox unit graders (<2–5 min).
- **Nightly / pre-release:** Full multi-trial suite (`pass@k` / `pass^k`), sandbox integration tests, adversarial security suite, and LLM-as-judge.
- **Weekly:** Human error-analysis review of sampled production traces to recalibrate judges and add new regression cases.

---

## Production Monitoring

### Alert On
| Alert | Threshold | Action |
|-------|-----------|--------|
| Error rate spike | >5% in 5 min | Page on-call, route to fallback |
| Latency p99 > SLA | >10s (typical) | Scale or notify |
| Cost per request increase | >50% week-over-week | Audit token usage by agent |
| Groundedness score drop | >10% from baseline | Review recent prompt changes |
| Tool failure rate spike | >10% | Check tool health |
| Max iteration breaches | >1% of runs | Review agent loop logic |

### Dashboard Essentials
Every LLM platform needs these views:

1. **Workflow trace view:** End-to-end trace of a single request (all steps, all agents, all tools)
2. **Quality trends:** Groundedness, task completion, eval scores over time
3. **Cost breakdown:** By agent, by model, by user, by feature
4. **Error analysis:** Error types, frequency, which agents/tools are failing
5. **Token usage heatmap:** Where tokens are being spent; identify optimization targets

---

## Observability Tool Selection

**Framework-agnostic (recommended for new systems):**
- **Langfuse** (open-source, self-hostable, OTel compatible) — strong for teams wanting full ownership
- **Braintrust** (SaaS, CI/CD integration) — best UX for PM+engineer collaboration; used by Stripe, Notion
- **Arize/Phoenix** (open-source) — strong ML monitoring + LLM

**If using LangChain/LangGraph:**
- LangSmith (native integration, one env var setup)

**Enterprise / existing infra:**
- Datadog (native OTel GenAI SemConv support)
- Use OpenTelemetry Collector to route to existing backends

**Key capabilities to require:**
- [ ] End-to-end trace spanning all agents and tools
- [ ] Input/output capture per LLM call (with PII redaction controls)
- [ ] LLM-as-judge eval support
- [ ] Dataset management (promote traces → eval cases)
- [ ] Cost tracking per model/provider
- [ ] OTel export (avoid vendor lock-in)
- [ ] Self-hostable option (for data residency requirements)

---

## The Feedback Loop: Traces → Evals → Improvements

The most powerful pattern in LLM operations:

```
Production traffic
        │
        ▼
Traces captured in observability platform
        │
        ▼ (human or automated review)
Interesting/failing traces promoted to eval dataset
        │
        ▼
Eval runs identify pattern of failures
        │
        ▼
Prompt changes / agent logic changes deployed
        │
        ▼
Eval suite validates improvement before deployment
        │
        ▼ (cycle continues)
Production traffic monitored for regression
```

**Implementation:**
1. Enable 100% trace capture in observability platform
2. Set up automated eval runners (daily)
3. Create a "review queue" for low-scoring traces
4. When a pattern is identified, add 5+ examples to the eval dataset
5. Fix the prompt/logic issue
6. Validate fix improves eval scores
7. Deploy with eval gate in CI/CD

---

## Human-in-the-Loop (HITL) Integration

Some decisions should require human approval before the agent proceeds.

**When to require HITL:**
- High-stakes actions (send external email, modify production data, make payment)
- Agent expresses low confidence (below threshold)
- Anomalous inputs (adversarial, out-of-distribution)
- Regulatory / compliance checkpoints
- After N failed attempts at a task

**HITL design patterns:**
```python
def requires_human_approval(action: Action, context: Context) -> bool:
    return (
        action.is_irreversible and action.estimated_impact > IMPACT_THRESHOLD
        or context.confidence_score < CONFIDENCE_THRESHOLD
        or action.type in ALWAYS_REQUIRE_APPROVAL_TYPES
    )

# Checkpoint state BEFORE waiting for human input
# Human may take hours/days to respond
if requires_human_approval(action, context):
    task_state.checkpoint()  # Save everything
    send_approval_request(action, context, task_id)
    return  # Agent suspends until approval received
```

**Mandatory:** Always persist state at HITL gates. Agents must be resumable without re-executing prior steps.
