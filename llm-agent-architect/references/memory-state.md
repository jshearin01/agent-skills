# Memory & State Management

Reference file for `llm-agent-architect` skill. Read this when designing how agents remember information across steps, sessions, or agent boundaries.

---

## The Core Challenge

LLMs are stateless. Every API call starts from zero. The context window is the agent's only native "memory" — everything outside it doesn't exist to the model. All persistence must be implemented by the system, not by the LLM.

```
What the LLM sees:           What actually needs to persist:
┌────────────────────┐       ┌─────────────────────────────────┐
│ System prompt      │       │ User preferences (cross-session) │
│ Injected memories  │       │ Task state & progress            │
│ Current messages   │  ←──  │ Long conversation history        │
│ Retrieved context  │       │ Learned patterns & skills        │
│ Tool outputs       │       │ Agent-to-agent handoff state     │
└────────────────────┘       └─────────────────────────────────┘
   Context Window                   External Storage
```

---

## Memory Taxonomy

### Short-Term Memory (STM) / Working Memory
- **What:** The active context window during a single agent run
- **Where:** The LLM's input prompt itself
- **Lifetime:** Single conversation or task session
- **Raw window vs. effective context:** Frontier models support **200K–1M+ tokens**, but **effective context** is much smaller than the raw limit. As irrelevant tool outputs, dead ends, and stale turns accumulate, **context rot** degrades instruction following, reasoning accuracy, and needle retrieval ("lost in the middle").
- **Management:** Prompt caching, tool-result clearing, compaction/summarization, and filesystem-as-working-memory

### Long-Term Memory (LTM)
Three biologically-inspired types:

| Type | What It Stores | Example | Storage |
|------|---------------|---------|---------|
| **Episodic** | Specific past interactions and events | "Last time user X asked about Y, we resolved it by Z" | Vector DB + metadata / structured logs |
| **Semantic** | General facts, world knowledge, domain info | User preferences, organizational policies, domain ontologies | Vector DB + relational/graph DB |
| **Procedural** | How to do things, skills, SOPs | Agent instructions (`AGENTS.md`), open **Agent Skills (`SKILL.md`)**, validated workflows | Versioned repo files or prompt/skill registry |

---

## Context Engineering: Prompt Caching, Compaction & Filesystem Memory

Modern agent harnesses optimize for **effective context quality** and **cache economics**, not just avoiding hard token overflow.

### 1. Prompt Caching (50–90% Input Cost Savings)
In multi-turn agent loops, 80–95% of input tokens are repeated prefix tokens (system instructions, tool schemas, shared repo/doc context, prior turns). Prompt caching slashes both cost (50–90% discount on cached reads) and time-to-first-token (TTFT):

```
┌───────────────────────────────────────────────────────────┐
│ IMMUTABLE PREFIX (Cacheable across turns & sessions)      │
│  1. System / developer instructions                       │
│  2. Static tool definitions (fixed order, no mid-loop     │
│     additions/removals that bust the cache)               │
│  3. Static reference docs / repository overview           │
├───────────────────────────────────────────────────────────┤
│ APPEND-ONLY CONVERSATION PREFIX (Cached incrementally)    │
│  4. Prior turns + tool calls + tool results               │
├───────────────────────────────────────────────────────────┤
│ DYNAMIC SUFFIX (Uncached — changes each call)             │
│  5. Current timestamp, ephemeral runtime state, user turn │
└───────────────────────────────────────────────────────────┘
```

**Cache-busting anti-patterns to avoid:**
- Putting dynamic timestamps, random request IDs, or rapidly mutating state at the top of the system prompt
- Reordering or dynamically mutating tool definitions every turn (use **deferred tool search** instead so the static tool-search schema stays cached)
- Rewriting earlier messages mid-loop when append-only history would preserve cache hits (only compact when the context genuinely needs pruning)

### 2. Tool-Result Clearing & Context Compaction
Tool calls (large file reads, search dumps, test logs, HTML pages) are the #1 driver of context rot.

