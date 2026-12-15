import { publicOnly } from "./build";
import { DemoOverview, DemoRepository } from "./Demo";
import { lazy, Suspense, useEffect, useState, useRef } from "react";
import { Link } from "react-router-dom";
import {
  Play,
  Pause,
  ArrowUpRight,
  SearchCode,
  ListChecks,
  CodeXml,
  FlaskConical,
  GitPullRequest,
  UserCheck,
  Bug,
  Split,
  XCircle,
} from "lucide-react";
import { useQueryClient } from "@tanstack/react-query";
import {
  useHistory,
  useTask,
  useApi,
  date,
  label,
  analyze,
  type Metrics,
  type Ready,
  type Task,
  type Analysis,
} from "./api";
import { Patch } from "./Patch";
import { State, Timeline } from "./Workspace";
import { NewRepair } from "./App";
import { saved } from "./recordings.json";
import { useSession } from "./session";
import { Reliability } from "./Reliability";
const MarkdownResult = lazy(() => import("./MarkdownResult"));
const Network = lazy(() => import("./Network"));
const Plot = lazy(() => import("./Plots"));
const stages = [
  [
    "Analysis",
    SearchCode,
    "Issue and source → diagnosis",
    "Identify the faulty behavior and the relevant source.",
  ],
  [
    "Planning",
    ListChecks,
    "Diagnosis → repair plan",
    "Translate the diagnosis into concrete edits and checks.",
  ],
  [
    "Coding",
    CodeXml,
    "Plan and feedback → patch",
    "Generate a proposed patch and validate it before execution.",
  ],
  [
    "Testing",
    FlaskConical,
    "Patched candidate → test output",
    "Run regression tests in a Docker sandbox.",
  ],
  [
    "Review",
    GitPullRequest,
    "Patch and results → review",
    "Inspect the proposed changes after tests pass.",
  ],
  [
    "Human review",
    UserCheck,
    "Proposal → inspection",
    "The workflow stops here. Gitpilot cannot approve or merge the patch.",
  ],
  [
    "Debugging",
    Bug,
    "Failure → feedback",
    "Use the patch error or failed tests to guide the next coding attempt.",
  ],
  [
    "Supervisor",
    Split,
    "State → next step",
    "Deterministic routing checks patch errors, test status and the three-attempt limit.",
  ],
  [
    "Failed",
    XCircle,
    "Terminal failure",
    "Timeouts, output limits and infrastructure errors stop immediately. Other failures stop at attempt three.",
  ],
] as const;
const paths = {
  "Passing tests": [0, 1, 2, 7, 3, 7, 4, 5],
  "Invalid patch": [0, 1, 2, 7, 6, 2, 7, 3, 7, 4, 5],
  "Failed tests": [0, 1, 2, 7, 3, 7, 6, 2, 7, 3, 7, 6, 2, 7, 3, 7, 8],
  "Sandbox timeout": [0, 1, 2, 7, 3, 7, 8],
};
function Flow() {
  const [scenario, choose] = useState<keyof typeof paths>("Passing tests"),
    [step, set] = useState(0),
    [playing, play] = useState(false);
  const path = paths[scenario],
    active = path[step],
    stage = stages[active];
  useEffect(() => {
    if (!playing) return;
    const timer = setTimeout(() => {
      if (step === path.length - 1) play(false);
      else set(step + 1);
    }, 1300);
    return () => clearTimeout(timer);
  }, [playing, path, step]);
  return (
    <section className="flow">
      <div className="row">
        <h2>Repair workflow</h2>
        <small>Architecture demo</small>
      </div>
      <div className="tools">
        <label htmlFor="route">Scenario</label>
        <select
          id="route"
          aria-label="Workflow path"
          value={scenario}
          onChange={(e) => {
            choose(e.target.value as keyof typeof paths);
            set(0);
            play(false);
          }}
        >
          {Object.keys(paths).map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
        <button
          onClick={() => {
            if (step === path.length - 1) set(0);
            play(!playing);
          }}
        >
          {playing ? <Pause /> : <Play />}
          {playing ? "Pause" : "Replay"}
        </button>
      </div>
      <div className="previewFlow">
        {path
          .slice(
            Math.max(0, Math.min(step - 1, path.length - 3)),
            Math.max(0, Math.min(step - 1, path.length - 3)) + 3,
          )
          .map((i, j) => {
            const [name, Icon] = stages[i];
            return (
              <div key={j} className={active === i ? "now" : ""}>
                <Icon />
                {name}
              </div>
            );
          })}
      </div>
      <div className="row">
        <label htmlFor="position">
          <strong>
            {stage[0]} · Step {step + 1}/{path.length}
          </strong>
        </label>
        <small>
          Coding attempts{" "}
          {path.slice(0, step + 1).filter((n) => n === 2).length}/3
        </small>
      </div>
      <input
        id="position"
        aria-label="Workflow step"
        type="range"
        min="0"
        max={path.length - 1}
        value={step}
        onChange={(e) => {
          play(false);
          set(+e.target.value);
        }}
      />
      <div className="enter" key={step}>
        <small className="routeStep">
          {step > 0 ? stages[path[step - 1]][0] + " → " : ""}
          {stage[0]}
          {step < path.length - 1
            ? " → " + stages[path[step + 1]][0]
            : " · End"}
        </small>
        <b>{stage[2]}</b>
        <p>{stage[3]}</p>
      </div>
      {
        <Link to="/agents">
          Explore routing <ArrowUpRight />
        </Link>
      }
    </section>
  );
}
export function Architecture() {
  return (
    <>
      <h1>
        Agent <b>architecture</b>
      </h1>
      <p>
        Explore the LangGraph repair graph. This demonstration is independent of
        task activity.
      </p>
      <Suspense fallback={<p>Loading architecture…</p>}>
        <Network />
      </Suspense>
    </>
  );
}
function Activity({ tasks }: { tasks: Task[] }) {
  const [id, select] = useState(""),
    t = tasks.find((v) => v.id === id) || tasks[0],
    detail = useTask(t?.id || "");
  return (
    <section className="activity">
      <div className="row">
        <h2>Recent repairs</h2>
        <Link to="/repairs">
          History <ArrowUpRight />
        </Link>
      </div>
      {tasks.slice(0, 8).map((v) => (
        <button
          className="case"
          aria-pressed={v === t}
          key={v.id}
          onClick={() => select(v.id)}
        >
          <span>
            {v.issue}
            <small>{date(v.created_at)}</small>
          </span>
          <small>{label(v.status)}</small>
        </button>
      ))}
      {t ? (
        <>
          <Link to={"/repairs/" + t.id}>
            Inspect {t.id.slice(0, 8)} <ArrowUpRight />
          </Link>
          <State q={detail} />
          <p>
            Worker PID {detail.data?.result?.worker_pid ?? "—"} · {t.attempts}{" "}
            attempts
          </p>
          <Timeline id={t.id} status={t.status} />
        </>
      ) : (
        <p>No repairs recorded yet.</p>
      )}
    </section>
  );
}
function Operations({ infra = false }: { infra?: boolean }) {
  const m = useApi<Metrics>("/api/v1/system/metrics"),
    health = useApi<{ status: string }>("/health"),
    ready = useApi<Ready>("/ready"),
    history = useHistory(),
    cache = useQueryClient();
  const stalled = useApi<
    { task_id: string; issue: string; updated_at: string }[]
  >(infra ? "/api/v1/system/stalled" : "");
  const d = m.data,
    counts = d?.status_counts,
    services = ready.isError ? undefined : ready.data?.services;
  const times = (history.data || [])
    .filter((t) => t.finished_at && t.started_at)
    .map((t) => ({
      task: t,
      time: (Date.parse(t.finished_at!) - Date.parse(t.started_at!)) / 1000,
    }))
    .reverse();
  return (
    <>
      <div className="row">
        <h1>
          {infra ? "System " : "Engineering "}
          <b>{infra ? "infrastructure" : "overview"}</b>
        </h1>
        {infra ? (
          <button onClick={() => cache.invalidateQueries()}>Refresh</button>
        ) : (
          <NewRepair />
        )}
      </div>
      {(m.isError || history.isError) && (
        <div role="alert">
          Live repair data unavailable. {d ? "Showing last known values." : ""}
          <button onClick={() => cache.invalidateQueries()}>Reconnect</button>
        </div>
      )}
      {m.isPending && <State q={m} />}
      {d && (
        <div className="metrics">
          {Object.entries({
            "Success rate": d.success_rate == null ? "—" : d.success_rate + "%",
            Running: counts?.running,
            Queued: counts?.queued,
            Pending: counts?.pending,
            "For review": d.successful_tasks,
            Failed: d.failed_tasks,
            Completed: d.completed_tasks,
            Total: d.total_tasks,
          }).map(([k, v]) => (
            <div key={k}>
              <small>{k}</small>
              <b>{v}</b>
            </div>
          ))}
        </div>
      )}
      {infra && (
        <>
          <Suspense fallback={<p>Loading service map…</p>}>
            <Network infra />
          </Suspense>
          <Reliability operations />
          <h2>Live task lifecycle</h2>
          <div className="life">
            {(
              [
                "pending",
                "queued",
                "running",
                "awaiting_human_review",
                "failed",
              ] as const
            ).map((k) => (
              <div key={k}>
                <small>{label(k)}</small>
                <b>{counts?.[k] ?? "—"}</b>
              </div>
            ))}
          </div>
          <h2>Potentially stalled · 5 minutes</h2>
          <State q={stalled} />
          <table>
            <thead>
              <tr>
                <th>Task</th>
                <th>Issue</th>
                <th>Last update</th>
              </tr>
            </thead>
            <tbody>
              {stalled.data?.length === 0 && (
                <tr>
                  <td colSpan={3}>No stalled tasks.</td>
                </tr>
              )}
              {stalled.data?.map((t) => (
                <tr key={t.task_id}>
                  <td>
                    <Link to={"/repairs/" + t.task_id}>
                      {t.task_id.slice(0, 8)}
                    </Link>
                  </td>
                  <td>{t.issue}</td>
                  <td>{date(t.updated_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
      <div className="columns operations">
        <div>
          {!infra && <Flow />}
          {history.data && <Activity tasks={history.data} />}
          {history.isPending && <State q={history} />}
        </div>
        <div>
          <section>
            <div className="row">
              <h2>Infrastructure</h2>
              <Link to="/infrastructure">
                Details <ArrowUpRight />
              </Link>
            </div>
            {Object.entries({
              FastAPI: health.isError
                ? "unreachable"
                : health.data
                  ? "reachable"
                  : "checking",
              PostgreSQL: services?.postgres,
              Redis: services?.redis,
              Celery: "unverified",
            }).map(([k, v]) => (
              <div className="service" key={k}>
                {k}
                <span>
                  <i
                    className={
                      v === "healthy" || v === "reachable"
                        ? "ok"
                        : v === "unavailable" || v === "unreachable"
                          ? "bad"
                          : ""
                    }
                  />
                  {v || "unknown"}
                </span>
              </div>
            ))}
          </section>
          {times.length > 0 && (
            <section>
              <h2>Execution latency</h2>
              <small>Oldest to newest · start to finish</small>
              <div className="bars">
                {times.map(({ task, time }) => (
                  <Link
                    key={task.id}
                    aria-label={task.issue + " " + time + "s"}
                    title={task.issue + " · " + time + "s"}
                    to={"/repairs/" + task.id}
                    style={{
                      height:
                        Math.max(
                          3,
                          (100 * time) /
                            Math.max(1, ...times.map((t) => t.time)),
                        ) + "%",
                    }}
                  />
                ))}
              </div>
              <small>
                Peak {Math.max(...times.map((t) => t.time)).toFixed(2)} seconds
              </small>
            </section>
          )}
          {!infra && (
            <section>
              <div className="row">
                <h2>Controlled baseline</h2>
                <Link to="/benchmarks">
                  Results <ArrowUpRight />
                </Link>
              </div>
              <p>5 of 5 repairs passed on the first attempt.</p>
              <Chart onPick={null} />
            </section>
          )}
        </div>
      </div>
    </>
  );
}
export function Overview() {
  const { mode } = useSession();
  return !publicOnly && mode === "owner" ? <Operations /> : <DemoOverview />;
}
export function Infrastructure() {
  const { mode } = useSession();
  return !publicOnly && mode === "owner" ? (
    <Operations infra />
  ) : (
    <>
      <h1>
        System <b>infrastructure</b>
      </h1>
      <p>
        Illustrative service map · Select a component to inspect its role. Live
        health checks are private.
      </p>
      <Suspense fallback={<p>Loading service map…</p>}>
        <Network infra />
      </Suspense>
      <Reliability operations />
    </>
  );
}
function Chart({ onPick }: { onPick: ((i: number) => void) | null }) {
  return (
    <Suspense fallback={<p>Loading chart…</p>}>
      <Plot
        rows={saved.map((r) => ({ name: r.name, value: r.latency }))}
        median={9.534}
        onPick={onPick || undefined}
      />
    </Suspense>
  );
}
export function Benchmarks() {
  const [index, pick] = useState(0),
    r = saved[index];
  return (
    <>
      <h1>
        Engineering <b>benchmarks</b>
      </h1>
      <p>Controlled measurements · independent of live tasks</p>
      <Reliability />
      <div className="report">
        <div>
          <strong>01 / Autonomous repair</strong>
          <h2>9.53 s median latency</h2>
          <Chart onPick={pick} />
          <small>Seconds per case · dashed line marks the median</small>
        </div>
        <div>
          <strong>02 / Retrieval</strong>
          <h2>83.68% lower median latency</h2>
          <p>5 of 5 queries ranked the expected file first</p>
          <Suspense>
            <Plot
              rows={[
                { name: "Cold", value: 116.4 },
                { name: "Warm", value: 19.0 },
              ]}
              unit="ms"
            />
          </Suspense>
          <small>Median search time · cold and warm embedding cache</small>
        </div>
      </div>
      <div className="report coverage">
        <div>
          <strong>03 / Regression coverage</strong>
          <h2>30 tests passed · 5 first-attempt repairs</h2>
          {saved.map((v, j) => (
            <button
              key={v.name}
              aria-pressed={j === index}
              className="case"
              onClick={() => pick(j)}
            >
              {v.name}
              <span>
                {v.tests_executed} passed　{v.latency.toFixed(2)} s
              </span>
            </button>
          ))}
        </div>
        <div>
          <h2>{r.name} · proposed patch</h2>
          <Patch key={index} patch={r.patch} />
          <details>
            <summary>Regression output</summary>
            <pre>{r.test_output}</pre>
          </details>
        </div>
      </div>
      <details>
        <summary>Methodology and sources</summary>
        <p>
          Concurrency compares concurrency_before_rate_limiting.json with
          concurrency_baseline.json. Speedup divides the latest sequential time
          by the latest concurrent time. Repair and concurrency results come
          from separate JSON runs in benchmarks/results. The middle of five
          sorted repair durations is 9.534 s. Retrieval timings come from a
          local run of benchmark_retrieval.py across five queries with a warmed
          embedding model. Latencies vary by hardware.
        </p>
      </details>
    </>
  );
}
function AnalysisWait() {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const start = Date.now();
    const timer = setInterval(
      () => setSeconds(Math.floor((Date.now() - start) / 1000)),
      1000,
    );
    return () => clearInterval(timer);
  }, []);
  return (
    <div className="analysis-wait">
      <h2 role="status">Waiting for analysis</h2>
      <strong role="timer">
        {Math.floor(seconds / 60)}m {seconds % 60}s elapsed
      </strong>
      <p>
        Large repositories can take several minutes. Keep this page open for the
        result. Stopping the wait may leave the request running on the server.
      </p>
    </div>
  );
}
export function Repository() {
  const { mode } = useSession();
  return !publicOnly && mode === "owner" ? (
    <LiveRepository />
  ) : (
    <DemoRepository />
  );
}
function LiveRepository() {
  const [tab, inspect] = useState("Analysis"),
    [file, selectFile] = useState("");
  const [github, mode] = useState(false),
    [data, result] = useState<Analysis>(),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    ctrl = useRef<AbortController | null>(null);
  useEffect(() => () => ctrl.current?.abort(), []);
  return (
    <>
      <h1>
        Repository <b>analysis</b>
      </h1>
      <p>
        Analyze public GitHub issues or describe a bug. Autonomous repairs are
        limited to controlled cases.
      </p>
      <div className="explorer">
        <section>
          <div className="tabs">
            {["Manual issue", "GitHub issue"].map((v, j) => (
              <button
                disabled={busy}
                key={v}
                aria-pressed={github === !!j}
                onClick={() => {
                  mode(!!j);
                  fail("");
                  result(undefined);
                  selectFile("");
                  inspect("Analysis");
                }}
              >
                {v}
              </button>
            ))}
          </div>
          <form
            key={String(github)}
            onSubmit={async (e) => {
              e.preventDefault();
              if (ctrl.current) return;
              const fields = new FormData(e.currentTarget);
              ctrl.current = new AbortController();
              wait(true);
              fail("");
              result(undefined);
              selectFile("");
              inspect("Analysis");
              try {
                result(await analyze(fields, github, ctrl.current.signal));
              } catch (e) {
                if (!ctrl.current.signal.aborted) fail((e as Error).message);
              } finally {
                ctrl.current = null;
                wait(false);
              }
            }}
          >
            <label>
              {github ? "Public issue URL" : "Repository URL (optional)"}
              <input
                name={github ? "issue_url" : "repository_url"}
                type="text"
                inputMode="url"
                autoCapitalize="none"
                spellCheck={false}
                disabled={busy}
                required={github}
                minLength={github ? 10 : undefined}
                maxLength={500}
                placeholder={
                  "https://github.com/owner/project" +
                  (github ? "/issues/42" : "")
                }
              />
            </label>
            {!github && (
              <label>
                Issue description
                <textarea
                  name="issue"
                  disabled={busy}
                  minLength={10}
                  maxLength={10000}
                  rows={6}
                  required
                />
              </label>
            )}
            <button disabled={busy} className="primary">
              {busy ? "Analyzing…" : "Analyze issue"}
            </button>
            {busy && (
              <button type="button" onClick={() => ctrl.current?.abort()}>
                Stop waiting
              </button>
            )}
            {error && <p role="alert">{error}</p>}
          </form>
        </section>
        <section>
          {data ? (
            <>
              <h2>Source explorer</h2>
              <p>
                {data.repository_url || "Manual issue"} · {data.execution_time}{" "}
                s
              </p>
              <small>
                {data.commit && (
                  <>
                    Commit <code>{data.commit}</code> ·{" "}
                  </>
                )}{" "}
                {data.selected_files.length} selected files
              </small>
              {data.selected_files.map((f) => (
                <button
                  className="case"
                  aria-pressed={file === f}
                  key={f}
                  onClick={() => selectFile(f)}
                >
                  {f}
                </button>
              ))}
              {file && (
                <div className="prose">
                  {[data.analysis, data.plan]
                    .join("\n")
                    .split("\n")
                    .filter((line) => line.includes(file))
                    .join("\n") ||
                    "Selected file · no matching text reference returned."}
                </div>
              )}
              <div className="tabs">
                {["Issue", "Analysis", "Plan"].map((v) => (
                  <button
                    key={v}
                    aria-pressed={tab === v}
                    onClick={() => inspect(v)}
                  >
                    {v}
                  </button>
                ))}
              </div>
              {tab === "Issue" ? (
                <div className="prose enter">{data.issue}</div>
              ) : (
                <Suspense fallback={<p>Formatting result…</p>}>
                  <MarkdownResult key={tab}>
                    {tab === "Analysis" ? data.analysis : data.plan}
                  </MarkdownResult>
                </Suspense>
              )}
            </>
          ) : busy ? (
            <AnalysisWait />
          ) : (
            <>
              <strong className="kicker">Source explorer</strong>
              <h2>From issue to implementation plan</h2>
              <ol className="steps">
                <li>
                  <b>Describe the behavior</b>
                  <p>
                    Enter a manual issue or paste a public GitHub issue URL.
                  </p>
                </li>
                <li>
                  <b>Trace the source</b>
                  <p>
                    Include a public repository to retrieve relevant file
                    references and commit metadata when available.
                  </p>
                </li>
                <li>
                  <b>Inspect the recommendation</b>
                  <p>
                    Compare the reported issue, diagnosis and plan. Analysis
                    leaves the repository unchanged.
                  </p>
                </li>
              </ol>
            </>
          )}
        </section>
      </div>
    </>
  );
}
