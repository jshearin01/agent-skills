# Tool / Function Calling Design

Reference file for `llm-agent-architect` skill. Read this when designing tool schemas, execution loops, structured outputs, and the interface between LLMs and external systems.

---

## Core Concepts

Tools transform an LLM from a passive text generator into an active participant capable of completing real-world tasks. Every tool call is an I/O operation with real-world side effects — design accordingly.

**The tool use loop:**
```
LLM receives task + tools list
    │
    ▼
LLM decides: call tool? which tool? with what args?
    │
    ▼
Tool executes (external API, DB, code, etc.)
    │
    ▼
Result returned to LLM context
    │
    ▼
LLM evaluates result, continues or calls another tool
    │
    ▼
LLM determines task is complete → final output
```

---

## Tool Schema Design

The quality of your tool schemas directly determines tool selection accuracy. Ambiguous or overly broad schemas lead to wrong tool calls.

**Schema requirements:**
```json
{
  "name": "search_documents",
  "description": "Search the internal knowledge base for documents relevant to a query. Use this when you need to find specific information, policies, or procedures. Do NOT use for real-time data or external web content.",
  "parameters": {
    "type": "object",
    "properties": {
      "query": {
        "type": "string",
        "description": "The search query. Be specific. Use keywords from the domain."
      },
      "filter_by_date": {
        "type": "string",
        "description": "Optional ISO date string. Only return documents created after this date.",
        "format": "date"
      },
      "max_results": {
        "type": "integer",
        "description": "Number of results to return. Default 5. Max 20.",
        "default": 5,
        "maximum": 20
      }
    },
    "required": ["query"]
  }
}
```

**Schema design rules:**
1. **Name tools by action, not object:** `search_documents` not `documents`
2. **Include explicit scope:** What should this tool NOT be used for?
3. **Describe parameters precisely:** Vague descriptions cause wrong argument values
4. **Set sensible defaults:** Reduce required decision-making from the LLM
5. **Fail the schema, not the tool:** Validate args before execution; return clear error messages
6. **Limit tool sets per agent:** 10–15 tools is practical maximum before selection accuracy degrades

---

## Tool Categories

**Read tools (safe, idempotent):**
- Search/retrieve: `search_documents`, `get_user_profile`, `list_items`
- Compute: `calculate`, `parse_date`, `format_output`
- Status checks: `check_order_status`, `get_weather`

**Write tools (side-effectful — require extra care):**
- Create: `create_task`, `send_email`, `insert_record`
- Update: `update_record`, `modify_setting`
- Delete: `delete_record`, `cancel_order`

**Design principle:** Separate read and write tools. Never bundle reading and writing into one tool call. For write tools:
- Log all executions before and after
- Implement idempotency keys where possible
- Require human-in-the-loop approval for high-stakes writes
- Return confirmation of what was changed

---

## Structured Output Design

LLMs should return native schema-constrained structured outputs whenever downstream code, routers, or another agent must parse the response.

**Use structured outputs when:**
- Results feed into another system, agent, or typed function
- You need guaranteed schema compliance without brittle regex parsing
- You are routing or enforcing typed tool/handoff contracts

### Valid Strict JSON Schema Rules
When using strict grammar-constrained outputs (especially OpenAI `strict: true`), every object schema **must** satisfy:
1. `"additionalProperties": false` on every object (including nested objects)
2. Every key in `"properties"` listed in `"required"` — represent optional fields as nullable types (e.g., `["number", "null"]`)

### Provider Implementation Patterns

**OpenAI (Responses API — preferred over legacy Chat Completions):**
```python
from openai import OpenAI

client = OpenAI()

TASK_RESULT_SCHEMA = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["success", "failure", "needs_clarification"]},
        "result": {"type": "string"},
        "confidence": {"type": ["number", "null"]},  # nullable because strict requires all keys
        "next_action": {"type": "string", "enum": ["complete", "retry", "escalate"]},
    },
    "required": ["status", "result", "confidence", "next_action"],
    "additionalProperties": False,
}

response = client.responses.create(
    model="gpt-5-mini",
    input=messages,
    text={
        "format": {
            "type": "json_schema",
            "name": "task_result",
            "strict": True,
            "schema": TASK_RESULT_SCHEMA,
        }
    },
)
parsed = validate_and_parse(response.output_text)  # Or use client.responses.parse(..., text_format=TaskResult)
```