1. **Tool-result clearing (cheapest, lowest loss):** Replace old, bulky tool outputs from completed steps with compact placeholders (e.g., `[Cleared: read_file('src/app.py') — 420 lines, already processed]`) while preserving the tool call name, arguments, and agent reasoning.
2. **Structured compaction:** When active context exceeds your effective-context threshold (e.g., 40–60% of a 200K window or a task-specific token ceiling), summarize older turns into a structured handoff block (decisions made, files modified, open blockers, verified facts, next steps) and keep recent turns verbatim.
3. **Sub-agent context isolation:** Offload noisy exploration (log scanning, codebase search, multi-page web research) to a sub-agent that returns only a distilled summary + file references.

### 3. Filesystem-as-Working-Memory
Instead of holding large intermediate artifacts, plans, or raw tool outputs in the prompt:
- Write plans (`plan.md`), structured progress checklists (`feature_list.json` / `tasks.json`), scratch notes, and large tool outputs (>2K tokens) to the workspace or object storage.
- Keep only compact pointers (file path, line range, byte size, 2-line summary) in the conversation context.
- Let the agent re-read specific slices (`sed`, `rg`, line-range `view_file`) on demand. This gives virtually unbounded working memory without context rot and survives session restarts.

---

## Memory Architecture for Production Systems

```
                        ┌─────────────────┐
                        │  Context Window  │  ← Working Memory (lean, cached)
                        │  (STM)          │
                        └────────┬────────┘
                                 │ inject / read on demand
        ┌────────────────────────┼────────────────────────┬────────────────────┐
        ▼                        ▼                        ▼                    ▼
┌──────────────┐       ┌──────────────┐       ┌──────────────────┐   ┌──────────────────┐
│  Workspace / │       │  Recall Store│       │ Archival Store   │   │  Procedural      │
│  Filesystem  │       │  (Episodic)  │       │ (Semantic)       │   │  Memory          │
│  Plans, logs │       │  Recent runs │       │ Long-term facts  │   │  AGENTS.md,      │
│  & artifacts │       │  + summaries │       │ & user prefs     │   │  Agent Skills    │
└──────────────┘       └──────────────┘       └──────────────────┘   └──────────────────┘
Local sandbox /        Key-value or           Vector DB +            Versioned files
object storage         structured DB          metadata / graph       (progressive load)
```

---

## Memory Operations (The Core Cycle)

Every memory system needs these five operations:

### 1. Encode (Store)
Decide what's worth remembering and how to represent it.
```python
# After conversation, extract memorable facts
memories = llm.extract_memories(
    conversation=recent_messages,
    instructions="Extract key facts, decisions, user preferences, and unresolved questions."
)
memory_store.insert(memories, user_id=user_id)
```

### 2. Retrieve
Surface relevant memories at query time.
```python
# Retrieval combines: semantic similarity + recency + importance
relevant = memory_store.query(
    query=current_message,
    user_id=user_id,
    top_k=5,
    recency_weight=0.3,
    importance_weight=0.3,
    similarity_weight=0.4
)
```

### 3. Update / Consolidate
Merge new experiences with existing knowledge. Prevent contradiction accumulation.
```python
manager = MemoryManager(
    instructions="Extract new facts. Update existing memories if contradicted. Merge similar memories."
)
updated = manager.process(new_conversation, existing_memories)
```

### 4. Compress (Compact / Summarize)
When working context grows past its effective threshold, clear stale tool results first, then compact older turns while preserving essential decisions and open questions.
```python
if token_count(context) > COMPACTION_THRESHOLD:
    context = clear_stale_tool_results(context, keep_recent_turns=4)

if token_count(context) > COMPACTION_THRESHOLD:
    summary = llm.summarize(
        content=context[:-RECENT_N_MESSAGES],
        instructions=(
            "Preserve all decisions, verified facts, modified file paths, "
            "open questions, and constraints. Drop raw logs and dead ends."
        ),
    )
    context = [summary_message(summary)] + context[-RECENT_N_MESSAGES:]
```

