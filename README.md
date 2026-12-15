<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/gitpilot-dark.png">
    <img src="docs/images/gitpilot-light.png" width="174" alt="Gitpilot">
  </picture>
</h1>

<p align="center">
  <strong>Multi-agent software repair with regression tests and human review.</strong>
</p>

<p align="center">
  <a href="https://github.com/Dunsin1234/gitpilot/actions/workflows/ci.yml"><img alt="Gitpilot CI" src="https://github.com/Dunsin1234/gitpilot/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/Dunsin1234/gitpilot/actions/workflows/deploy.yml"><img alt="Deploy public demo" src="https://github.com/Dunsin1234/gitpilot/actions/workflows/deploy.yml/badge.svg?branch=main"></a>
  <img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-11643E">
  <img alt="LangGraph" src="https://img.shields.io/badge/LangGraph-11643E">
  <img alt="React and TypeScript" src="https://img.shields.io/badge/React-TypeScript-11643E">
</p>

<p align="center">
  <strong><a href="https://gitpilot.dunsinn.workers.dev/">Open&nbsp;live&nbsp;demo</a></strong>
   ·  <a href="https://gitpilot.dunsinn.workers.dev/repairs?saved=0">Inspect&nbsp;a&nbsp;patch</a>
   ·  <a href="https://gitpilot.dunsinn.workers.dev/agents">Agent&nbsp;graph</a>
   ·  <a href="#local-development">Run&nbsp;locally</a>
</p>

<table align="center">
  <tr>
    <td width="50%" align="center"><strong>30% → 100%</strong><br><a href="#controlled-repair-batches">Controlled repair success</a></td>
    <td width="50%" align="center"><strong>83.57% lower</strong><br><a href="#retrieval-and-queue-admission">Median retrieval latency</a></td>
  </tr>
  <tr>
    <td align="center"><strong>20.4 ms</strong><br><a href="#controlled-repair-batches">Median task submission</a></td>
    <td align="center"><strong>170</strong><br><a href="#testing">Automated tests</a></td>
  </tr>
</table>

<p align="center">
  <a href="https://gitpilot.dunsinn.workers.dev/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/images/gitpilot-overview-dark.png">
      <img src="docs/images/gitpilot-overview.png" width="100%" alt="Gitpilot Engineering Overview in Demo Mode with five saved repairs and the one-line shopping cart fix that passed six tests">
    </picture>
  </a>
</p>

## Engineering Highlights