**Anthropic (Native Structured Outputs):**
```python
from anthropic import Anthropic

client = Anthropic()
response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    messages=messages,
    output_config={
        "format": {
            "type": "json_schema",
            "schema": TASK_RESULT_SCHEMA,
        }
    },
)
# Safely extract text block (skip ThinkingBlock when extended thinking is enabled)
text = "".join(b.text for b in response.content if b.type == "text")
parsed = validate_and_parse(text)
```

**Google Gemini (`google-genai` SDK with `response_schema`):**
```python
from google import genai
from google.genai import types
from pydantic import BaseModel

class TaskResult(BaseModel):
    status: str
    result: str
    confidence: float | None = None
    next_action: str

client = genai.Client()
response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=prompt,
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=TaskResult,
    ),
)
parsed = TaskResult.model_validate_json(response.text)
```

**Validation-repair loop (for semantic constraints beyond JSON syntax):**
```python
MAX_RETRIES = 3

for attempt in range(MAX_RETRIES):
    raw = llm.call(messages)
    try:
        result = validate_business_rules(raw)
        break
    except ValidationError as e:
        if attempt == MAX_RETRIES - 1:
            raise  # Escalate after exhausting retries
        messages.append({
            "role": "user",
            "content": f"Your response failed semantic validation: {e}. Fix the fields and retry."
        })
```

---

## Tool Execution Best Practices

**Timeout every external call:**
```python
async def execute_tool(tool_name, args, timeout_seconds=30):
    try:
        result = await asyncio.wait_for(
            tool_registry[tool_name](**args),
            timeout=timeout_seconds
        )
        return {"status": "success", "result": result}
    except asyncio.TimeoutError:
        return {"status": "error", "error": f"Tool {tool_name} timed out after {timeout_seconds}s"}
    except Exception as e:
        return {"status": "error", "error": str(e), "tool": tool_name}
```

**Retry with exponential backoff:**
```python
@retry(
    wait=wait_exponential(multiplier=1, min=1, max=30),
    stop=stop_after_attempt(3),
    retry=retry_if_exception_type(TransientError)
)
async def call_tool_with_retry(tool_name, args):
    return await execute_tool(tool_name, args)
```

**Return meaningful errors to the LLM:**
```json
{
  "status": "error",
  "error_type": "not_found",
  "message": "Document with ID 'abc123' does not exist. Use search_documents to find the correct ID.",
  "suggested_action": "retry_with_search"
}
```

Give the LLM enough context to self-correct. Terse error messages (`{"error": true}`) cause wasteful retry loops.

---

## Agentic Loop Design: Native Reasoning Models & Interleaved Thinking

Classic text-based ReAct (`Thought:` / `Action:` / `Observation:`) was designed before native tool calling and native reasoning models. Today:

- **Use native tool calling + native reasoning/thinking modes** instead of prompting models to emit `Thought:` / `Action:` text prefixes.
- **Interleaved thinking with tool use:** Frontier reasoning models think before issuing tool calls, inspect each tool result, and think again before deciding the next call or final response.
  - Preserve provider reasoning/thinking blocks (and cryptographic signatures where required) when passing assistant turns back during an active tool loop.
  - Never assume `response.content[0]` is a text block — filter content blocks by type (`text`, `tool_use` / `function_call`, `thinking` / `reasoning`).
  - Match reasoning effort (`low` / `medium` / `high`) to task complexity: use low/no thinking for simple routing and high thinking for multi-step debugging, planning, or synthesis.
  - Do not force `temperature=0` on reasoning models that forbid or ignore sampling parameters; omit temperature unless the model supports it.