### 5. Forget (Prune)
Active forgetting prevents catastrophic interference from stale or incorrect memories.
```python
def prune_memories(memories, max_age_days=90, relevance_threshold=0.3):
    """Remove old, low-relevance, or contradicted memories."""
    return [
        m for m in memories
        if m.age_days < max_age_days
        and m.relevance_score > relevance_threshold
        and not m.is_contradicted
    ]
```

**Memory security note:** Treat untrusted user/web/document content carefully before writing to long-term memory to prevent **memory poisoning** (persistent prompt injection stored in LTM and re-triggered on future sessions). Validate, provenance-tag, and scope memories by tenant/user/role.

---

## STM Management Strategies

### Strategy A: Append-Only + Prompt Caching (Short-to-Medium Runs)
Pass the conversation history append-only so provider prompt caches hit on every turn.
- **Use when:** Sessions stay within your effective-context threshold (e.g., <60K–100K tokens)
- **Benefit:** Minimal latency and 50–90% lower input cost via cache hits

### Strategy B: Tool-Result Clearing + Sliding Window
Keep recent messages verbatim and strip bulky historical tool outputs.
- **Use when:** Heavy tool-calling agents (search, file reads, log queries)
- **Benefit:** Removes the highest-noise tokens with minimal loss of reasoning continuity

### Strategy C: Structured Compaction + Filesystem Offloading (Recommended for Long Runs)
Write large artifacts and structured progress state to disk/storage; periodically compact older turns into a structured checkpoint summary.
```
[Cached static prefix] + [Structured compaction summary of turns 1–40] + [Verbatim turns 41–50]
```
- **Use when:** Long-horizon coding, research, or multi-step operational workflows
- **Trigger compaction at:** Effective-context threshold (typically 40–60% of a 200K window, or well before latency/quality degrades on 1M-token models)

### Strategy D: Selective Agent-Managed Memory
The agent explicitly reads/writes notes or memory entries (via file tools or memory tools like `remember_this`).
- **Use when:** Long-horizon autonomous agents with clear verification loops
- **Challenge:** Combine with deterministic checkpointing so the agent cannot forget to save critical state

---

## LTM: Hot Path vs. Background Memory Formation

**Hot path (explicit/synchronous):** Agent writes to memory during the task via tool calls.
- Immediate availability for the current session
- More selective — agent decides what matters
- Risk: Adds tool call overhead and latency; agent may misjudge importance

**Background (implicit/asynchronous):** A background worker analyzes completed conversations/traces and extracts consolidated memories.
- Higher recall — systematic, not dependent on in-loop agent judgment
- Zero latency overhead during active turns
- Small lag before memories appear in subsequent sessions

**Recommended:** Use background extraction for routine episodic/semantic memories. Reserve hot-path writes for explicit user instructions ("always format reports as CSV") and durable task checkpoints.

---

## Episodic → Semantic → Procedural Consolidation

The hallmark of improving agent systems: convert specific experiences (episodic) into general facts (semantic) and reusable workflows (procedural).

```
Episodic: "On Task #1234, approach X worked for user type A"
Episodic: "On Task #5678, approach X worked for user type A"
Episodic: "On Task #9012, approach X worked for user type A"
         ↓ Background consolidation + human/eval review
Semantic:   "For user type A tasks, approach X is the reliable strategy"
Procedural: Promoted into a versioned Agent Skill (SKILL.md) or runbook
```

Always gate procedural updates with offline evals or human review so a single lucky or poisoned trajectory does not corrupt production instructions.

---

## Multi-Agent Shared Memory

When multiple agents need to share state:

**Pattern 1: Shared External Store / Workspace**
All agents read/write to a shared database or workspace. Requires clear file/key ownership or concurrency control (optimistic locking / separate `git worktrees` for coding agents).

**Pattern 2: Hierarchical Memory**
Orchestrator maintains strategic memory (goals, plan state, acceptance criteria). Workers maintain isolated task-specific contexts and write outputs to referenced artifacts.