Gitpilot retrieves relevant source code and uses [LangGraph](#from-an-issue-to-a-reviewed-patch) to coordinate analysis, planning, coding, testing and review. For controlled Python cases, a failing regression sends the patch back for debugging. A successful run leaves a diff and test evidence for a human to evaluate.

Across [two recorded sets of controlled batches](#controlled-repair-batches), successful repairs rose from **3/10 to 10/10**. The API accepted concurrent submissions in a median of 20.4 ms. Two workers finished the five concurrent jobs in 105.80 seconds. In separate [five-query experiments](#retrieval-and-queue-admission), caching reduced median retrieval latency by over 82%.

**[Explore the public demo](https://gitpilot.dunsinn.workers.dev/)** without an account. Start with the [shopping cart repair](https://gitpilot.dunsinn.workers.dev/repairs?saved=0) and expand the regression output to see why removing a fixed charge of 10 matters even for an empty cart. The [GitHub Actions pipeline](#github-actions-release-pipeline) builds the public frontend, deploys it to Cloudflare and verifies the live site.

[Feature previews](#feature-previews) · [Architecture](#architecture) · [Benchmarks](#benchmarks) · [Security](#security-and-recovery) · [Stack](#technology-stack) · [Setup](#local-development) · [Testing](#testing) · [Deployment](#production-deployment) · [Structure](#project-structure) · [Limitations](#limitations-and-next-steps)

## Feature previews

<table>
  <tr>
    <td width="50%" valign="top">
      <strong><a href="https://gitpilot.dunsinn.workers.dev/repairs?saved=3">Repair Workspace</a></strong>
      <p>Compare both sides of the interval-merging fix and inspect the recorded tests.</p>
      <a href="docs/images/repair-workspace.png"><img src="docs/images/repair-workspace.png" width="100%" alt="Saved Merge Intervals repair with the original and corrected Python code side by side"></a>
    </td>
    <td width="50%" valign="top">
      <strong><a href="https://gitpilot.dunsinn.workers.dev/repository">Repository Analysis</a></strong>
      <p>Read the illustrative diagnosis and plan beside the saved patch.</p>
      <a href="docs/images/repository-analysis.png"><img src="docs/images/repository-analysis.png" width="100%" alt="Read-only analysis showing why touching intervals stayed separate and how the patch handles them"></a>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <strong><a href="https://gitpilot.dunsinn.workers.dev/infrastructure">Infra&shy;structure</a></strong>
      <p>Trace how Redis coordinates access to Gemini across Celery workers.</p>
      <a href="docs/images/infrastructure.png"><img src="docs/images/infrastructure.png" width="100%" alt="Illustrative service map with the shared inference rate limiter selected"></a>
    </td>
    <td width="50%" valign="top">
      <strong><a href="https://gitpilot.dunsinn.workers.dev/benchmarks">Benchmarks</a></strong>
      <p>Compare batch outcomes and review historical cache timings.</p>
      <a href="docs/images/benchmarks.png"><img src="docs/images/benchmarks.png" width="100%" alt="Recorded repair outcomes, batch durations and the earlier 83.68 percent retrieval measurement"></a>
    </td>
  </tr>
</table>

### [Agent Architecture](https://gitpilot.dunsinn.workers.dev/agents)

Choose **Failed tests** and step through the graph. The supervisor routes a regression to the debugging agent, which sends feedback to the next coding attempt.

[![Gitpilot agent architecture showing the debugging step and the route back to coding](docs/images/agent-architecture.png)](docs/images/agent-architecture.png)

<details>
<summary><strong>Watch the failed-test path through the first retry</strong></summary>

![Eight steps in the public workflow explorer from analysis through testing and debugging to the second coding attempt](docs/images/agent-retry.gif)

</details>

<details>
<summary><strong>Watch the saved patch switch between unified and split views</strong></summary>

![The same Merge Intervals patch in unified and side-by-side views](docs/images/patch-views.gif)

</details>

### Execution boundaries

| Capability | Input | Result |
| --- | --- | --- |
| Public demo | Curated recordings bundled with the frontend | Interactive patches, test output, benchmark timelines, and architecture diagrams. No account or inference requests. |
| Private repository analysis | A manual issue with an optional public GitHub repository, or a public GitHub issue URL | Analysis and a plan, with the commit and selected files when repository context is available. |
| Private autonomous repair | A case ID from the [controlled catalog](benchmarks/repair_cases.py) | A queued job that ends in `awaiting_human_review` or `failed`. No automatic commits or merges. |

Cloudflare hosts the public demo. The owner runs the execution backend locally. **Gitpilot does not execute repairs against arbitrary GitHub repositories.**

## Architecture

### From an issue to a reviewed patch

Gitpilot uses two [LangGraph workflows](app/workflows/). The synchronous analysis graph ends after planning. The repair graph starts with an approved source file and its test harness, then delegates routing to a deterministic [supervisor](app/agents/supervisor.py).

```mermaid
flowchart TD
    Issue["Manual or GitHub issue"] --> Context["Optional retrieval"] --> Diagnosis["Analyze and plan"]
    Diagnosis --> Response["Return analysis and plan"]
    Case["Controlled case"] --> A["Analysis agent"] --> P["Planning agent"]
    P --> C["Coding agent"]
    C --> Valid{"Valid edits?"}
    Valid -->|Yes| T["Testing agent runs sandbox"]
    Valid -->|No| Retry{"Attempts left?"}
    T -->|Passed| Review["Review agent"] --> Gate{"Evidence valid?"}
    Gate -->|Yes| Human["Human review"]
    Gate -->|No| Failed["Failed"]
    T -->|Regression failure| Retry
    T -->|Resource or infrastructure error| Failed
    Retry -->|Yes| Debug["Debugging agent"] --> C
    Retry -->|No| Failed
```

- **Edit validation.** The [patch service](app/services/patch.py) accepts up to five structured edits. Each must target an approved file once and match exactly one original text span. It rejects ambiguous replacements and no-ops, applies edits in memory, and generates a unified diff. The original source stays unchanged.
- **Bounded iteration.** A rejected patch consumes an attempt just like a failed test. The debugging agent supplies feedback for the next coding pass. The [repair graph](app/workflows/repair.py) allows at most three coding attempts and stops immediately on infrastructure errors or resource limits.
- **Evidence before review.** The [worker](app/workers/tasks.py) requires the review state, a passing test result, exit code zero, the expected test count, and a standalone `OK` line. A model recommendation alone cannot promote a task.

### Repository retrieval and embedding reuse

```mermaid
flowchart TD
    Tree["Inspect public GitHub HEAD"]
    Tree --> Files["Path ranking · up to 40 files"]
    Files --> Chunks["Symbols or text windows"]
    Chunks --> Cache{"SQLite key hit?"}
    Cache -->|Miss| Model["FastEmbed document encoder"]
    Cache -->|Hit| Index["In-memory Qdrant"]
    Model -->|Cache vector| Index
    Query["Issue text"] --> Encoder["Query embedding"] --> Index
    Index --> Semantic["Cosine ranking"]
    Query --> Terms["Token overlap"]
    Chunks --> Terms
    Semantic --> Fusion["Reciprocal rank fusion"]
    Terms --> Fusion
    Fusion --> Excerpts["Top 8 chunks grouped by file"]
```

The [repository inspector](app/services/repository.py) clones a single branch at depth one without checking out the working tree or recursing into submodules. It reads regular Git blobs, filters supported paths and files larger than 48,000 bytes, and prioritizes paths matching issue terms. Repository code is not run during analysis.

The [chunker](app/retrieval/chunker.py) uses Python AST boundaries where possible and text windows otherwise. [Search](app/retrieval/search.py) considers at most 24 chunks per file. Combining semantic similarity with keyword overlap helps preserve exact identifiers. The initial path filter bounds indexing cost but can exclude relevant code before vector search.

The [SQLite cache](app/retrieval/cache.py) keys document vectors by a SHA-256 digest of the model name and document text. Unchanged documents can reuse embeddings across requests. Gitpilot still embeds the query and rebuilds the in-memory Qdrant collection. Eight matching chunks can yield fewer than eight files.

### Distributed repair execution and backpressure

```mermaid
sequenceDiagram
    participant UI as Owner
    participant API as FastAPI
    participant R as Redis
    participant DB as PostgreSQL
    participant W as Celery
    UI->>API: Submit case ID
    API->>API: Authenticate owner
    API->>R: Reserve budget
    alt Budget exhausted
        API-->>UI: 429 with Retry-After
    else Budget reserved and case valid
        API->>DB: Lock and count active tasks
        alt Queue full
            API-->>UI: 503 with Retry-After
        else Capacity available
            API->>DB: Insert task and event
            API->>DB: Mark queued
            API->>R: Publish ID
            API-->>UI: 202 and location
            R-->>W: Deliver task ID
            W->>DB: Claim queued task
            W->>W: Run if claimed
            W->>DB: Save result and event
            UI->>API: Poll task and events
            API->>DB: Read history
        end
    end
```

Three controls protect different resources. An accepted HTTP request may still encounter a full queue, and one repair can require several model calls.

| Control | Implementation | Behavior |
| --- | --- | --- |
| [Owner request budget](app/security/abuse.py) | Redis Lua script with a 600-second fixed window per action | Defaults to 10 repair requests and 3 analyses per window. Both analysis routes share a budget. Exhaustion returns 429. Redis failure or invalid limits return 503. |
| [Queue capacity](app/services/task_store.py) | PostgreSQL transaction advisory lock, `READ COMMITTED`, five-second lock timeout | Counts `pending`, `queued` and `running` together. Checking capacity and inserting the pending task share a transaction. Default capacity is 10. A full queue returns 503 with a 10-second retry hint. |
| [Inference pacing](app/services/rate_limiter.py) | One expiring Redis key shared by participating processes | A positive `GEMINI_RPM_LIMIT` spaces model request starts. Zero disables this optional limiter. A configured limiter fails closed if Redis is unavailable. |

The [Celery configuration](app/workers/celery_app.py) uses a JSON queue named `repairs`, two worker processes by default, a prefetch multiplier of one, and early acknowledgements. PostgreSQL holds results and transition events. Workers use a row lock and an expected-state check to skip duplicate deliveries. Database commit and broker publication are separate operations, so dispatch can be uncertain.

### Distributed inference rate limiting

```mermaid
flowchart TD
    API["Analysis requests"] --> Permit{"Redis SET NX PX"}
    Workers["Repair workers"] --> Permit
    Permit -->|Busy| Wait["Wait for TTL plus jitter"] --> Permit
    Permit -->|Granted| Gemini["Gemini request"]
    Permit -->|Unavailable or timeout| Stop["Fail the call"]
    Gemini -->|Retryable error| Backoff["Bounded backoff plus jitter"]
    Backoff -->|Next allowed attempt| Permit
    Gemini -->|Success| Agent["Return to agent"]
```

With pacing enabled, the start interval is `ceil(60000 / RPM) + 100` milliseconds. At 12 RPM this is 5.1 seconds. Each acquisition waits up to 75 seconds. This limits starts across processes sharing the same Redis database, without limiting the number of requests already in flight.

The [Gemini client](app/services/llm.py) uses a 60-second request timeout and up to three attempts per model for 429, 500, 502, 503 and 504 responses. Retries acquire a new permit. An optional fallback model can follow exhausted retries. These provider attempts are independent of the three-attempt repair budget.

## Benchmarks

### Controlled repair batches

The [concurrency harness](benchmarks/benchmark_concurrency.py) runs five cases sequentially and then submits the same five without waiting for each repair to finish. It measures HTTP submission latency separately from batch completion. A success requires `awaiting_human_review`, passing tests and six executed checks.

| Recorded run | Sequential | Concurrent | Combined | Median concurrent submission |
| --- | ---: | ---: | ---: | ---: |
| [Before rate limiting](benchmarks/results/concurrency_before_rate_limiting.json) | 3/5 | 0/5 | **3/10 · 30%** | 20.51 ms |
| [With rate limiting](benchmarks/results/concurrency_baseline.json) | 5/5 | 5/5 | **10/10 · 100%** | **20.40 ms** |

The successful concurrent batch used **two worker processes** and recorded four overlapping task pairs. It finished in 105.80 seconds versus 114.84 seconds sequentially, a 7.87% reduction. The 20.4 ms figure measures acceptance of a submission, not completion of a repair. Earlier failures ended work early, so their durations do not establish a speedup.

The [separate repair baseline](benchmarks/results/repair_baseline.json) contains five first-attempt successes across shopping cart totals, binary search, duplicate removal, interval merging and averaging. All 30 regression checks passed. Median repair latency was **9.534 seconds**. The artifact includes each proposed patch and test output.

These are small, repeated cases under specific provider and scheduling conditions. The before-and-after comparison does not isolate causality or estimate success on arbitrary repositories.

### Retrieval and queue admission

| Measurement | Evidence and scope |
| --- | --- |
| Median retrieval latency | The [recorded run](benchmarks/results/retrieval_baseline.json) measured **193.45 ms cold** and **31.78 ms warm**, a reduction of **83.57%**. |
| Retrieval quality | **100% Top-1 accuracy** and **100% Recall@3** on five queries. With one relevant file per query and three returned files, Precision@3 was **33.33%**. |
| PostgreSQL admission | **3 accepted, 5 rejected** when eight concurrent submissions competed for three slots. An isolated local verification used PostgreSQL 16, Redis 7, FastAPI and mocked Celery publication. It produced three HTTP 202 responses, five HTTP 503 responses and three queued rows. |

The [retrieval benchmark](benchmarks/benchmark_retrieval.py) warms the embedding model first, then runs each of five queries against five small source snippets, once with a fresh cache and once with the same cache. It times the retrieval function, including ranking, rather than just the encoder. It excludes Git cloning and Gemini generation. Timing varies by machine. The [queue tests](tests/test_queue_capacity.py) mock database calls, so the eight-request database check is separate from the automated suite.

**Historical measurements.** The [frontend snapshot](frontend/src/Pages.tsx) records 116.4 ms cold and 19.0 ms warm (83.68%). An earlier local rerun measured 141.5 ms and 24.7 ms (82.54%). Neither has per-query logs. A previously reported 84.47% reduction lacks supporting timings and is excluded from the comparison. These historical summaries are separate from the saved baseline.

## Security and recovery

### Owner access

The [FastAPI application](app/main.py) protects analysis, repair, monitoring and identity endpoints with one owner bearer token. The [verifier](app/security/auth.py) uses `secrets.compare_digest` for constant-time comparison. Missing or invalid credentials return 401. A missing server token or one shorter than 32 characters returns 503. The unprotected `/health` endpoint reports liveness. Protected `/ready` checks PostgreSQL and Redis connectivity, without claiming worker or model availability.

The [browser session](frontend/src/session.ts) verifies `GET /api/v1/auth/me` before enabling owner requests. It keeps credentials in memory, disables response caching and rejects redirects. Sign-out or a 401 aborts outstanding requests and clears the private query cache. A refresh requires sign-in again. Only appearance and workspace preferences persist.

Issue descriptions and selected code excerpts can be sent to Gemini. Use only material you are authorized to share. Keep credentials out of issue text, frontend environment variables, screenshots and logs.

### Docker execution boundary

```mermaid
flowchart TD
    Worker["Check input size and create pinned container"] --> Candidate
    subgraph Sandbox["Disposable sandbox · no network · read-only filesystem"]
        Candidate["Load candidate module"] --> Tests["Run case-supplied unittest checks"]
    end
    Tests --> Capture["Capture bounded output and exit code"]
    Capture --> Cleanup["Remove container"]
    Cleanup --> Evidence["Return result for verification"]
```

The [sandbox runner](app/services/sandbox.py) passes candidate source and test code to a digest-pinned Python image with no host repository mount. It disables networking, drops all capabilities, runs as UID/GID 65534, sets `no-new-privileges` and disables Docker log retention.

| Boundary | Limit |
| --- | --- |
| CPU and memory | 1 CPU, 256 MiB memory, 256 MiB combined memory and swap |
| Processes and file descriptors | 64 PIDs, 256 open files, no core dumps |
| Input and output | 32,000 bytes combined source and tests, 16,384 bytes captured output |
| Execution | 30-second execution deadline, with separate container lifecycle overhead |

Candidate and test code share a Python interpreter. A candidate could interfere with test execution or reported output. Docker also shares the host kernel. These controls reduce risk for controlled exercises and do not provide production-grade hostile-code isolation.

### Recovery after interrupted work

If publication to Redis is uncertain, the API returns 503 with a task ID and status URL. Inspect that task before resubmitting. Early acknowledgement means a worker crash can leave a task marked `running`. The [recovery CLI](examples/recovery_cli.py) supports explicit operator action.

```bash
python -m examples.recovery_cli stalled --minutes 5
# Only for a task still in the queued state
python -m examples.recovery_cli redispatch "${QUEUED_TASK_ID:?Set the queued task UUID}"
# Only after confirming no worker is executing the task
python -m examples.recovery_cli abandon "${ABANDONED_TASK_ID:?Set the abandoned task UUID}" --confirm
```

A stalled task is a candidate for investigation. Slow model requests can also pass the age threshold. Abandonment marks an outstanding task failed and does not terminate a worker or remove an orphaned container.

## Technology stack

| Layer | Implementation |
| --- | --- |
| Workspace | React, TypeScript, Vite, React Router and TanStack Query for navigation, polling and session-scoped data |
| Inspection UI | React Flow for graphs, Recharts for benchmarks, react-diff-view and highlight.js for patches, react-markdown and remark-gfm for analysis |
| API and reasoning | Python 3.12, FastAPI, Pydantic, LangGraph and the Google Gen AI SDK for Gemini |
| Retrieval | Git plumbing, Python AST, FastEmbed with `BAAI/bge-small-en-v1.5`, SQLite and in-memory Qdrant |
| Execution and state | Celery, Redis 7, PostgreSQL 16, SQLAlchemy, psycopg, Alembic and Docker |
| Delivery | GitHub Actions, pytest, Playwright, Node.js 24, Nginx, Wrangler and Cloudflare Workers Static Assets |

## Local development

Use Linux or WSL2 with Bash, Git, Python 3.12 and its venv module, Node.js 24, npm, Docker Engine and Docker Compose v2. Run commands from the repository root unless a block changes directories.

```bash
git clone https://github.com/Dunsin1234/gitpilot.git
cd gitpilot
```

### Explore the demo without credentials

```bash
cd frontend
npm ci
VITE_PUBLIC_DEMO_ONLY=true npm run dev -- --host 127.0.0.1
```

Open the local URL printed by Vite. This mode uses the [curated snapshot](frontend/src/recordings.json) and requires no Python service. Patch and regression output are historical. The walkthroughs are illustrative because the saved repair artifact does not contain the original analysis and plans.

### Configure the private workspace

Create a Python environment and pull the exact image used by the sandbox. The runner uses `--pull never`.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
docker pull "$(python -c 'from app.services.sandbox import IMAGE; print(IMAGE)')"
```

Create two local files at the repository root. Replace every placeholder before starting services. Generate a high-entropy owner token locally, for example with `python -c 'import secrets; print(secrets.token_urlsafe(48))'`. Keep the value private.

**`.env.infra`** supplies the database password to Compose and the Python database client.

```dotenv
POSTGRES_PASSWORD=<unique-local-postgres-password>
```

**`.env`** supplies the API and inference settings. The example opts into shared inference pacing.

```dotenv
GITPILOT_OWNER_TOKEN=<random-owner-token-at-least-32-characters>
GEMINI_API_KEY=<your-gemini-api-key>
GEMINI_MODEL=<gemini-model-available-to-your-account>
GEMINI_RPM_LIMIT=12
GITPILOT_REPAIR_LIMIT=10
GITPILOT_ANALYSIS_LIMIT=3
GITPILOT_QUEUE_CAPACITY=10
```

The default broker is `redis://127.0.0.1:6380/0`. If changing `CELERY_BROKER_URL`, export it in both the worker and API shells before starting either process. `GEMINI_RATE_LIMIT_REDIS_URL` defaults to the broker URL. The first semantic search may download the embedding model. Real owner requests can consume provider credits.

### Start services

[Compose](compose.yaml) starts PostgreSQL and Redis on loopback ports 5433 and 6380. The database and user are both named `devpilot`. Start the infrastructure and apply migrations before launching the worker.

```bash
docker compose --env-file .env.infra up -d --wait
alembic upgrade head
```

Use separate terminals at the repository root. Keep the Docker daemon available to the local worker.

**Terminal 1 · Celery**

```bash
source .venv/bin/activate
python -m celery -A app.workers.celery_app:celery_app worker --loglevel=INFO --concurrency=2 -Q repairs
```

**Terminal 2 · FastAPI**

```bash
source .venv/bin/activate
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

**Terminal 3 · Owner-capable frontend**

```bash
curl -fsS http://127.0.0.1:8001/health
cd frontend
npm ci
unset VITE_PUBLIC_DEMO_ONLY
npm run dev -- --host 127.0.0.1 --port 5173
```

Open [Gitpilot](http://127.0.0.1:5173), choose **Owner access** and enter the token. Vite proxies `/backend` to FastAPI on port 8001. The [local API reference](http://127.0.0.1:8001/docs) lists request and response schemas.

| Owner endpoint | Purpose |
| --- | --- |
| `POST /api/v1/tasks/analyze` | Submit `issue` and optionally `repository_url` for synchronous analysis |
| `POST /api/v1/tasks/github-issue` | Submit `issue_url` to fetch and analyze a public GitHub issue |
| `GET /api/v1/repairs/cases` | List supported case IDs and expected test counts |
| `POST /api/v1/repairs` | Submit a `case_id` such as `buggy_cart` and receive HTTP 202 on confirmed dispatch |
| `GET /api/v1/repairs/{id}` and `GET /api/v1/repairs/{id}/events` | Inspect persisted results and the transition timeline |
| `GET /api/v1/system/metrics` and `GET /api/v1/system/stalled` | Inspect aggregate task state and possible stalled work |

To stop local development, stop the three foreground processes, then run `docker compose --env-file .env.infra down` from the root. Named database and Redis volumes persist.

## Testing

**170 unique automated tests** cover the backend and both browser modes. The same four public tests run against Nginx and Cloudflare, so they count once.

| Suite | Tests | Coverage |
| --- | ---: | --- |
| [pytest](tests/) | 145 | Includes eight opt-in Docker sandbox tests alongside authentication, request budgets, queue capacity, retrieval, patching, routing and recovery |
| [Standard Playwright](frontend/playwright.config.ts) | 21 | Mocked owner sessions, private data cleanup, repair polling, repository analysis, visualizations and responsive layouts |
| [Public Playwright](frontend/public-demo.spec.ts) | 4 | Deep links, offline behavior, recordings, interactivity, security headers, cache policy and API rejection |

With the Python environment active and the pinned sandbox image available, run the backend suite using the same fake settings as CI. No real Gemini key is needed.

```bash
PYTHON_DOTENV_DISABLED=1 HF_HUB_OFFLINE=1 RUN_SANDBOX_TESTS=1 \
  GEMINI_API_KEY=ci-fake-key GITPILOT_OWNER_TOKEN=ci-only-placeholder-never-valid-in-production \
  python -m pytest -q
```

For the standard browser suite, leave port 5199 free for Playwright's Vite server.

```bash
cd frontend
unset GITPILOT_DEMO_URL VITE_PUBLIC_DEMO_ONLY
npm ci
npx --no-install tsc -b
npm run lint
npm run build
npx --no-install playwright install --with-deps chromium
npm test
```

### Reproduce the benchmarks

Run the [retrieval harness](benchmarks/benchmark_retrieval.py) from the repository root with the Python environment active. It uses local embeddings and requires no Gemini credentials. The first run may download the model.

```bash
python -m benchmarks.benchmark_retrieval
python -m json.tool .cache/retrieval_benchmark.json
```

Compare the output with the [release baseline](benchmarks/results/retrieval_baseline.json). The JSON records the model and library versions, sample counts, timing method, cold and warm rankings and durations per query, and aggregate quality metrics. The reduction is `100 × (median cold − median warm) / median cold`. Repeated runs replace only the local report.

**Live concurrency benchmark · optional and billable.** The [client](benchmarks/benchmark_concurrency.py) submits ten real repair jobs to the local owner API, five in each batch. It requires running infrastructure, workers, provider quota and sufficient admission budget. It reads `GITPILOT_OWNER_TOKEN` from the process environment and sends it only as a bearer header to the loopback API. Use a private shell with tracing disabled. The following Bash example prompts without echoing the token and limits the export to a subshell.

```bash
(
  set +x
  read -rsp 'Local owner token: ' GITPILOT_OWNER_TOKEN || exit 1
  printf '\n'
  export GITPILOT_OWNER_TOKEN
  python -m benchmarks.benchmark_concurrency
)
```

Keep `.cache/concurrency_benchmark.json` local. It includes task IDs, worker process IDs and timestamps. Neither benchmark overwrites the historical reports in [benchmarks/results](benchmarks/results/).

## Production deployment

### Public isolation

```mermaid
flowchart TD
    Visitor["Public visitor"] --> Worker["Cloudflare Worker"]
    Worker -->|Static routes| Assets["ASSETS binding"]
    Worker -->|API paths| Reject["404"]
    Assets --> Demo["Read-only React app"]
    Demo --> Data["Bundled recordings"]
    Owner["Local owner"] --> UI["Local React app"]
    UI -->|Bearer token| API["FastAPI"]
    API --> Services["PostgreSQL and Redis"]
    Services --> Celery["Celery and Docker"]
```

`VITE_PUBLIC_DEMO_ONLY=true` is a compile-time switch. The [public Docker build](frontend/Dockerfile) runs `npm ci` on Node 24, checks the bundle for private markers and copies compiled assets into a non-root Nginx image. The [build context allowlist](frontend/.dockerignore) excludes environment files, tests and backend source.

The [Worker](deploy/cloudflare/worker.js) and [Nginx](frontend/nginx.conf) reject private API routes and serve the React entry point for deep links. The [static headers](deploy/cloudflare/_headers) require revalidation of the HTML, allow long-lived caching of fingerprinted assets and set `connect-src 'none'`. The public site has no backend proxy or sign-in path.

### Test the production image locally

Run from the root after installing the frontend dependencies and Chromium.

```bash
docker build -t gitpilot-demo:local ./frontend
docker run -d --name gitpilot-demo --read-only --cap-drop ALL \
  --tmpfs /tmp:rw,noexec,nosuid,size=16m --security-opt=no-new-privileges \
  -p 127.0.0.1:18080:8080 gitpilot-demo:local

bash deploy/cloudflare/check-http.sh http://127.0.0.1:18080
(cd frontend && GITPILOT_DEMO_URL=http://127.0.0.1:18080 npm test)
docker rm -f gitpilot-demo
```

### GitHub Actions release pipeline

```mermaid
flowchart TD
    Events["Push, pull request or manual CI"] --> CI["Reusable CI workflow"]
    Dispatch["Manual release on default branch"] --> CI
    CI --> Backend["Python 3.12 · pytest and Docker sandbox"]
    CI --> UI["Node 24 · validate and test"]
    UI --> Nginx["Build public image and test Nginx"]
    Nginx -->|Release only| Extract["Extract /srv/gitpilot and hash index.html"]
    Extract --> Artifact["Upload static artifact"]
    Backend --> Gate{"Release checks passed?"}
    Artifact --> Gate
    Gate -->|Yes| Env["Production environment"]
    Env --> Check["Verify artifact and index hash"]
    Check --> Headers["Copy _headers and run Wrangler dry run"]
    Headers --> Publish["Deploy gitpilot Worker and static assets"]
    Publish --> Verify["HTTP and browser checks"]
```

[CI](.github/workflows/ci.yml) runs on pushes, pull requests and manual dispatch. [Deployment](.github/workflows/deploy.yml) is manual, restricted to the default branch and serialized by a production concurrency group. A release runs CI at the selected commit. It extracts `/srv/gitpilot` from the tested container and rejects unexpected top-level files and symlinks. The Docker image is a packaging and verification environment. Cloudflare receives the Worker and static files.

The deployment job downloads the same-run artifact by ID, verifies the SHA-256 of `index.html`, and uses the [existing Worker configuration](deploy/cloudflare/wrangler.jsonc) with lockfile-pinned Wrangler 4.173.1. The publish step references `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` as **GitHub Actions repository secrets**. The job targets the `production` environment for deployment controls. Secret storage remains repository-scoped unless explicitly migrated. A separate verification job checks that the served homepage matches the tested entry point, `/healthz` returns `ok`, private paths return 404, and all four browser tests pass.

**Rollback.** Before publishing, record the current Worker version ID. If verification fails after publication, the new version may still be serving traffic. Pause releases, open **Workers & Pages → gitpilot → Deployments**, restore the previous known-good version and confirm its traffic allocation. Run the checks below and follow the [release and rollback runbook](deploy/cloudflare/README.md) before the next deployment.

```bash
export GITPILOT_DEMO_URL=https://gitpilot.dunsinn.workers.dev
bash deploy/cloudflare/check-http.sh "$GITPILOT_DEMO_URL"
(cd frontend && npm test)
unset GITPILOT_DEMO_URL
```

## Project structure

```text
.
├── .github/workflows/       CI and manual production releases
├── app/
│   ├── main.py              FastAPI entry point
│   ├── agents/              Model-backed agents, testing and deterministic routing
│   ├── api/                 Analysis, repair and monitoring routes
│   ├── db/                  SQLAlchemy models and sessions
│   ├── models/              Pydantic API contracts
│   ├── retrieval/           Chunking, embeddings, caching and hybrid search
│   ├── security/            Owner authentication and request budgets
│   ├── services/            Git inspection, patching, inference, task store and sandbox
│   ├── workers/             Celery configuration and execution
│   └── workflows/           LangGraph analysis and repair graphs
├── benchmarks/              Controlled cases, harnesses and results/
├── deploy/cloudflare/       Worker, headers, Wrangler lockfile and release checks
├── docs/images/             Public demo screenshot
├── examples/                Sample programs and recovery CLI
├── frontend/                React application, Playwright suites, Dockerfile and Nginx
├── migrations/              Alembic revisions
├── tests/                   Backend regression and sandbox integration tests
├── compose.yaml             Local PostgreSQL and Redis
└── requirements.txt         Pinned Python dependencies
```

## Limitations and next steps

| Current boundary | Engineering direction |
| --- | --- |
| Candidate code shares a process with the test harness. | Separate the trusted test controller from candidate execution and authenticate results independently of candidate-controlled output. |
| The local worker relies on the host Docker engine and kernel. | Move execution to dedicated, disposable infrastructure with a stronger isolation boundary and narrowly scoped privileges. |
| Cleanup runs in the worker and can be interrupted by a hard crash. | Reconcile labeled orphan containers against durable task state and worker liveness before cleanup. |
| Automated repair covers a fixed Python case catalog. | Expand incrementally with reviewed repository fixtures, dependency policies, isolated builds and language-specific test adapters. |
| One owner token governs the private workspace. | Introduce individual identities, revocable sessions, project authorization, per-user budgets and audit trails before multi-user hosting. |
