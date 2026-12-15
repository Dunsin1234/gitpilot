import { publicOnly } from "./build";
import { CaseNotes } from "./Demo";
import { PrivateAction } from "./Account";
import { saved } from "./recordings.json";
import { useSession } from "./session";
import { useEffect, useState, useRef } from "react";
import {
  Link,
  useParams,
  useSearchParams,
  useNavigate,
  useLocation,
} from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { PanelRight, History } from "lucide-react";
import { Patch } from "./Patch";
import {
  date,
  done,
  label,
  repairs,
  request,
  useCases,
  useTask,
  useEvents,
  useHistory,
  type EventRow,
  type Result,
  type Task,
} from "./api";

export function State({
  q,
}: {
  q: { isError: boolean; isPending: boolean; refetch: () => unknown };
}) {
  return q.isError ? (
    <p role="alert">
      Data unavailable. <button onClick={() => q.refetch()}>Retry</button>
    </p>
  ) : q.isPending ? (
    <div className="skeleton" role="status">
      Loading…
    </div>
  ) : null;
}
export function Timeline({
  id,
  status,
}: {
  id: string;
  status: Task["status"];
}) {
  const q = useEvents(id, status),
    rows = q.data || [];
  const [step, set] = useState<number | null>(null);
  useEffect(() => {
    if (step === null || step >= rows.length) return;
    const t = setTimeout(() => set(step + 1), 850);
    return () => clearTimeout(t);
  }, [step, rows.length]);
  return (
    <>
      <div className="row">
        <h3>Task events</h3>
        {done(status) && rows.length > 0 && (
          <button
            onClick={() => set(step !== null && step < rows.length ? null : 1)}
          >
            {step !== null && step < rows.length ? "End replay" : "Replay"}
          </button>
        )}
      </div>
      <State q={q} />
      {q.data && !rows.length && <p>No events recorded.</p>}
      <ol className="timeline">
        {rows.slice(0, step ?? rows.length).map((e: EventRow) => (
          <li key={e.id}>
            {label(e.to_status)}
            <small>{date(e.created_at)}</small>
            {e.message && <small>{e.message}</small>}
          </li>
        ))}
      </ol>
    </>
  );
}
function Tests({ r }: { r: Result }) {
  const output = r.test_result?.output || "";
  return (
    <>
      <h3 className={r.tests_passed ? "success" : "error"}>
        {r.tests_passed
          ? "Regression checks passed"
          : r.test_result?.status || "No test result"}{" "}
        · {r.tests_executed ?? "—"} executed
      </h3>
      {output
        .split("\n")
        .filter((s) => /\.\.\. (ok|FAIL|ERROR)/.test(s))
        .map((s, j) => (
          <div className="test" key={j}>
            {s}
          </div>
        ))}
      <details>
        <summary>Raw execution output</summary>
        <pre>{output || "No output returned."}</pre>
      </details>
    </>
  );
}
function Inspect({ id }: { id: string }) {
  const q = useTask(id),
    t = q.data,
    r = t?.result,
    [tab, set] = useState("Patch"),
    [info, toggle] = useState(true),
    loc = useLocation();
  if (!t) return <State q={q} />;
  return (
    <div className={"inspect " + (info ? "" : "wide")}>
      <div>
        <div className="row">
          <h2>{t.payload.case_id || "Repair"}</h2>
          <button aria-label="Toggle details" onClick={() => toggle(!info)}>
            <PanelRight />
          </button>
        </div>
        <p>{t.issue}</p>
        <strong key={t.status} role="status">
          {label(t.status)}
        </strong>
        <State q={q} />
        {loc.state?.uncertain && (
          <p>
            Dispatch unconfirmed. Check the recorded events before submitting
            again.
          </p>
        )}
        {t.error && <p role="alert">{t.error}</p>}
        <div className="tabs">
          {["Analysis", "Plan", "Patch", "Tests", "Review"].map((v) => (
            <button key={v} aria-pressed={tab === v} onClick={() => set(v)}>
              {v}
            </button>
          ))}
        </div>
        <div key={tab} className="enter">
          {!done(t.status) ? (
            <p>Monitoring task status. Results appear after execution.</p>
          ) : tab === "Patch" && r?.patch ? (
            <>
              <p>Proposed patch · pending human inspection</p>
              <Patch patch={r.patch} />
            </>
          ) : tab === "Tests" && r ? (
            <Tests r={r} />
          ) : (
            <div className="prose">
              {r?.[tab.toLowerCase() as "analysis" | "plan" | "review"] ||
                r?.patch_error ||
                "No " + tab.toLowerCase() + " returned."}
            </div>
          )}
        </div>
      </div>
      {info && (
        <div className="context">
          <h3>Execution</h3>
          <small>Task ID</small>
          {id}
          <small>Attempts</small>
          {t.attempts} / 3<small>Duration</small>
          {r?.execution_time != null ? r.execution_time + " s" : "—"}
          <small>Worker PID</small>
          {r?.worker_pid ?? "—"}
          <small>Created</small>
          {date(t.created_at)}
          {t.finished_at && (
            <>
              <small>Finished</small>
              {date(t.finished_at)}
            </>
          )}
          <Timeline id={id} status={t.status} />
        </div>
      )}
    </div>
  );
}
function Submit() {
  const cases = useCases(),
    [params] = useSearchParams(),
    [selected, set] = useState(params.get("case") || ""),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    nav = useNavigate(),
    cache = useQueryClient(),
    controller = useRef<AbortController | null>(null);
  useEffect(() => () => controller.current?.abort(), []);
  const list = cases.data || [],
    current = list.find((c) => c.case_id === selected) || list[0];
  async function submit() {
    if (busy || !current) return;
    wait(true);
    fail("");
    controller.current = new AbortController();
    try {
      const res = await request<{ task_id: string; uncertain?: boolean }>(
        repairs,
        controller.current.signal,
        { case_id: current.case_id },
      );
      cache.invalidateQueries();
      nav("/repairs/" + res.task_id, { state: { uncertain: res.uncertain } });
    } catch {
      fail("Submission could not be confirmed. Check history before retrying.");
      wait(false);
    }
  }
  return (
    <div className="submit">
      <h2>Choose a repair case</h2>
      <p>
        Run a controlled bug through analysis, patch generation and Docker
        regression tests. Passing patches wait for human review.
      </p>
      {cases.isError ? (
        <>
          <h3>Repair submission is offline</h3>
          <p>
            Reconnect to FastAPI to start a new task. Saved cases include the
            proposed diff and original test output.
          </p>
          <button onClick={() => cases.refetch()}>Retry connection</button>
        </>
      ) : (
        <State q={cases} />
      )}
      {cases.data && !list.length && <p>No cases available.</p>}
      {list.map((c) => (
        <button
          className="case"
          disabled={busy}
          key={c.case_id}
          aria-pressed={c === current}
          onClick={() => set(c.case_id)}
        >
          {c.name}
          <small>{c.test_count} tests</small>
        </button>
      ))}
      {current && (
        <>
          <p>{current.issue}</p>
          <button className="primary" disabled={busy} onClick={submit}>
            {busy ? "Submitting…" : "Submit repair"}
          </button>
        </>
      )}
      {error && <p role="alert">{error}</p>}
      {!current && (
        <div className="recorded">
          <div className="row">
            <h3>Saved repair · {saved[0].name}</h3>
            <Link to="/repairs?saved=0">Inspect recording →</Link>
          </div>
          <small>
            Benchmark preview · {saved[0].tests_executed} tests passed ·{" "}
            {saved[0].latency} s
          </small>
          <Patch patch={saved[0].patch} />
          <Link to="/benchmarks">Compare all five cases →</Link>
        </div>
      )}
    </div>
  );
}
function Archive({ index }: { index: number }) {
  const { mode } = useSession();
  const r = saved[index],
    navigate = useNavigate();
  return (
    <div className="archive">
      <div className="row">
        <span className="kicker">Saved benchmark · read only</span>
        {!publicOnly && mode === "owner" && (
          <Link to="/repairs">Live submission</Link>
        )}
      </div>
      <h2>{r.name}</h2>
      <select
        aria-label="Saved repair"
        value={index}
        onChange={(e) => {
          navigate("?saved=" + e.target.value);
        }}
      >
        {saved.map((v, j) => (
          <option key={j} value={j}>
            {v.name}
          </option>
        ))}
      </select>
      <p>
        {r.latency} s · {r.attempts} attempt · {r.tests_executed} tests passed
      </p>
      <CaseNotes index={index} />
      <strong>Proposed patch</strong>
      <Patch key={index} patch={r.patch} />
      <details>
        <summary>Recorded regression output</summary>
        <pre>{r.test_output}</pre>
      </details>
    </div>
  );
}
export function Workspace() {
  const [query] = useSearchParams(),
    archive = Number(query.get("saved") ?? -1);

  const { id } = useParams(),
    history = useHistory(),
    [show, toggle] = useState(() => window.innerWidth > 900),
    [search, set] = useState(""),
    [status, filter] = useState("");
  const { mode } = useSession();
  if (publicOnly || mode !== "owner")
    return (
      <>
        <h1>
          Repair <b>workspace</b>
        </h1>
        <PrivateAction>
          Only the owner can submit live repairs. These five saved runs are
          read-only.
        </PrivateAction>
        <section>
          <Archive index={saved[archive] ? archive : 0} />
        </section>
        <Link to="/infrastructure">
          Explore execution timelines from the concurrency benchmark →
        </Link>
      </>
    );
  const tasks = history.data?.filter(
    (t) =>
      (!status || status === t.status) &&
      (t.id + t.issue).toLowerCase().includes(search.toLowerCase()),
  );
  return (
    <>
      <div className="row">
        <h1>
          Repair <b>workspace</b>
        </h1>
        <div className="tools">
          <button onClick={() => toggle(!show)} aria-pressed={show}>
            <History />
            History
          </button>
          {id && (
            <Link className="primary" to="/repairs">
              New repair
            </Link>
          )}
        </div>
      </div>
      <section className={"work " + (show ? "" : "wide")}>
        {show && (
          <div className="history">
            <input
              aria-label="Search history"
              placeholder="Search last 100 tasks"
              value={search}
              onChange={(e) => set(e.target.value)}
            />
            <select
              aria-label="Task status"
              value={status}
              onChange={(e) => filter(e.target.value)}
            >
              <option value="">All statuses</option>
              {[
                "pending",
                "queued",
                "running",
                "failed",
                "awaiting_human_review",
              ].map((s) => (
                <option key={s} value={s}>
                  {label(s)}
                </option>
              ))}
            </select>
            {history.isError ? (
              <p>Live history unavailable</p>
            ) : (
              <State q={history} />
            )}
            {tasks?.map((t) => (
              <Link
                key={t.id}
                aria-current={t.id === id}
                to={"/repairs/" + t.id}
              >
                <span>{t.issue}</span>
                <small>
                  {label(t.status)} · {t.id.slice(0, 7)}
                </small>
              </Link>
            ))}
            {tasks && !tasks.length && <p>No matching repairs.</p>}
            <h3>Saved benchmarks</h3>
            {saved.map((v, j) => (
              <Link
                key={j}
                to={"/repairs?saved=" + j}
                aria-current={archive === j}
              >
                {v.name}
                <small>
                  {v.latency.toFixed(2)} s · {v.tests_executed} tests
                </small>
              </Link>
            ))}
          </div>
        )}
        {id ? (
          <Inspect id={id} />
        ) : saved[archive] ? (
          <Archive index={archive} />
        ) : (
          <Submit />
        )}
      </section>
    </>
  );
}