**Loop termination conditions (always define these):**
- Task completed successfully (no pending tool calls / terminal schema emitted)
- Max iterations reached (prevent infinite loops — typically 10–25 depending on task)
- Token or cost budget exceeded
- Tool returned a terminal policy/auth error
- Human-in-the-loop approval gate triggered

**Loop iteration & budget guard:**
```python
MAX_ITERATIONS = 15  # Hard ceiling
WARN_AT = 10         # Log warning for long-running agents

for step in range(MAX_ITERATIONS):
    if step >= WARN_AT:
        logger.warning(f"Agent at step {step}/{MAX_ITERATIONS}")

    response = agent.step(context)

    if response.is_terminal:
        break

    context = update_context(context, response)
else:
    return escalate_to_human(context)
```

---

## Scaling Tool Catalogs: Deferred Tool Search & Sandboxed Harnesses

Loading 40–200 tool schemas upfront wastes tens of thousands of tokens, degrades tool-selection accuracy, and hurts cache reuse when tool sets shift. Two modern patterns solve this:

### 1. Deferred Tool Search / Progressive Loading
Keep only a small core set of tools (plus a `search_tools` / deferred-tool-loader primitive) in the static cached prefix. When the agent needs an uncommon integration (e.g., billing, Jira, CRM), it searches the catalog by capability and loads only the 2–5 matching schemas on demand.

### 2. Sandboxed Agent Harnesses & Programmatic Tool Calling (PTC)
Instead of wiring 30 narrow JSON tools and forcing an LLM round-trip for every filter, loop, or retry:
- Give the agent a **sandboxed execution environment** (isolated container, microVM like Firecracker/E2B/Modal, Cloudflare Sandboxes, or WASM/Pyodide) with filesystem + bash/Python/TypeScript execution.
- Expose domain APIs or MCP servers as typed libraries/CLIs callable from code inside the sandbox (Cloudflare Code Mode / Anthropic Programmatic Tool Calling / Task-as-Code).
- **Result:** The model writes a compact script to filter 10,000 rows, join 3 APIs, and verify outputs in a single turn — keeping raw data out of the context window and cutting token usage and latency dramatically.

---

## Tool Access Control & Agentic Security (OWASP Agentic 2026)

Every external tool output, document, webpage, or MCP tool description is **untrusted input** that can carry **indirect prompt injection**. Design against the **OWASP Top 10 for Agentic Applications (2026)** (`ASI01–ASI10`):

| Threat | Mechanism | Required Mitigation |
|--------|-----------|---------------------|
| **Goal Hijack & Indirect Prompt Injection** | Malicious instructions embedded in emails, web pages, DB rows, or tool outputs | Separate data from instructions; enforce deterministic policy checks outside the LLM before write actions |
| **Tool Misuse & Excessive Agency** | Agent calls destructive/exfiltration tools with attacker-influenced arguments | Role-based tool allowlists; split read vs. write tools; validate arguments against strict allowlists (domains, paths, IDs) |
| **Credential & Privilege Abuse** | Secrets exposed in sandbox env vars or prompts get exfiltrated via curl/logs | Never place raw long-lived secrets inside the agent sandbox; inject short-lived OAuth 2.1 / scoped tokens at an external egress proxy |
| **Sandbox Escape & RCE** | Generated code accesses host filesystem, metadata endpoints (`169.254.169.254`), or internal networks | Run code in ephemeral, rootless microVMs/containers with dropped Linux caps, default-deny egress, CPU/RAM/disk quotas, and read-only mounts |
| **MCP Tool Poisoning & Rug Pulls** | Untrusted MCP server embeds hidden prompt injections in tool descriptions or mutates schemas after approval | Pin trusted MCP servers + cryptographic hashes of tool schemas; review diffs before updating; isolate untrusted MCP servers |
| **Denial-of-Wallet / Runaway Loops** | Recursive tool loops or huge payloads spike API spend | Enforce hard caps on iterations, wall-clock timeout, per-run token/USD budget, and max tool-output size |

