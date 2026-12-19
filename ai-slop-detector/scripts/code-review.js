#!/usr/bin/env node
/**
 * code-review.js — AI Slop Code Pattern Detector (React / TS / Backend)
 *
 * Usage:
 *   node code-review.js <file.ts|.tsx|.js|.jsx>
 *   node code-review.js --dir ./src
 *   node code-review.js --json <file>
 *   node code-review.js --help
 *
 * Exit codes: 0=clean/low/medium, 1=high/severe, 2=critical
 */

const fs = require('fs');
const path = require('path');

const USAGE = `code-review.js — AI Slop Code Pattern Detector (React / TS / Backend)

Usage:
  node code-review.js <file.ts|.tsx|.js|.jsx>
  node code-review.js --dir <directory>
  node code-review.js --json <file>
  node code-review.js --json --dir <directory>
  node code-review.js --help | -h

Options:
  --dir     Recursively scan a directory of .ts, .tsx, .js, .jsx files
  --json    Output structured JSON report (still honors exit codes)
  --help    Show this help message and exit 0

Exit codes:
  0  Clean / Low / Medium density (no criticals)
  1  High or Severe slop density
  2  One or more Critical issues found`;

const RULES = [
  // ── React ─────────────────────────────────────────────────────────────
  {
    cat: 'React', sev: 'high',
    re: /key=\{(?:index|idx|i)\}/g,
    name: 'Array index as key',
    fix: 'Use stable unique IDs: key={item.id}',
  },
  {
    cat: 'React', sev: 'medium',
    re: /\.\.\.\s*props\s*\/>/g,
    name: 'Spreading all props onto element',
    fix: 'Destructure and forward only valid HTML/component props.',
  },

  // ── Hooks ──────────────────────────────────────────────────────────────
  {
    cat: 'Hooks', sev: 'high',
    re: /useState\([^)]*\);\s*\n\s*useEffect\s*\(\s*\(\)\s*=>\s*\{\s*\n\s*set\w+\(`/g,
    name: 'Derived state via useState + useEffect (string interpolation)',
    fix: 'Compute derived values directly during render — no useState + useEffect needed.',
  },
  {
    cat: 'Hooks', sev: 'high',
    re: /\bif\s*\([^)]+\)\s*(?:\{[^}]*\breturn\b[^}]*\}|\breturn\b[^\n;]*;?)\s*\n[\s\S]{0,200}?\buse(?:State|Effect|Memo|Callback|Ref|Reducer|Context|LayoutEffect|Transition|DeferredValue|Optimistic|ActionState)\s*\(/g,
    name: 'Hook called after conditional return (Rules of Hooks)',
    fix: 'Call all hooks unconditionally at the top of the component before any early returns.',
  },
  {
    cat: 'Hooks', sev: 'high',
    re: /\bif\s*\([^)]+\)\s*\{[^}]{0,200}\buse(?:State|Effect|Memo|Callback|Ref|Reducer|Context)\s*\(/g,
    name: 'Hook called inside conditional block (Rules of Hooks)',
    fix: 'Move the hook to the top level of the component and place the condition inside the hook or render logic.',
  },
  {
    cat: 'Hooks', sev: 'low',
    re: /useMemo\s*\(\s*\(\)\s*=>\s*`[^`]*\$\{[^}]+\}[^`]*`,/g,
    name: 'useMemo on string interpolation (unnecessary)',
    fix: 'String template literals do not need memoization (and React Compiler handles memoization automatically).',
  },
  {
    cat: 'Hooks', sev: 'low',
    re: /useMemo\s*\(\s*\(\)\s*=>\s*[\d\s+\-*/]+,\s*\[\s*\]\s*\)/g,
    name: 'useMemo on constant arithmetic (unnecessary)',
    fix: 'Move constant computations outside the component.',
  },

  // ── State ──────────────────────────────────────────────────────────────
  {
    cat: 'State', sev: 'medium',
    re: /const\s+\[(?:is)?[Ll]oading[^;]+;\s*const\s+\[(?:data|error)[^;]+;\s*const\s+\[(?:data|error)/g,
    name: 'Parallel boolean flags (impossible state machine)',
    fix: 'Use useReducer with discriminated union: { status: "idle" | "loading" | "success" | "error" }',
  },
  {
    cat: 'State', sev: 'low',
    re: /createContext\(\)/g,
    name: 'Context created without type annotation',
    fix: 'createContext<MyType | null>(null) — always type your contexts.',
  },

  // ── Backend / API ───────────────────────────────────────────────────────
  {
    cat: 'Backend', sev: 'critical',
    re: /`[^`]*\$\{req\.(body|params|query)\.\w+\}[^`]*`/g,
    name: 'User input in template literal (injection risk)',
    fix: 'Use parameterized queries. Never interpolate user input into SQL or commands.',
  },
  {
    cat: 'Backend', sev: 'high',
    re: /findMany\(\s*\)(?![^;]*take|[^;]*limit)/g,
    name: 'Unbounded findMany() — no pagination',
    fix: 'Add take/limit: findMany({ take: Math.min(limit, 100) }). Returning all records is a DoS risk.',
  },
  {
    cat: 'Backend', sev: 'high',
    re: /for\s*\((?:const|let)\s+\w+\s+of\s+\w+\)[\s\S]{0,200}await\s+(?:prisma|db|mongoose)\.\w+\./g,
    name: 'Database query inside loop (N+1 problem)',
    fix: 'Batch queries: use include/populate or collect IDs and query once with `in`.',
  },
  {
    cat: 'Backend', sev: 'medium',
    re: /'[Ss]omething went wrong'|"[Ss]omething went wrong"/g,
    name: 'Generic error message ("something went wrong")',
    fix: 'Log the real error server-side. Return an actionable error code and request ID.',
  },

  // ── Security 🚨 ─────────────────────────────────────────────────────────
  {
    cat: 'Security 🚨', sev: 'critical',
    re: /\b(?:sk-ant-[a-zA-Z0-9_-]{20,}|sk-(?:proj|svcacct)-[a-zA-Z0-9_-]{20,}|sk-[a-zA-Z0-9]{32,})\b/g,
    name: 'HARDCODED API KEY (OpenAI / Anthropic)',
    fix: 'Move to environment variable IMMEDIATELY and rotate the exposed key.',
  },
  {
    cat: 'Security 🚨', sev: 'critical',
    re: /\b(?:ghp_[a-zA-Z0-9]{36}|github_pat_[a-zA-Z0-9_]{22,})\b/g,
    name: 'HARDCODED GITHUB TOKEN',
    fix: 'Move to environment variable / CI secret and revoke the token immediately.',
  },
  {
    cat: 'Security 🚨', sev: 'critical',
    re: /\bAKIA[0-9A-Z]{16}\b/g,
    name: 'HARDCODED AWS ACCESS KEY ID',
    fix: 'Remove immediately, rotate the IAM key, and prefer short-lived OIDC / IAM roles.',
  },
  {
    cat: 'Security 🚨', sev: 'critical',
    re: /\bAIza[0-9A-Za-z_-]{35}\b/g,
    name: 'HARDCODED GOOGLE API KEY',
    fix: 'Move to environment variable, restrict the key by API/referrer/IP, and rotate if sensitive.',
  },
  {
    cat: 'Security 🚨', sev: 'critical',
    re: /\bhf_[a-zA-Z0-9]{20,}\b/g,
    name: 'HARDCODED HUGGING FACE TOKEN',
    fix: 'Move to environment variable ($HF_TOKEN) and revoke the exposed token.',
  },
  {
    cat: 'Security 🚨', sev: 'critical',
    re: /['"](?:sk_live_|rk_live_|whsec_)[a-zA-Z0-9]{20,}['"]/g,
    name: 'HARDCODED STRIPE SECRET / WEBHOOK KEY',
    fix: 'Move to environment variable IMMEDIATELY and roll the key in Stripe Dashboard.',
  },
  {
    cat: 'Security 🚨', sev: 'critical',
    re: /(?:password|secret|apiKey|api_key)\s*[=:]\s*['"][^'"]{6,}['"]/gi,
    name: 'Possible hardcoded credential',
    fix: 'Move to environment variables. Validate env vars at startup with Zod.',
  },
  {
    cat: 'Security 🚨', sev: 'critical',
    re: /`SELECT.+WHERE.+\$\{/gi,
    name: 'SQL query with template literal interpolation',
    fix: 'Use parameterized queries: db.query("SELECT ... WHERE id = $1", [id])',
  },

  // ── TypeScript ─────────────────────────────────────────────────────────
  { cat: 'TypeScript', sev: 'medium', re: /:\s*any\b/g, name: '`any` type (defeats type safety)', fix: 'Use specific types, unknown, or a discriminated union.' },
  { cat: 'TypeScript', sev: 'medium', re: /as\s+any\b/g, name: '`as any` cast', fix: 'Narrow with a type guard or fix the underlying type.' },
  { cat: 'TypeScript', sev: 'medium', re: /!\.\w+/g, name: 'Non-null assertion (!.) — potential runtime crash', fix: 'Handle null explicitly with optional chaining (?.) and a fallback.' },
  { cat: 'TypeScript', sev: 'medium', re: /\[key:\s*string\]:\s*any/g, name: 'Index signature with `any` value type', fix: 'Use Record<string, KnownType> or a discriminated union.' },

  // ── Code Quality ───────────────────────────────────────────────────────
  {
    cat: 'Code Quality', sev: 'low',
    re: /\/\/\s*(Initialize|Set|Get|Return|Declare|Define|Call|Create)\s+\w+/gi,
    name: 'Comments that restate the code',
    fix: 'Comments explain WHY, not WHAT. Delete comments that mirror the code.',
  },
  {
    cat: 'Code Quality', sev: 'low',
    re: /\/\/\s*TODO:\s*(handle|add|fix|improve)\s+edge\s+cases?/gi,
    name: 'Vague TODO: "handle edge cases"',
    fix: 'Name the specific edge case and track it in an issue.',
  },
  {
    cat: 'Code Quality', sev: 'low',
    re: /\/\/\s*Note:\s*(This|In production|For production|This is just)/gi,
    name: 'AI disclaimer comment ("Note: This is simplified...")',
    fix: 'Remove disclaimers. Either implement properly or file a tracked issue.',
  },
  {
    cat: 'Code Quality', sev: 'low',
    re: /\/\/\s*This is just for (demonstration|example|testing)/gi,
    name: 'AI demo comment ("just for demonstration")',
    fix: 'If demo code, delete it. If real code, remove the disclaimer.',
  },
  {
    cat: 'Agentic Slop', sev: 'high',
    re: /catch\s*(?:\([^)]*\))?\s*\{[^}]{0,120}\breturn\s+(?:mock|fake|dummy|sample|fallback)[A-Z]\w*/gi,
    name: 'Silent mock-data fallback in catch block',
    fix: 'Surface real errors to logs/UI instead of silently returning fake data in production.',
  },

  // ── Tests ──────────────────────────────────────────────────────────────
  {
    cat: 'Tests', sev: 'medium',
    re: /\b(?:it|test)\(\s*['"](?:should\s+)?\w+\s+successfully['"]/gi,
    name: 'Test covers happy path only ("should X successfully")',
    fix: 'Add failure cases: invalid input, network errors, auth failures, edge cases.',
  },
  {
    cat: 'Tests', sev: 'medium',
    re: /\b(?:it|test)\(\s*['"][^'"]*\bcalls\s+set[A-Z]\w*[^'"]*['"]|expect\(\s*set[A-Z]\w*\s*\)\.toHaveBeenCalled/g,
    name: 'Test verifies internal state-setter implementation details',
    fix: 'Assert user-visible behavior and outputs instead of internal React state setters.',
  },
];

/**
 * Extract balanced `{ ... }` blocks for calls like `useEffect(() => { ... }, [...])`.
 */
function extractUseEffectBlocks(content) {
  const blocks = [];
  const startRe = /\buseEffect\s*\(/g;
  let match;
  while ((match = startRe.exec(content)) !== null) {
    const callStart = match.index;
    const openBraceIdx = content.indexOf('{', startRe.lastIndex);
    if (openBraceIdx === -1) continue;
    // Ensure `{` belongs to the callback (only whitespace, params, async, => before `{`)
    const header = content.slice(startRe.lastIndex, openBraceIdx);
    if (!/^\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>\s*$|^\s*(?:async\s+)?function\b[^{]*$/.test(header)) {
      continue;
    }
    let depth = 0;
    let i = openBraceIdx;
    let inSingle = false, inDouble = false, inTemplate = false, escaped = false;
    for (; i < content.length; i++) {
      const ch = content[i];
      if (escaped) { escaped = false; continue; }
      if (ch === '\\' && (inSingle || inDouble || inTemplate)) { escaped = true; continue; }
      if (!inDouble && !inTemplate && ch === "'") { inSingle = !inSingle; continue; }
      if (!inSingle && !inTemplate && ch === '"') { inDouble = !inDouble; continue; }
      if (!inSingle && !inDouble && ch === '`') { inTemplate = !inTemplate; continue; }
      if (inSingle || inDouble || inTemplate) continue;
      if (ch === '{') depth++;
      else if (ch === '}') {
        depth--;
        if (depth === 0) {
          blocks.push({
            snippet: content.slice(callStart, Math.min(i + 1, callStart + 80)),
            body: content.slice(openBraceIdx + 1, i),
          });
          break;
        }
      }
    }
  }
  return blocks;
}

/**
 * Detect PascalCase components declared inside another PascalCase component body.
 */
function findNestedComponents(content) {
  const hits = [];
  const parentRe = /(?:^|\n)\s*(?:export\s+(?:default\s+)?)?(?:function\s+([A-Z]\w*)\s*\([^)]*\)\s*\{|const\s+([A-Z]\w*)\s*=\s*(?:\([^)]*\)|\w+)\s*=>\s*\{)/g;
  let match;
  while ((match = parentRe.exec(content)) !== null) {
    const openIdx = content.lastIndexOf('{', parentRe.lastIndex);
    if (openIdx === -1) continue;
    let depth = 0;
    let endIdx = openIdx;
    for (let i = openIdx; i < content.length; i++) {
      if (content[i] === '{') depth++;
      else if (content[i] === '}') {
        depth--;
        if (depth === 0) { endIdx = i; break; }
      }
    }
    const body = content.slice(openIdx + 1, endIdx);
    const innerRe = /(?:^|\n)[ \t]+(?:const\s+([A-Z]\w*)\s*=\s*\([^)]*\)\s*=>\s*(?:\(\s*<|<|\{[\s\S]{0,120}return\s*\(?\s*<)|function\s+([A-Z]\w*)\s*\([^)]*\)\s*\{[\s\S]{0,120}return\s*\(?\s*<)/g;
    let inner;
    while ((inner = innerRe.exec(body)) !== null) {
      hits.push(inner[0].trim().slice(0, 80));
    }
  }
  return hits;
}

/**
 * Detect Express 5 in nearest package.json (within 4 parent dirs).
 */
function isExpress5Project(filepath) {
  try {
    let cur = path.dirname(path.resolve(filepath));
    for (let i = 0; i < 4; i++) {
      const pkgPath = path.join(cur, 'package.json');
      if (fs.existsSync(pkgPath)) {
        const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf8'));
        const ver = (pkg.dependencies && pkg.dependencies.express) || (pkg.devDependencies && pkg.devDependencies.express);
        if (ver && /(?:^|\D)5\./.test(String(ver))) return true;
        return false;
      }
      const parent = path.dirname(cur);
      if (parent === cur) break;
      cur = parent;
    }
  } catch { /* ignore */ }
  return false;
}

/**
 * Check for unvalidated req.body usage without flagging Schema.safeParse(req.body) etc.
 */
function findUnvalidatedReqBody(content) {
  const hits = [];
  const lines = content.split('\n');
  const validatedInFile = /(?:safeParse|parseAsync|safeParseAsync|parse|validate|validateAsync|validateBody|zod)\s*\(\s*req\.body\b/.test(content);
  for (const line of lines) {
    if (!/\breq\.body\b/.test(line)) continue;
    // Skip comments
    if (/^\s*(?:\/\/|\*)/.test(line)) continue;
    // Skip validation calls passing req.body to a schema/validator
    if (/(?:safeParse|parseAsync|safeParseAsync|parse|validate|validateAsync|decode)\s*\(\s*req\.body\b/.test(line)) continue;
    // Skip property assignment middleware (req.body.foo = ...)
    if (/\breq\.body\.\w+\s*=/.test(line)) continue;
    // If file didn't validate req.body, or raw req.body is still passed directly into DB/response/destructuring
    if (!validatedInFile || /\b(?:data|values|set)\s*:\s*req\.body\b|\{\s*\.\.\.req\.body\b/.test(line)) {
      hits.push(line.trim().slice(0, 80));
    }
  }
  return hits;
}

/**
 * Check for unhandled async route handlers without falsely flagging asyncHandler(...) or Express 5.
 */
function findUnhandledAsyncRoutes(content, filename) {
  if (isExpress5Project(filename)) return [];
  // Express 5 explicit comment/hint or global error handler with Express 5 pattern
  if (/express\s*5/i.test(content)) return [];

  const hits = [];
  const routeRe = /async\s*\(\s*req(?:\s*:\s*[^,)]+)?\s*,\s*res(?:\s*:\s*[^,)]+)?(?:\s*,\s*next(?:\s*:\s*[^)]+)?)?\s*\)\s*=>\s*\{/g;
  let match;
  while ((match = routeRe.exec(content)) !== null) {
    const before = content.slice(Math.max(0, match.index - 40), match.index);
    // Wrapped in asyncHandler / catchAsync / wrapAsync
    if (/(?:asyncHandler|catchAsync|wrapAsync|handleAsync)\s*\(\s*$/.test(before)) continue;

    // Extract balanced handler body
    const openIdx = match.index + match[0].length - 1;
    let depth = 0;
    let endIdx = openIdx;
    for (let i = openIdx; i < content.length; i++) {
      if (content[i] === '{') depth++;
      else if (content[i] === '}') {
        depth--;
        if (depth === 0) { endIdx = i; break; }
      }
    }
    const body = content.slice(openIdx + 1, endIdx);
    if (!/\btry\s*\{/.test(body)) {
      hits.push(match[0].slice(0, 80));
    }
  }
  return hits;
}

function isRootOrEntryComponent(filename, content) {
  const base = path.basename(filename);
  if (/^(?:App|Root|Layout|RootLayout|Providers|Main|_app|layout)\.(?:jsx|tsx)$/i.test(base)) return true;
  if (/createRoot\s*\(|ReactDOM\.render\s*\(|<BrowserRouter|<RouterProvider/.test(content)) return true;
  return false;
}

function scanFile(content, filename, opts = {}) {
  const ext = path.extname(filename).slice(1);
  const issues = [];
  const lineCount = content.length === 0 ? 0 : content.split('\n').length;

  // Component file size check (aligned with 150-line threshold in references/code-slop.md)
  if (lineCount > 150 && /^(?:jsx|tsx)$/.test(ext)) {
    issues.push({
      cat: 'Component Size',
      sev: lineCount > 250 ? 'high' : 'medium',
      name: `Large component file (${lineCount} lines)`,
      fix: 'Components over 150 lines usually mix concerns. Extract hooks and sub-components.',
      count: 1,
    });
  }

  // ErrorBoundary check ONLY on root/entry/layout components (avoids spamming leaf components)
  if (!opts.dirMode && /^(?:jsx|tsx)$/.test(ext) && isRootOrEntryComponent(filename, content)) {
    if (!/ErrorBoundary/.test(content)) {
      issues.push({
        cat: 'React',
        sev: 'high',
        name: 'No ErrorBoundary found in root/layout component',
        fix: 'Wrap feature sections with ErrorBoundary (or Next.js error.tsx). One uncaught error crashes the whole tree.',
        count: 1,
      });
    }
  }

  // Nested component definitions (scoped to JSX/TSX)
  if (/^(?:jsx|tsx)$/.test(ext)) {
    const nested = findNestedComponents(content);
    if (nested.length) {
      issues.push({
        cat: 'React',
        sev: 'high',
        name: 'Component defined inside component',
        fix: 'Move child component to module scope. Inner components recreate on every render and lose state.',
        count: nested.length,
        examples: nested.slice(0, 2),
      });
    }
  }

  // useEffect cleanup checks (balanced brace parser — accurately matches `useEffect(() => { ... })`)
  const effects = extractUseEffectBlocks(content);
  const leakyListeners = [];
  const leakyIntervals = [];
  const rawFetches = [];
  for (const eff of effects) {
    const hasCleanupReturn = /\breturn\s*(?:\(\s*\)\s*=>|function\b|[a-zA-Z_$][\w$]*)/.test(eff.body);
    if (/\baddEventListener\s*\(/.test(eff.body) && !(/\bremoveEventListener\s*\(/.test(eff.body) && hasCleanupReturn)) {
      leakyListeners.push(eff.snippet);
    }
    if (/\bsetInterval\s*\(/.test(eff.body) && !(/\bclearInterval\s*\(/.test(eff.body) && hasCleanupReturn)) {
      leakyIntervals.push(eff.snippet);
    }
    if (/\bfetch\s*\(/.test(eff.body) && !/AbortController|\.abort\s*\(|cancelled|isMounted|ignore/.test(eff.body)) {
      rawFetches.push(eff.snippet);
    }
  }
  if (leakyListeners.length) {
    issues.push({
      cat: 'Hooks', sev: 'critical',
      name: 'Event listener in useEffect without cleanup',
      fix: 'Return cleanup: return () => element.removeEventListener(...)',
      count: leakyListeners.length,
      examples: leakyListeners.slice(0, 1),
    });
  }
  if (leakyIntervals.length) {
    issues.push({
      cat: 'Hooks', sev: 'critical',
      name: 'setInterval in useEffect without cleanup',
      fix: 'Return cleanup: return () => clearInterval(id)',
      count: leakyIntervals.length,
      examples: leakyIntervals.slice(0, 1),
    });
  }
  if (rawFetches.length) {
    issues.push({
      cat: 'Hooks', sev: 'high',
      name: 'Raw fetch() in useEffect (no cleanup/AbortController)',
      fix: 'Use TanStack Query/SWR, or pass an AbortController signal and abort in cleanup.',
      count: rawFetches.length,
      examples: rawFetches.slice(0, 1),
    });
  }

  // Context-aware req.body validation check
  const rawBodies = findUnvalidatedReqBody(content);
  if (rawBodies.length) {
    issues.push({
      cat: 'Backend', sev: 'critical',
      name: 'Unvalidated req.body used directly',
      fix: 'Validate all input with Zod/Valibot/Joi (e.g., Schema.safeParse(req.body)) before using.',
      count: rawBodies.length,
      examples: rawBodies.slice(0, 2),
    });
  }

  // Context-aware async route handler check
  const unhandledRoutes = findUnhandledAsyncRoutes(content, filename);
  if (unhandledRoutes.length) {
    issues.push({
      cat: 'Backend', sev: 'high',
      name: 'Async route handler without error handling (Express 4 risk)',
      fix: 'Upgrade to Express 5 (native async rejection forwarding), wrap with asyncHandler(...), or add try/catch.',
      count: unhandledRoutes.length,
      examples: unhandledRoutes.slice(0, 2),
    });
  }

  // Standard regex rules (explicitly omit `re` from issue objects)
  for (const rule of RULES) {
    const m = content.match(rule.re) || [];
    if (m.length) {
      issues.push({
        cat: rule.cat,
        sev: rule.sev,
        name: rule.name,
        fix: rule.fix,
        count: m.length,
        examples: m.slice(0, 1).map(s => s.slice(0, 80)),
      });
    }
  }

  const SEV = { critical: 15, high: 8, medium: 3, low: 1 };
  const score = issues.reduce((s, i) => s + (SEV[i.sev] || 1) * Math.min(i.count, 5), 0);
  const density = score === 0 ? 'Clean' : score < 10 ? 'Low' : score < 25 ? 'Medium' : score < 60 ? 'High' : 'Severe';
  const criticals = issues.filter(i => i.sev === 'critical').length;

  return { filename, issues, score, density, lineCount, criticals };
}

function report(r) {
  const R = '\x1b[0m', RED = '\x1b[31m', YEL = '\x1b[33m', GRN = '\x1b[32m', B = '\x1b[1m', D = '\x1b[2m', C = '\x1b[36m';
  const dc = { Clean: GRN, Low: GRN, Medium: YEL, High: RED, Severe: RED + B }[r.density];
  let o = `\n${B}═══ Code Slop Audit: ${r.filename} ═══${R}\n`;
  o += `Lines: ${r.lineCount} | Issues: ${r.issues.length} | Density: ${dc}${r.density}${R}`;
  if (r.criticals) o += ` | ${RED}${B}${r.criticals} CRITICAL${R}`;
  o += '\n\n';
  const byCat = {};
  for (const i of r.issues) (byCat[i.cat] = byCat[i.cat] || []).push(i);
  const icon = { critical: '🚨', high: '🔴', medium: '🟡', low: '🟢' };
  const ord = ['critical', 'high', 'medium', 'low'];
  for (const [cat, items] of Object.entries(byCat).sort()) {
    o += `${C}${B}${cat}${R}\n`;
    for (const i of items.sort((a, b) => ord.indexOf(a.sev) - ord.indexOf(b.sev))) {
      o += `  ${icon[i.sev] || '•'} ${i.name}${i.count > 1 ? ` ×${i.count}` : ''}\n`;
      if (i.examples?.length) o += `    ${D}e.g.: ${i.examples[0]}${R}\n`;
      o += `    ${D}→ ${i.fix}${R}\n`;
    }
    o += '\n';
  }
  const top = [...r.issues].sort((a, b) => ord.indexOf(a.sev) - ord.indexOf(b.sev)).slice(0, 3);
  if (top.length) {
    o += `${B}Priority Fixes:${R}\n`;
    top.forEach((f, i) => { o += `  ${i + 1}. [${f.sev.toUpperCase()}] ${f.name}\n     ${D}${f.fix}${R}\n`; });
  }
  return o;
}

function walk(dir) {
  const exts = ['.ts', '.tsx', '.js', '.jsx'];
  const files = [];
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    if (e.isDirectory() && !['node_modules', '.git', 'dist', 'build', '.next', 'out'].includes(e.name)) {
      walk(path.join(dir, e.name)).forEach(f => files.push(f));
    } else if (e.isFile() && exts.some(x => e.name.endsWith(x))) {
      files.push(path.join(dir, e.name));
    }
  }
  return files;
}

function main() {
  const args = process.argv.slice(2);
  if (args.includes('--help') || args.includes('-h')) {
    console.log(USAGE);
    process.exit(0);
  }
  const json = args.includes('--json');
  const dir = args.includes('--dir');
  const target = args.find(a => !a.startsWith('-'));
  if (!target) {
    console.error(USAGE);
    process.exit(1);
  }
  const files = dir ? walk(target) : [target];
  const contents = new Map();
  const results = files.map(f => {
    try {
      const content = fs.readFileSync(f, 'utf8');
      contents.set(f, content);
      return scanFile(content, f, { dirMode: dir });
    } catch (e) {
      console.error(`Error reading ${f}: ${e.message}`);
      return null;
    }
  }).filter(Boolean);

  // In --dir mode, check ErrorBoundary once at the project level if React files exist
  if (dir) {
    const reactFiles = files.filter(f => /\.(jsx|tsx)$/.test(f));
    if (reactFiles.length > 0) {
      const hasBoundary = files.some(f => /error\.(?:jsx|tsx)$/i.test(path.basename(f)) || /ErrorBoundary/.test(contents.get(f) || ''));
      if (!hasBoundary && results.length > 0) {
        const entryResult = results.find(r => isRootOrEntryComponent(r.filename, contents.get(r.filename) || '')) || results.find(r => /\.(jsx|tsx)$/.test(r.filename));
        if (entryResult) {
          entryResult.issues.push({
            cat: 'React',
            sev: 'high',
            name: 'No ErrorBoundary found anywhere in project',
            fix: 'Wrap feature sections with ErrorBoundary (or Next.js error.tsx). One uncaught error crashes the whole app.',
            count: 1,
          });
          entryResult.score += 8;
          entryResult.density = entryResult.score < 10 ? 'Low' : entryResult.score < 25 ? 'Medium' : entryResult.score < 60 ? 'High' : 'Severe';
        }
      }
    }
  }

  const hasCrit = results.some(r => r.criticals > 0);
  const hasHigh = results.some(r => ['High', 'Severe'].includes(r.density));

  if (json) {
    console.log(JSON.stringify(results, null, 2));
  } else {
    for (const r of results.filter(r => r.issues.length)) console.log(report(r));
    if (dir) {
      const total = results.reduce((s, r) => s + r.issues.length, 0);
      const crits = results.reduce((s, r) => s + r.criticals, 0);
      const hi = results.filter(r => ['High', 'Severe'].includes(r.density)).length;
      console.log(`\n\x1b[1mSummary: ${files.length} files | ${total} issues | ${crits} critical | ${hi} high/severe\x1b[0m`);
    }
  }

  process.exit(hasCrit ? 2 : hasHigh ? 1 : 0);
}

main();