**Pattern 3: Event / Pub-Sub Memory**
Agents emit typed events (artifact created, blocker discovered, approval granted) consumed by downstream workers or durable workflows.

**Required for all shared memory systems:**
- Strict tenant, user, agent-role, and task-ID namespacing
- Least-privilege read/write access control per role
- Provenance tracking (who wrote the memory and from what source) to defend against memory poisoning
- Conflict resolution (optimistic concurrency / versioned writes; human review for critical state)

---

## State Management & Durable Execution for Long-Running Tasks

Tasks that span minutes, hours, or multi-day human approvals should not rely on fragile in-memory loops. Use **durable execution** (Temporal, Restate, Cloudflare Workflows / Durable Objects, or checkpointed graph engines like LangGraph checkpointers) so every LLM call and tool step is durably journaled and resumable after crashes or pauses.

**State object pattern:**
```python
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class TaskState:
    task_id: str
    status: str  # pending, in_progress, waiting_approval, complete, failed
    schema_version: str = "1.0.0"

    # Progress tracking
    completed_steps: list[str] = field(default_factory=list)
    current_step: str = ""
    remaining_steps: list[str] = field(default_factory=list)

    # Results accumulation (references, not raw blobs)
    artifacts: dict[str, str] = field(default_factory=dict)  # key -> URI / file path

    # Context for resumption
    last_checkpoint_summary: str = ""  # compact resumption context

    # Metadata
    created_at: datetime | None = None
    last_updated: datetime | None = None
    error_log: list[str] = field(default_factory=list)
```

**Checkpointing rules:**
- Persist state after every side-effectful step or durable activity boundary
- Pair durable replay with **idempotency keys** on write tools so retries never duplicate external side effects
- Store large artifacts by reference (URI or file path), never inline in state JSON
- Checkpoint before every human-in-the-loop gate so workflows can sleep for hours or days at zero compute cost

---

## Context Window Budget Planning

Modern models provide 200K–1M+ raw tokens, so budget for **effective context** and **cache stability**, not merely staying under the hard API limit:

```
Example working-context budget (on a 200K–1M token model):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[Cached Static Prefix]
  System / developer prompt:       2,000–4,000 tokens
  Core tool schemas (+ search):    2,000–5,000 tokens
  Loaded Agent Skills (on demand): 1,500–4,000 tokens
[Dynamic Working Context]
  Current task + plan pointer:     1,000–2,000 tokens
  Injected LTM / retrieved slices: 4,000–12,000 tokens
  Active conversation + tool I/O:  15,000–40,000 tokens (clear stale tool outputs)
  Reasoning + output headroom:     8,000–32,000 tokens (higher for thinking models)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Target active working set:         ~35K–80K tokens (compact before quality drops)
Raw model capacity:                200K–1M+ tokens (reserve for true long-doc tasks)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## Common Memory Anti-Patterns

| Anti-Pattern | Problem | Fix |
|-------------|---------|-----|
| Assuming 1M context = no context engineering | Context rot, rising latency, higher cost, degraded recall | Manage effective context via tool clearing, compaction, and file offloading |
| Mutating prompt prefix every turn | Destroys prompt cache (5–10x higher input cost) | Keep system prompt + tool definitions static; append dynamic info at suffix |
| Naive "add-all" LTM | Contradictions accumulate, retrieval noise spikes | Consolidate, prune, and provenance-tag memories |
| Unvalidated writes to LTM from external data | Persistent memory poisoning / indirect prompt injection | Sanitize, scope by trust boundary, and separate user data from instructions |
| Storing raw blobs in state or prompts | Context bloat and slow serialization | Store artifacts on disk/object storage; pass compact references |
| In-memory loops for multi-hour/HITL tasks | Process crash loses state or replays side effects | Use durable execution + idempotent tool calls |
| Single shared memory across roles/tenants | Role contamination and cross-tenant data leaks | Namespace strictly by tenant, user, role, and task ID |

