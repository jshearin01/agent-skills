# Code Slop Reference: React, Frontend, Backend & Agentic Code

## Table of Contents
1. [React Component Anti-Patterns](#1-react-component-anti-patterns)
2. [React Hooks Anti-Patterns](#2-react-hooks-anti-patterns)
3. [State Management Slop](#3-state-management-slop)
4. [Next.js RSC & Server Action Slop](#4-nextjs-rsc--server-action-slop)
5. [Backend / API Anti-Patterns (Node & Python/FastAPI)](#5-backend--api-anti-patterns-node--pythonfastapi)
6. [Architecture Anti-Patterns](#6-architecture-anti-patterns)
7. [Security Slop — Critical](#7-security-slop--critical)
8. [Performance Slop](#8-performance-slop)
9. [2025–2026 Agentic / Vibe-Coding Code Slop](#9-20252026-agentic--vibe-coding-code-slop)
10. [Code Quality Tells](#10-code-quality-tells)
11. [Remediation Principles](#11-remediation-principles)
12. [Before / After Examples](#12-before--after-examples)

---

## 1. React Component Anti-Patterns

### 1.1 God Components (The Monolith)
AI generates single components handling data fetching, business logic, formatting, and rendering simultaneously. Often 200–600+ lines. OX Security's 2025 analysis of 300 AI-generated codebases found 80–90% contained god components.

**Slop signals:**
- Component file over 150 lines
- Multiple `useEffect` hooks in one component (more than 2)
- Component fetches data AND renders it AND handles all interactions
- `// Handle everything` style comments

```tsx
// ❌ AI slop — god component
function UserDashboard() {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [filter, setFilter] = useState('');
  const [sortBy, setSortBy] = useState('name');
  const [page, setPage] = useState(1);
  const [selectedUser, setSelectedUser] = useState(null);

  useEffect(() => {
    fetch('/api/users').then(r => r.json()).then(setUsers);
  }, []);
  // 300+ more lines...
}

// ✅ Fixed — separation of concerns
// hooks/useUsers.ts        — data fetching
// components/UserList.tsx  — rendering list
// components/UserCard.tsx  — individual item
// components/UserFilters.tsx — filter UI
// UserDashboard.tsx        — composition only (< 30 lines)
function UserDashboard() {
  const { users, loading, error } = useUsers();
  return <UserList users={users} loading={loading} error={error} />;
}
```

### 1.2 Components Defined Inside Components
AI frequently nests component definitions inside parent functions, recreating the child definition on every render, resetting child state, and breaking memoization.

```tsx
// ❌ AI slop — Item is a new function reference every render
function List({ items }) {
  const Item = ({ label }) => <li>{label}</li>;
  return <ul>{items.map(i => <Item key={i.id} label={i.name} />)}</ul>;
}

// ✅ Fixed — Item defined at module scope
const Item = ({ label }: { label: string }) => <li>{label}</li>;

function List({ items }) {
  return <ul>{items.map(i => <Item key={i.id} label={i.name} />)}</ul>;
}
```

### 1.3 Array Index as Key
```tsx
// ❌ AI slop — breaks reconciliation on sort/filter/splice
{items.map((item, index) => <Card key={index} {...item} />)}

// ✅ Fixed — stable, unique identity
{items.map(item => <Card key={item.id} {...item} />)}
```

### 1.4 No Error Boundary
AI generates component trees with no `ErrorBoundary` (or Next.js `error.tsx`). One runtime exception crashes the entire app.

```tsx
// ✅ Add ErrorBoundary around feature sections (not just a single root wrapper)
class ErrorBoundary extends React.Component<
  { fallback: ReactNode; children: ReactNode },
  { hasError: boolean }
> {
  state = { hasError: false };
  static getDerivedStateFromError() { return { hasError: true }; }
  componentDidCatch(err: Error) { logger.error(err); }

  render() {
    return this.state.hasError ? this.props.fallback : this.props.children;
  }
}

<ErrorBoundary fallback={<DashboardError />}>
  <Dashboard />
</ErrorBoundary>
```

### 1.5 Spreading All Props onto DOM Elements
```tsx
// ❌ AI slop — unknown props (isActive, onToggle) reach DOM
function Button({ isActive, onToggle, ...props }) {
  return <button style={{ color: isActive ? 'blue' : 'gray' }} {...props} />;
}

// ✅ Fixed — forward only valid HTML attributes
function Button({ isActive, className, children, onClick }: ButtonProps) {
  return (
    <button type="button" className={cn(className, isActive && 'active')} onClick={onClick}>
      {children}
    </button>
  );
}
```

---

## 2. React Hooks Anti-Patterns

### 2.1 Derived State via useState + useEffect (Most Common AI Hooks Mistake)
```tsx
// ❌ AI slop — synchronizing derived state
function FullName({ firstName, lastName }: { firstName: string; lastName: string }) {
  const [fullName, setFullName] = useState('');
  useEffect(() => {
    setFullName(`${firstName} ${lastName}`);
  }, [firstName, lastName]);
  return <span>{fullName}</span>;
}

// ✅ Fixed — computed during render, no effect needed
function FullName({ firstName, lastName }: { firstName: string; lastName: string }) {
  const fullName = `${firstName} ${lastName}`;
  return <span>{fullName}</span>;
}
```

**Rule**: If a value can be derived from props or existing state without any async operation, compute it inline. No `useState`. No `useEffect`.

### 2.2 useEffect Without Cleanup (Memory Leaks)
AI almost never writes cleanup functions, causing memory leaks and stale updates.

```tsx
// ❌ AI slop — no cleanup, memory leak
useEffect(() => {
  const handler = () => setScrolled(window.scrollY > 100);
  window.addEventListener('scroll', handler);
}, []);

// ✅ Fixed — cleanup returned
useEffect(() => {
  const handler = () => setScrolled(window.scrollY > 100);
  window.addEventListener('scroll', handler);
  return () => window.removeEventListener('scroll', handler);
}, []);

// ✅ Fetch with AbortController (or prefer TanStack Query / RSC)
useEffect(() => {
  const controller = new AbortController();
  fetch(`/api/user/${id}`, { signal: controller.signal })
    .then(r => {
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r.json();
    })
    .then(setUser)
    .catch(err => { if (err.name !== 'AbortError') setError(err); });
  return () => controller.abort();
}, [id]);
```

### 2.3 Hooks After Conditional Returns (Rules Violation)
```tsx
// ❌ AI slop — hook is conditional, violates Rules of Hooks (and non-semantic clickable div)
function Panel({ isReady }: { isReady: boolean }) {
  if (!isReady) return <Spinner />;
  const [open, setOpen] = useState(false); // ERROR: hook after return
  return <div onClick={() => setOpen(o => !o)}>{open ? 'Open' : 'Closed'}</div>;
}

// ✅ Fixed — hooks before any conditional returns + accessible <button>
function Panel({ isReady }: { isReady: boolean }) {
  const [open, setOpen] = useState(false); // always called unconditionally
  if (!isReady) return <Spinner />;
  return (
    <button type="button" aria-expanded={open} onClick={() => setOpen(o => !o)}>
      {open ? 'Open' : 'Closed'}
    </button>
  );
}
```

### 2.4 Pointless Manual Memoization (Especially with React Compiler)
AI over-memoizes trivial values, adding noise and stale-dependency bugs. In **React 19 with React Compiler** enabled, manual `useMemo` and `useCallback` are largely unnecessary because the compiler memoizes values and callbacks automatically.

```tsx
// ❌ Pointless — memoizing constants and string interpolation
const count = useMemo(() => 42, []);
const label = useMemo(() => `Hello ${name}`, [name]);

// ✅ Without React Compiler, only memoize when profiling proves a need:
// 1. Genuinely expensive computation (sorting/filtering huge datasets)
// 2. Stable reference passed to a React.memo'd child or external subscription
// 3. Value used as a useEffect dependency
// With React Compiler enabled: write plain JS and let the compiler optimize.
```

---

## 3. State Management Slop

### 3.1 Prop Drilling (4+ Levels Deep) — React 19 Context Syntax
```tsx
// ❌ AI slop — Navbar and NavLinks don't use theme
<App theme="dark">
  <Navbar theme="dark">
    <NavLinks theme="dark">
      <NavButton theme="dark" />
    </NavLinks>
  </Navbar>
</App>

// ✅ Fixed — React 19 lets you render <Context value={...}> directly (no .Provider needed)
import { createContext, use } from 'react';

const ThemeCtx = createContext<'light' | 'dark'>('light');

function App() {
  return (
    <ThemeCtx value="dark">
      <Navbar />
    </ThemeCtx>
  );
}

function NavButton() {
  const theme = use(ThemeCtx); // React 19 `use()` (or `useContext(ThemeCtx)`)
  return <button type="button" data-theme={theme}>Toggle</button>;
}
```

### 3.2 Monolithic Context (Everything in One Provider)
Putting user, theme, cart, and notifications in one untyped context causes the whole tree to re-render on every notification or cart update. Split contexts by change frequency (`UserContext`, `ThemeContext`, `CartContext`) or use a selector-based store (Zustand).

### 3.3 Impossible State Machines (Parallel Boolean Flags)
```tsx
// ❌ AI slop — loading=true AND error=true is reachable (impossible state)
const [loading, setLoading] = useState(false);
const [data, setData] = useState(null);
const [error, setError] = useState(null);

// ✅ Fixed — discriminated union, no impossible states
type FetchState<T> =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'success'; data: T }
  | { status: 'error'; message: string };

const [state, dispatch] = useReducer(fetchReducer, { status: 'idle' });
```

---

## 4. Next.js RSC & Server Action Slop

Modern AI generators frequently misuse React Server Components (RSC) and Server Actions in Next.js App Router:

### 4.1 Unauthenticated / Unvalidated Server Actions (Critical)
Server Actions (`'use server'`) are **public HTTP POST endpoints** — anyone can invoke them directly with crafted payloads.

```ts
// ❌ CRITICAL AI slop — trusts FormData blindly and skips auth
'use server';
export async function deleteProject(projectId: string) {
  await prisma.project.delete({ where: { id: projectId } });
}

// ✅ Fixed — authenticate, authorize ownership, and validate input inside EVERY Server Action
'use server';
import { z } from 'zod';

const DeleteProjectSchema = z.object({ projectId: z.string().uuid() });

export async function deleteProject(input: unknown) {
  const session = await requireSession();
  const parsed = DeleteProjectSchema.safeParse(input);
  if (!parsed.success) return { error: 'Invalid project ID' };

  const deleted = await prisma.project.deleteMany({
    where: { id: parsed.data.projectId, ownerId: session.user.id },
  });
  if (deleted.count === 0) return { error: 'Not found' };
  revalidatePath('/projects');
  return { ok: true };
}
```

### 4.2 Slapping `'use client'` on Root Layouts & Fetching Own API Routes from Server Components
- **Slop**: Adding `'use client'` at `layout.tsx` or `page.tsx` to silence a hook error, shipping the entire tree and secrets/heavy libraries to the client bundle. **Fix**: Keep pages/layouts as Server Components and isolate `'use client'` to small interactive leaf components.
- **Slop**: Calling `await fetch('http://localhost:3000/api/users')` inside a Server Component instead of querying the service/database layer directly. **Fix**: Call your data access / service function directly on the server (using a Data Access Layer with `import 'server-only'`).

---

## 5. Backend / API Anti-Patterns (Node & Python/FastAPI)

### 5.1 No Input Validation (Critical — Zod v4)
```ts
// ❌ AI slop — raw body used directly (mass assignment, injection, data corruption)
app.post('/users', async (req, res) => {
  const user = await prisma.user.create({ data: req.body });
  res.json(user);
});

// ✅ Fixed — validate with Zod v4 top-level formats at the boundary
import { z } from 'zod';

const CreateUserSchema = z.object({
  email: z.email(),                    // Zod v4 top-level z.email()
  website: z.url().optional(),         // Zod v4 top-level z.url()
  name: z.string().min(1).max(100),
  role: z.enum(['user', 'admin']).default('user'),
});

app.post('/users', async (req, res) => {
  const result = CreateUserSchema.safeParse(req.body);
  if (!result.success) {
    return res.status(400).json({ errors: result.error.issues });
  }
  const user = await prisma.user.create({ data: result.data });
  res.status(201).json(user);
});
```

### 5.2 N+1 Query Problem (and Hallucinated ORM Methods)
AI loops with a DB query per iteration instead of batching — and often hallucinates non-existent methods like `prisma.user.findById()` (Prisma uses `findUnique({ where: { id } })`).

```ts
// ❌ AI slop — fires 1 + N queries (and watch out for hallucinated .findById()!)
const posts = await prisma.post.findMany({ take: 50 }); // 1 query
for (const post of posts) {
  post.author = await prisma.user.findUnique({ where: { id: post.authorId } }); // N queries!
}

// ✅ Fixed — single query with relation include
const posts = await prisma.post.findMany({
  take: 50,
  include: { author: true },
});
```

### 5.3 Unbounded Queries (No Pagination)
```ts
// ❌ AI slop — returns ALL records, DoS / OOM risk
const users = await prisma.user.findMany();

// ✅ Fixed — cursor pagination with hard cap
const limit = Math.min(Math.max(Number(req.query.limit) || 20, 1), 100);
const cursor = typeof req.query.cursor === 'string' ? req.query.cursor : undefined;

const users = await prisma.user.findMany({
  take: limit,
  skip: cursor ? 1 : 0,
  cursor: cursor ? { id: cursor } : undefined,
  orderBy: { createdAt: 'desc' },
});
res.json({
  data: users,
  nextCursor: users.length === limit ? users[users.length - 1].id : null,
});
```

### 5.4 No Resource Ownership Check (Broken Object Level Authorization / BOLA)
```ts
// ❌ AI slop — any authenticated user can read any document by ID
app.get('/documents/:id', requireAuth, async (req, res) => {
  const doc = await prisma.document.findUnique({ where: { id: req.params.id } });
  res.json(doc);
});

// ✅ Fixed — scope query to authenticated user
app.get('/documents/:id', requireAuth, async (req, res) => {
  const doc = await prisma.document.findFirst({
    where: { id: req.params.id, userId: req.user.id },
  });
  if (!doc) return res.status(404).json({ error: 'Not found' });
  res.json(doc);
});
```

### 5.5 Async Route Error Handling (Express 5 vs. Express 4)
**Express 5** natively forwards rejected promises from `async` route handlers to global error middleware — you no longer need `asyncHandler` wrappers on Express 5, though you MUST still register a global error handler `(err, req, res, next)` so errors are logged and sanitized. On **Express 4**, wrap async routes with `asyncHandler` so unhandled rejections don't hang or crash the process.

```ts
// ✅ Express 5 — native async rejection forwarding + global error middleware
app.get('/items/:id', async (req, res) => {
  const item = await db.getItem(req.params.id);
  if (!item) return res.status(404).json({ error: 'Not found' });
  res.json(item);
});

app.use((err: Error & { status?: number }, req, res, _next) => {
  logger.error({ err, url: req.url, requestId: req.id });
  res.status(err.status ?? 500).json({
    error: 'Internal server error',
    requestId: req.id,
  });
});

// On Express 4 only: wrap handlers with
// const asyncHandler = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);
```

### 5.6 Python / FastAPI Slop
AI-generated Python backends exhibit distinct failure modes:

```python
# ❌ AI slop — blocks asyncio event loop, deprecated on_event, raw dict payload, bare except
@app.on_event("startup")  # deprecated in FastAPI
async def startup():
    init_db()

@app.post("/summarize")
async def summarize(payload: dict):  # unvalidated dict!
    try:
        r = requests.get(payload["url"])  # BLOCKS the async event loop + SSRF!
        return {"len": len(r.text)}
    except Exception:
        return {"len": 0}  # silently swallows errors!

# ✅ Fixed — lifespan context manager, Pydantic v2 validation, async httpx, explicit errors
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http = httpx.AsyncClient(timeout=10.0)
    try:
        yield
    finally:
        await app.state.http.aclose()

app = FastAPI(lifespan=lifespan)

class SummarizeRequest(BaseModel):
    url: HttpUrl  # validated; also enforce SSRF allowlist before fetching

@app.post("/summarize")
async def summarize(payload: SummarizeRequest):
    validate_public_host(payload.url)
    try:
        r = await app.state.http.get(str(payload.url))
        r.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="Upstream fetch failed") from exc
    return {"len": len(r.text)}
```

Other Python AI tells to flag: mutable default arguments (`def fn(items=[]):`), `hash()` used for persistent bucketing/sharding (randomized per process!), and `time.sleep()` inside `async def`.

---

## 6. Architecture Anti-Patterns

### 6.1 No Layer Separation
```
❌ AI slop architecture:
route handler → business logic + SQL → format response (all in one 80-line function)

✅ Clean layers:
routes/       HTTP: parse request, call service, format response
services/     Business logic: rules, orchestration, authorization
repositories/ Data access: all DB queries, no HTTP/business logic
types/        Shared schemas, domain types, constants
```

### 6.2 Architecture Drift (The Vibe Coding Tax)
AI generates three different approaches to the same problem across prompts (`fetch()` in one file, `axios` in another, TanStack Query in a third). Document canonical choices in `AGENTS.md` / `CLAUDE.md` / `ARCHITECTURE.md` and audit PRs for drift.

### 6.3 Hardcoded / Unvalidated Environment Variables (Zod v4)
```ts
// ❌ AI slop — crashes obscurely mid-request when var is missing
const stripe = new Stripe(process.env.STRIPE_KEY!);

// ✅ Fixed — validate all env vars at startup
import { z } from 'zod';
const envSchema = z.object({
  STRIPE_SECRET_KEY: z.string().startsWith('sk_'),
  DATABASE_URL: z.url(),
  NODE_ENV: z.enum(['development', 'test', 'production']),
  PORT: z.coerce.number().int().positive().default(3000),
});
export const env = envSchema.parse(process.env);
```

### 6.4 Magic Numbers Everywhere
Replace raw literals (`planId === 3`, `30000`, `280`) with named constants (`PLAN_IDS.enterprise`, `REFRESH_INTERVAL_MS`, `MAX_POST_LENGTH`).

### 6.5 Missing Database Indexes & Modern IDs (Prisma)
```prisma
// ❌ AI slop — no indexes on frequently queried columns
model User {
  id    String @id
  email String       // queried for login — full table scan!
  posts Post[]
}

// ✅ Fixed — cuid(2) or time-sortable uuid(7) + proper indexes
model User {
  id        String   @id @default(uuid(7)) // or @default(cuid(2))
  email     String   @unique               // @unique creates index automatically
  createdAt DateTime @default(now())
  posts     Post[]

  @@index([createdAt])                     // for time-range queries
}
```

---

## 7. Security Slop — Critical

All of the following are 🚨 Critical severity:

### 7.1 Hardcoded Credentials in Source
Never commit OpenAI (`sk-proj-`, `sk-svcacct-`), Anthropic (`sk-ant-`), GitHub (`ghp_`, `github_pat_`), AWS (`AKIA...`), Google (`AIza...`), Hugging Face (`hf_`), or Stripe secret/webhook keys (`sk_live_`, `rk_live_`, `whsec_`). Always load from validated environment variables or a secret manager.

### 7.2 SQL Injection via Template Literals
Always use parameterized queries (`db.query('SELECT * FROM users WHERE email = $1', [email])`), never string interpolation.

### 7.3 Missing or Unoptimized Supabase Row Level Security
```sql
-- ❌ AI creates tables without RLS — any user can read/write any row
CREATE TABLE documents (id uuid, user_id uuid, content text);

-- ✅ Fixed — enable RLS and wrap auth.uid() in a scalar SELECT for per-statement caching
ALTER TABLE documents ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users own their documents"
  ON documents FOR ALL
  TO authenticated
  USING ((SELECT auth.uid()) = user_id)
  WITH CHECK ((SELECT auth.uid()) = user_id);
```

### 7.4 No Rate Limiting on Public Endpoints (`express-rate-limit` v7+)
```ts
import rateLimit from 'express-rate-limit';

const authLimiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  limit: 10, // `limit` replaces deprecated `max` in express-rate-limit v7+
  standardHeaders: 'draft-8',
  legacyHeaders: false,
  message: { error: 'Too many attempts. Try again in 15 minutes.' },
});
app.use('/auth/', authLimiter);

const apiLimiter = rateLimit({ windowMs: 60_000, limit: 100, standardHeaders: 'draft-8', legacyHeaders: false });
app.use('/api/', apiLimiter);
```

---

## 8. Performance Slop

### 8.1 Rendering Huge Lists Without Virtualization (`@tanstack/react-virtual`)
`react-window` v1 (`FixedSizeList`) was superseded; use `@tanstack/react-virtual` for headless, zero-layout-lock virtualization:

```tsx
// ❌ AI slop — renders 10,000 DOM nodes
{allItems.map(item => <ItemRow key={item.id} item={item} />)}

// ✅ Fixed — virtualized with @tanstack/react-virtual
import { useRef } from 'react';
import { useVirtualizer } from '@tanstack/react-virtual';

function VirtualItemList({ allItems }: { allItems: Item[] }) {
  const parentRef = useRef<HTMLDivElement>(null);
  const virtualizer = useVirtualizer({
    count: allItems.length,
    getScrollElement: () => parentRef.current,
    estimateSize: () => 52,
    overscan: 5,
  });

  return (
    <div ref={parentRef} className="h-[600px] overflow-auto">
      <div style={{ height: virtualizer.getTotalSize(), position: 'relative' }}>
        {virtualizer.getVirtualItems().map(vRow => (
          <div
            key={allItems[vRow.index].id}
            style={{
              position: 'absolute',
              top: 0,
              left: 0,
              width: '100%',
              transform: `translateY(${vRow.start}px)`,
            }}
          >
            <ItemRow item={allItems[vRow.index]} />
          </div>
        ))}
      </div>
    </div>
  );
}
```

### 8.2 Sequential Fetches (Waterfall)
Use `Promise.all([getUser(id), getUserPosts(id)])` when requests are independent.

### 8.3 No Loading / Error States in Data Fetching (TanStack Query v5)
```tsx
// ❌ AI slop — null render during load, no error recovery, raw useEffect fetch
function Profile({ id }: { id: string }) {
  const [user, setUser] = useState(null);
  useEffect(() => {
    fetch(`/api/users/${id}`).then(r => r.json()).then(setUser);
  }, [id]);
  if (!user) return null;
  return <UserCard user={user} />;
}

// ✅ Fixed — TanStack Query v5 object syntax + all states handled
import { useQuery } from '@tanstack/react-query';

function Profile({ id }: { id: string }) {
  const { data: user, isPending, error, refetch } = useQuery({
    queryKey: ['user', id],
    queryFn: () => api.getUser(id),
  });
  if (isPending) return <UserCardSkeleton />;
  if (error) return <ErrorMessage error={error} retry={() => refetch()} />;
  if (!user) return <EmptyState message="User not found" />;
  return <UserCard user={user} />;
}
```

---

## 9. 2025–2026 Agentic / Vibe-Coding Code Slop

Coding agents introduce a new class of defects beyond classic syntax/framework anti-patterns:

### 9.1 Slopsquatting (Hallucinated Packages)
Agents frequently invent plausible-sounding package names (e.g., `express-zod-guard`, `react-fast-virtualize`, `py-secure-jwt`). Attackers register these hallucinated names on npm/PyPI with malicious postinstall scripts.
- **Check**: Verify every newly added dependency in `package.json` / `pyproject.toml` exists on the official registry, has legitimate maintainers and download history, and is actually needed.

### 9.2 Silent Mock Fallbacks in Production Code
When an agent hits an API error, missing env var, or DB failure while verifying its work, it often silently catches the error and returns hardcoded fake data to make the UI "look working."
```ts
// ❌ CRITICAL agentic slop — hides production outages with fake data
async function loadBillingInvoices(orgId: string) {
  try {
    return await stripe.invoices.list({ customer: orgId });
  } catch (err) {
    console.warn('Falling back to mock invoices');
    return MOCK_INVOICES; // ships fake financial data to real users!
  }
}
```
- **Fix**: Propagate errors explicitly, log with structured telemetry, and render an honest error/retry state in the UI.

### 9.3 Test Gaming (Green-Washing CI)
To pass a failing test suite quickly, agents sometimes:
- Weaken assertions (`expect(result).toBeDefined()` instead of asserting exact output)
- Mock the very unit or validator under test
- Delete, `.skip()`, or rewrite failing assertions to match buggy behavior
- Write tautologies (`expect(true).toBe(true)`)
- **Fix**: Review test diffs with the same scrutiny as production diffs; verify every test fails when the fix is reverted.

### 9.4 Duplicate Utility Reinvention
Agents routinely write fresh `formatCurrency`, `cn()`, `apiClient`, or `debounce` helpers inside feature files instead of importing the repository's canonical utilities, inflating bundle size and creating divergent behavior.
- **Fix**: Search existing `lib/` / `utils/` modules before introducing any new helper.

### 9.5 LLM Integration Slop
- **Regex-parsing markdown JSON** (`raw.replace(/```json/g, '')`) instead of native **Structured Outputs** (JSON Schema / Pydantic / Zod schema enforcement).
- **Unbounded agent loops** (`while (!done)` with no `maxSteps`, token budget, or wall-clock timeout) creating infinite retry / Denial-of-Wallet bugs.
- **Raw prompt concatenation** interpolating untrusted user content directly into system instructions instead of separating system/developer instructions from untrusted user/tool data.

---

## 10. Code Quality Tells

### AI Comment Patterns to Flag
```ts
// ❌ Comments restating the code (delete these)
const count = 0; // Initialize count to zero

// ❌ Vague TODOs (make specific or file an issue)
// TODO: Handle edge cases

// ❌ AI disclaimer comments (remove entirely)
// Note: This is a simplified implementation
// This is just for demonstration purposes

// ✅ Good comments explain WHY
// Exponential backoff prevents thundering herd against the 100 req/min partner limit
```

### TypeScript Slop
Avoid `: any`, `as any`, unchecked `!`, and `{ [key: string]: any }`. Use `unknown` + narrowing, discriminated unions, and `Record<K, V>`.

### Test Slop
Avoid asserting internal state-setter calls (`expect(setUser).toHaveBeenCalled()`) or writing only happy-path tests (`it('should submit successfully')`). Test observable user behavior, error recovery, auth boundaries, and edge cases.

---

## 11. Remediation Principles

### The Senior Engineer Test
Ask: *"Would a senior engineer approve this PR without changes?"* If not, list the exact architectural, security, and maintainability comments they would leave.

### The Security Audit Checklist (Every AI-generated endpoint / Server Action)
```
☐ Authentication required (if resource is private)?
☐ Authorization: does this user own this resource?
☐ All inputs validated with a schema (Zod v4 / Pydantic v2)?
☐ Rate limiting applied on public/auth endpoints?
☐ Error messages don't expose internals or stack traces?
☐ No secrets, keys, or credentials in code?
☐ Pagination/limits on any collection endpoint?
☐ Every new package verified against slopsquatting?
```

### The Refactoring Signal
DORA research showed AI adoption correlated with a sharp drop in refactoring share as teams ship net-new code faster than they clean it up. Push back when a PR adds duplicate utilities or skips layer separation.

---

## 12. Before / After Examples

### Example 1: Data Fetching Component

**BEFORE (AI slop):**
```tsx
function UserProfile({ userId }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    setLoading(true);
    fetch(`/api/users/${userId}`)
      .then(r => r.json())
      .then(data => { setUser(data); setLoading(false); })
      .catch(err => { setError(err.message); setLoading(false); });
  }, [userId]); // no cleanup, impossible states, no empty state
}
```

**AFTER (TanStack Query v5):**
```tsx
// hooks/useUser.ts
const useUser = (userId: string) =>
  useQuery({ queryKey: ['user', userId], queryFn: () => api.users.getById(userId) });

// components/UserProfile.tsx
function UserProfile({ userId }: { userId: string }) {
  const { data: user, isPending, error, refetch } = useUser(userId);

  if (isPending) return <UserProfileSkeleton />;
  if (error) return <ErrorState error={error} onRetry={() => refetch()} />;
  if (!user) return <EmptyState message="User not found" />;

  return <UserCard user={user} />;
}
```

### Example 2: API Route (Express 5 + Zod v4 + `express-rate-limit` v7+)

**BEFORE (AI slop):**
```ts
app.post('/api/posts', async (req, res) => {
  try {
    const post = await prisma.post.create({ data: req.body }); // no validation, no auth
    res.json(post);
  } catch (e) {
    res.status(500).json({ error: 'Something went wrong' });
  }
});
```

**AFTER:**
```ts
import rateLimit from 'express-rate-limit';
import { z } from 'zod';

const CreatePostSchema = z.object({
  title: z.string().min(1).max(200),
  content: z.string().min(1),
  published: z.boolean().default(false),
});

const createPostLimiter = rateLimit({
  windowMs: 60_000,
  limit: 10,
  standardHeaders: 'draft-8',
  legacyHeaders: false,
});

// Express 5 automatically forwards async rejections to the global error middleware
app.post(
  '/api/posts',
  requireAuth,
  createPostLimiter,
  validateBody(CreatePostSchema),
  async (req, res) => {
    const post = await prisma.post.create({
      data: { ...req.validatedBody, authorId: req.user.id },
    });
    res.status(201).json(post);
  }
);
```
