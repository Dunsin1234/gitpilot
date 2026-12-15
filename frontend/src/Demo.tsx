import { useState } from "react";
import { Link } from "react-router-dom";
import { Workflow, ChartGantt, ArrowUpRight, CheckCircle2 } from "lucide-react";
import { PrivateAction } from "./Account";
import { saved } from "./recordings.json";
import { Patch } from "./Patch";

// Editorial explanations of the recorded diffs. The repair baseline did
// not preserve model output or per-stage timestamps.
const notes = [
  [
    "Cart totals include an extra 10",
    "The function adds a fixed charge after summing the prices. Even an empty cart returns 10.",
    "Return the sum directly. Check empty carts, zero prices and multiple items.",
  ],
  [
    "Binary search skips the final candidate",
    "When the bounds meet, the loop exits before checking the last remaining element.",
    "Include equal bounds in the loop condition. Check a single element and targets at either end.",
  ],
  [
    "Removing duplicates changes the order",
    "Sorting the set discards the order in which values first appeared.",
    "Build an insertion-ordered dictionary from the values and return its keys as a list.",
  ],
  [
    "Touching intervals stay separate",
    "The strict comparison skips shared endpoints. A nested interval can also shorten the merged range.",
    "Merge on equal endpoints and keep the larger end value. Check adjacent and nested intervals.",
  ],
  [
    "Empty input causes division by zero",
    "The average divides the sum by the number of elements, which can be zero.",
    "Return zero for empty input and keep the existing calculation for nonempty lists.",
  ],
];
export function CaseNotes({ index }: { index: number }) {
  const [title, analysis, plan] = notes[index];
  return (
    <div className="notes">
      <small>Illustrative walkthrough</small>
      <h3>{title}</h3>
      <p>
        <b>Analysis</b>　{analysis}
      </p>
      <p>
        <b>Implementation plan</b>　{plan}
      </p>
    </div>
  );
}
export function DemoOverview() {
  const [index, pick] = useState(0);
  const r = saved[index];
  return (
    <>
      <div className="row">
        <h1>
          Engineering <b>overview</b>
        </h1>
        <Link className="primary" to={"/repairs?saved=" + index}>
          Explore repair <ArrowUpRight />
        </Link>
      </div>
      <p>
        Explore five autonomous repairs from a recorded benchmark. Select a case
        to inspect its patch.
      </p>
      <section className="showcase">
        <div className="caseList">
          <strong className="kicker">Saved repairs</strong>
          {saved.map((item, i) => (
            <button
              key={item.name}
              aria-pressed={i === index}
              onClick={() => pick(i)}
            >
              <CheckCircle2 />
              <span>{item.name}</span>
              <small>{item.latency.toFixed(2)} s</small>
            </button>
          ))}
          <Link to="/benchmarks">
            Compare benchmarks <ArrowUpRight />
          </Link>
        </div>
        <div className="featured" key={index}>
          <div className="row">
            <h2>{notes[index][0]}</h2>
            <strong>{r.tests_executed} tests passed</strong>
          </div>
          <Patch patch={r.patch} />
          <p>{notes[index][1]}</p>
          <Link to={"/repairs?saved=" + index}>
            View plan and regression output →
          </Link>
        </div>
      </section>
      <div className="report demoLinks">
        <div>
          <strong className="kicker">
            <Workflow /> Agent architecture
          </strong>
          <h2>Follow a failed test</h2>
          <p>
            Step through the debugging loop and see how a patch returns for
            another test run.
          </p>
          <Link to="/agents">Explore the workflow →</Link>
        </div>
        <div>
          <strong className="kicker">
            <ChartGantt /> Recorded concurrency
          </strong>
          <h2>Five repairs across two workers</h2>
          <p>
            Inspect overlapping tasks and compare results before and after rate
            limiting.
          </p>
          <Link to="/infrastructure">Inspect the timeline →</Link>
        </div>
      </div>
    </>
  );
}
export function DemoRepository() {
  const [index, pick] = useState(0);
  return (
    <>
      <h1>
        Repository <b>analysis</b>
      </h1>
      <PrivateAction>
        Live analysis uses the owner’s AI account. Explore a saved repair below
        without sending a request.
      </PrivateAction>
      <section className="explorer">
        <div>
          <label>
            Saved repair
            <select
              value={index}
              onChange={(e) => pick(Number(e.target.value))}
            >
              {saved.map((r, i) => (
                <option value={i} key={r.name}>
                  {r.name}
                </option>
              ))}
            </select>
          </label>
          <CaseNotes index={index} />
        </div>
        <div>
          <h2>Recorded patch</h2>
          <Patch key={index} patch={saved[index].patch} />
          <Link to={"/repairs?saved=" + index}>
            Inspect regression results →
          </Link>
        </div>
      </section>
    </>
  );
}