**Role-based tool assignment:**
```python
AGENT_TOOLS = {
    "researcher": ["search_web", "search_documents", "get_url_content"],
    "writer": ["search_documents", "format_text", "check_grammar"],
    "executor": ["create_task", "send_email", "update_record"],
    "orchestrator": ["spawn_agent", "read_agent_output", "write_result"],
}

def build_agent(role: str, **kwargs):
    return Agent(
        role=role,
        tools=[tool_registry[t] for t in AGENT_TOOLS[role]],
        **kwargs,
    )
```

---

## MCP (Model Context Protocol — `2026-07-28`)

**MCP**, governed under the **Linux Foundation's Agentic AI Foundation (AAIF)**, is the open standard connecting agents (clients/hosts) to external tools, data resources, and prompt templates (servers).

### Architecture & Transport
```
Agent Host (MCP Client)
   ├── Local stdio transport      ──→ Local CLI/dev MCP servers (same machine/sandbox)
   └── Streamable HTTP transport  ──→ Remote MCP servers (serverless/edge/enterprise)
                                      • Replaces legacy HTTP+SSE transport
                                      • Single endpoint supporting standard HTTP + optional SSE streaming
                                      • Stateless or resumable session IDs
```

### Core Capabilities (`2026-07-28` Standard)
- **Tools, Resources & Prompts:** Typed JSON Schema tools, addressable read-only resources, and reusable prompt templates.
- **OAuth 2.1 Authorization:** Standardized remote auth using OAuth 2.1, PKCE, Protected Resource Metadata (RFC 9728), and Resource Indicators (RFC 8707) for audience-scoped tokens — never share a single god-mode API key across users.
- **Tasks & Extensions:** Long-running asynchronous **Tasks** (poll/status/result for operations exceeding a single HTTP request) and modular **Extensions** (e.g., rich UI/sampling/elicitation extensions) without bloating the core spec.
- **Context-budget discipline:** Connecting 5 verbose MCP servers can dump 30K–60K tokens of tool schemas into every turn. Prefer:
  1. **Deferred tool search** over eager loading of all MCP tool schemas
  2. **Programmatic / Code Mode MCP** where agents discover and call MCP tools from sandboxed code
  3. **Simple CLIs** (`gh`, `psql`, `jq`) when an agent already has a sandboxed shell and doesn't need remote OAuth/multi-tenant brokering

### MCP Security Hardening Checklist
- [ ] Allowlist approved MCP server origins; never connect arbitrary third-party servers automatically
- [ ] Pin and hash tool definitions (`name`, `description`, `inputSchema`) to detect **rug-pull** silent schema changes
- [ ] Sanitize/treat tool outputs and descriptions as untrusted data (defend against **tool poisoning**)
- [ ] Enforce per-user OAuth 2.1 scoped tokens (never elevate privileges via a shared service token)
- [ ] Require explicit user confirmation / policy approval before state-mutating MCP tool calls

---

## Common Tool Calling Anti-Patterns

| Anti-Pattern | Problem | Fix |
|-------------|---------|-----|
| Omitting `additionalProperties: false` or optional keys in `required` under `strict: true` | Provider API rejects request with HTTP 400 | Include all properties in `required` with nullable types + `additionalProperties: false` |
| Assuming `response.content[0].text` | Crashes when reasoning/thinking models emit `ThinkingBlock` first | Filter content blocks by type (`text`, `tool_use`, `thinking`) |
| Loading 50+ MCP/JSON tools upfront | Context bloat, cache churn, poor tool accuracy | Use deferred tool search, role scoping, or sandboxed code execution |
| Running generated code on the host or with raw secrets | RCE and credential exfiltration | Use ephemeral least-privilege sandboxes + external proxy credential injection |
| No timeouts or max iteration limit | Agents hang indefinitely or burn unbounded spend | Set per-tool timeouts, iteration caps, and token/cost budgets |
| Tool returns raw stack trace or `{"error": true}` | Leaks internals or traps model in blind retries | Return concise, structured, actionable error payloads |
| Mixing read and write in one tool / no idempotency | Duplicate side effects on retry, hard to gate | Separate read/write tools; require idempotency keys and policy/HITL gates on writes |

