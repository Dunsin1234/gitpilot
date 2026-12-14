import { useState } from "react";
import { Check, X } from "lucide-react";
import before from "../../benchmarks/results/concurrency_before_rate_limiting.json";
import after from "../../benchmarks/results/concurrency_baseline.json";
import "./reliability.css";

const modes = ["sequential", "concurrent"] as const;
const names: Record<string, string> = {
  buggy_cart: "Shopping cart",
  binary_search: "Binary search",
  deduplicate: "Duplicate removal",
  intervals: "Merge intervals",
  statistics_utils: "Average calculation",
};
const { sequential, concurrent } = after;
const speed = sequential.total_time / concurrent.total_time;
const batches = [before, after];
const start = Math.min(
  ...concurrent.results.map((t) => Date.parse(t.started_at)),
);
const offset = (stamp: string) => (Date.parse(stamp) - start) / 1000;

const span = Math.max(...concurrent.results.map((t) => offset(t.finished_at)));
export function Reliability({ operations = false }: { operations?: boolean }) {
  const [mode, select] = useState<(typeof modes)[number]>("concurrent");
  const [caseId, inspect] = useState(concurrent.results[0].case_id);
  const current = after[mode];
  const cases = current.results;
  return (
    <div className="reliability">
      <div className="row">
        <div>
          <span className="kicker">
            Saved benchmark · five controlled repairs
          </span>
          <h2>Reliability before and after rate limiting</h2>
        </div>
        <div className="switcher" role="group" aria-label="Execution mode">
          {modes.map((m) => (
            <button key={m} aria-pressed={m === mode} onClick={() => select(m)}>
              {m === "concurrent" ? "Concurrent" : "Sequential"}
            </button>
          ))}
        </div>
      </div>
      <div className="evidence">
        <div>
          <div className="matrix">
            {batches.map((batch, i) => {
              const run = batch[mode];
              return (
                <div className="outcomes" key={i}>
                  <span>
                    {i ? "After" : "Before"}
                    <small>{run.total_time.toFixed(2)} s</small>
                  </span>
                  {cases.map(({ case_id }, j) => {
                    const t = run.results.find((v) => v.case_id === case_id)!;
                    const passed = t.status === "awaiting_human_review";
                    const Icon = passed ? Check : X;
                    return (
                      <button
                        className={passed ? "passed" : "missed"}
                        aria-pressed={case_id === caseId}
                        key={case_id}
                        title={
                          names[case_id] +
                          " · " +
                          (passed ? "Awaiting human review" : "Failed")
                        }
                        onClick={() => inspect(case_id)}
                        onFocus={() => inspect(case_id)}
                        onMouseEnter={() => inspect(case_id)}
                      >
                        <Icon />
                        <span>{j + 1}</span>
                      </button>
                    );
                  })}
                  <b>
                    {run.successful}/{run.total_tasks}
                  </b>
                </div>
              );
            })}
          </div>
          <div className="caseReadout" aria-live="polite">
            <b>{names[caseId]}</b>{" "}
            {batches.map((batch, i) => {
              const r = batch[mode].results.find((t) => t.case_id === caseId)!;
              return (
                <small key={i}>
                  {i ? "After" : "Before"} ·{" "}
                  {r.status === "failed" ? "Failed" : "For review"} ·{" "}
                  {r.tests_executed} tests
                </small>
              );
            })}
          </div>
          <small>
            Each column tracks the same repair. Earlier batches ended with
            failures, so their shorter times do not measure a speedup.
          </small>
        </div>
        <div className="timings">
          <strong>Latest successful batches</strong>
          {modes.map((m) => (
            <div key={m} className="duration">
              <span>{m === "concurrent" ? "Concurrent" : "Sequential"}</span>
              <i
                style={{
                  width:
                    (100 * after[m].total_time) / sequential.total_time + "%",
                }}
              />
              <b>{after[m].total_time.toFixed(2)} s</b>
            </div>
          ))}
          <p>
            <b>{speed.toFixed(2)}×</b> parallel speedup ·{" "}
            <b>{(100 * (1 - 1 / speed)).toFixed(2)}%</b> less time
          </p>
          <small>
            Median API submission · {current.median_submission_ms.toFixed(2)} ms
            ({mode})
          </small>
        </div>
      </div>
      {operations && (
        <>
          <h3>Recorded concurrent execution</h3>
          <p>
            {concurrent.workers.length} independent worker processes ·{" "}
            {concurrent.overlapping_task_pairs} overlapping task pairs. The
            timeline spans worker activity only. Batch time also includes
            submission and completion tracking.
          </p>
          {concurrent.workers.map((pid) => (
            <div key={pid} className="lane">
              <small>PID {pid}</small>
              <div>
                {concurrent.results.map(
                  (t, j) =>
                    t.worker_pid === pid && (
                      <button
                        key={t.case_id}
                        aria-pressed={caseId === t.case_id}
                        title={
                          names[t.case_id] +
                          " · " +
                          offset(t.started_at).toFixed(2) +
                          "–" +
                          offset(t.finished_at).toFixed(2) +
                          " s"
                        }
                        onClick={() => {
                          select("concurrent");
                          inspect(t.case_id);
                        }}
                        style={{
                          left: (100 * offset(t.started_at)) / span + "%",
                          width:
                            (100 *
                              (offset(t.finished_at) - offset(t.started_at))) /
                              span +
                            "%",
                        }}
                      >
                        {j + 1} <span>{names[t.case_id]}</span>
                      </button>
                    ),
                )}
              </div>
            </div>
          ))}
          <small className="axis">
            <span>0 s · first task start</span>
            <span>{span.toFixed(2)} s · last finish</span>
          </small>
        </>
      )}
      <details open={operations}>
        <summary>Request admission and retries</summary>
        <p>
          <b>12 RPM</b> configured application budget · <b>15 RPM</b>{" "}
          historically observed Gemini limit. Both describe benchmark
          conditions. Live quota usage is unavailable.
        </p>
        <p>
          Workers compete for one expiring Redis key. An atomic SET with NX and
          PX admits one request at a time and spaces starts by 5.1 seconds at
          this budget. Other callers wait for expiry plus a small random delay.
        </p>
        <p>
          HTTP 429 triggers exponential backoff starting at 15 seconds, capped
          at 60 seconds before adding up to two seconds of jitter. This spreads
          retries across workers. The worker reports a sanitized provider code
          and category instead of the raw response.
        </p>
      </details>
    </div>
  );
}
