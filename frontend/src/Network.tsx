import { useSession } from "./session";
import { Timer } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  ReactFlow,
  Background,
  Handle,
  Position,
  MarkerType,
  useReactFlow,
  ReactFlowProvider,
  type NodeProps,
  type Node,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import {
  siReact,
  siRedis,
  siFastapi,
  siPostgresql,
  siDocker,
  siCelery,
  siGooglegemini,
  siLanggraph,
  siQdrant,
} from "simple-icons";
import {
  Maximize2,
  Minimize2,
  Scan,
  Plus,
  Minus,
  SkipBack,
  SkipForward,
  RotateCcw,
  Play,
  Pause,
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
import { useApi, type Ready } from "./api";
const steps = [
  [
    "Analysis",
    SearchCode,
    "Issue → diagnosis",
    "Inspect the issue and repository context to identify the faulty behavior.",
    0,
    0,
  ],
  [
    "Planning",
    ListChecks,
    "Diagnosis → plan",
    "Translate the diagnosis into edits and checks.",
    1,
    0,
  ],
  [
    "Coding",
    CodeXml,
    "Plan → patch",
    "Generate a candidate and validate its patch. Each visit consumes one of three attempts.",
    2,
    0,
  ],
  [
    "Patch check",
    Split,
    "Supervisor · 01",
    "Route a valid patch to testing. Invalid patches enter debugging unless this is attempt three.",
    3,
    0,
  ],
  [
    "Testing",
    FlaskConical,
    "Patch → test output",
    "Run the candidate in an isolated Docker sandbox.",
    3,
    1,
  ],
  [
    "Test check",
    Split,
    "Supervisor · 02",
    "Pass to review, retry a regression failure or stop on timeout, output limit or infrastructure error.",
    2,
    2,
  ],
  [
    "Debugging",
    Bug,
    "Failure → feedback",
    "Turn patch errors or failed tests into feedback for the next coding attempt.",
    2,
    1,
  ],
  [
    "Review",
    GitPullRequest,
    "Patch → assessment",
    "Check the proposal against the issue and the regression results.",
    1,
    2,
  ],
  [
    "Human review",
    UserCheck,
    "Awaiting inspection",
    "The proposal is ready for a person to inspect. No approval or merge is performed.",
    0,
    2,
  ],
  [
    "Failed",
    XCircle,
    "Terminal state",
    "Execution stops after three unsuccessful attempts or an unrecoverable sandbox error.",
    3,
    2,
  ],
] as const;
const services = [
  [
    "React",
    siReact,
    "Browser",
    "The workspace submits requests and polls task and event endpoints.",
    0,
    0,
  ],
  [
    "FastAPI",
    siFastapi,
    "HTTP API",
    "Validates requests, persists tasks, dispatches controlled cases and serves repository analysis.",
    1,
    0,
  ],
  [
    "Redis",
    siRedis,
    "Broker",
    "Brokers repair messages for Celery. Reachability does not verify workers.",
    2,
    0,
  ],
  [
    "Celery",
    siCelery,
    "Worker",
    "Loads a queued task, runs the graph and records the result. Worker health is not reported.",
    3,
    0,
  ],
  [
    "PostgreSQL",
    siPostgresql,
    "Persistence",
    "Stores repair tasks and their lifecycle events.",
    1,
    1,
  ],
  [
    "LangGraph",
    siLanggraph,
    "Orchestration",
    "Coordinates repository analysis and the bounded repair workflow.",
    3,
    1,
  ],
  [
    "Gemini",
    siGooglegemini,
    "Model",
    "Generates agent responses from context and feedback.",
    2,
    2,
  ],
  [
    "Retrieval",
    siQdrant,
    "FastEmbed · Qdrant",
    "Selects repository context using source chunks and cached embeddings during analysis.",
    1,
    2,
  ],
  [
    "Docker",
    siDocker,
    "Sandbox",
    "Executes regression tests on a candidate patch.",
    3,
    2,
  ],
  [
    "Rate limiter",
    Timer,
    "Redis · admission",
    "An atomic Redis reservation spaces Gemini calls across workers. The benchmark used 12 RPM against a historically observed 15 RPM provider limit. Live quota data is unavailable.",
    2,
    1,
  ],
] as const;
type Item = (typeof steps)[number] | (typeof services)[number];
const routes = {
  "Passing tests": [0, 1, 2, 3, 4, 5, 7, 8],
  "Invalid patch": [0, 1, 2, 3, 6, 2, 3, 4, 5, 7, 8],
  "Failed tests": [0, 1, 2, 3, 4, 5, 6, 2, 3, 4, 5, 6, 2, 3, 4, 5, 9],
  "Sandbox timeout": [0, 1, 2, 3, 4, 5, 9],
  "Patch limit": [0, 1, 2, 3, 6, 2, 3, 6, 2, 3, 9],
};
type EdgeSpec = [number, number, string, string?];
const flow: EdgeSpec[] = [
  [0, 1, "rl"],
  [1, 2, "rl"],
  [2, 3, "rl"],
  [3, 4, "bt", "Valid"],
  [3, 6, "lr", "Invalid"],
  [3, 9, "rr", "Limit"],
  [4, 5, "lr", "Results"],
  [5, 6, "tb", "Retry"],
  [6, 2, "tb", "Revise"],
  [5, 7, "lr", "Pass"],
  [7, 8, "lr"],
  [5, 9, "rl", "Stop"],
];
const topology: EdgeSpec[] = [
  [0, 1, "rl", "HTTP"],
  [1, 2, "rl", "Queue"],
  [2, 3, "rl", "Jobs"],
  [1, 4, "bt", "Store"],
  [3, 4, "bt", "Persist"],
  [3, 5, "bt", "Run"],
  [1, 5, "tr", "Analyze"],
  [5, 9, "lr", "Admit"],
  [9, 6, "bt"],
  [9, 2, "tb"],
  [5, 7, "bt", "Context"],
  [5, 8, "bt", "Test"],
];
const ports = {
  t: Position.Top,
  b: Position.Bottom,
  l: Position.Left,
  r: Position.Right,
};
type Data = { item: Item; active: boolean; pick: () => void; status?: string };
function Tile({ data }: { data: Data }) {
  const [name, Icon, tag] = data.item;
  return (
    <>
      <button
        className={"vertex " + (name === "Failed" ? "failure" : "")}
        aria-label={name}
        aria-pressed={data.active}
        onClick={data.pick}
      >
        {"path" in Icon ? (
          <svg viewBox="0 0 24 24" fill={"#" + Icon.hex}>
            <path d={Icon.path} />
          </svg>
        ) : (
          <Icon />
        )}
        <span>
          {name}
          <small>{data.status || tag}</small>
        </span>
      </button>
      {Object.entries(ports).flatMap(([id, position]) =>
        (["source", "target"] as const).map((type) => (
          <Handle
            type={type}
            key={id + type}
            id={id + type}
            position={position}
          />
        )),
      )}
    </>
  );
}
const nodeTypes = {
  tile: (props: NodeProps<Node<Data>>) => <Tile data={props.data} />,
};
function Canvas({ infra }: { infra: boolean }) {
  const [portrait, orient] = useState(false);
  const [scenario, choose] = useState<keyof typeof routes>("Passing tests"),
    [step, set] = useState(0),
    [running, play] = useState(false),
    [selected, pick] = useState(infra ? 1 : 0),
    [full, expand] = useState(false);
  const path = routes[scenario],
    items = infra ? services : steps,
    connections = infra ? topology : flow,
    item = items[selected],
    graph = useReactFlow(),
    box = useRef<HTMLDivElement>(null);
  const health = useApi<{ status: string }>(infra ? "/health" : ""),
    ready = useApi<Ready>(infra ? "/ready" : "");
  const state: Record<number, string> =
    useSession().mode !== "owner"
      ? { 3: "Unverified" }
      : {
          1: health.isError ? "Unreachable" : health.data?.status || "Checking",
          2: ready.isError
            ? "Unknown"
            : ready.data?.services?.redis || "Unknown",
          4: ready.isError
            ? "Unknown"
            : ready.data?.services?.postgres || "Unknown",
          3: "Unverified",
        };
  function seek(n: number) {
    set(n);
    pick(path[n]);
    play(false);
  }
  useEffect(() => {
    if (!running) return;
    const t = setTimeout(() => {
      if (step + 1 < path.length) {
        set(step + 1);
        pick(path[step + 1]);
      } else play(false);
    }, 1350);
    return () => clearTimeout(t);
  }, [running, step, path]);
  const fit = useCallback(() => {
    const vertical = (box.current?.clientWidth ?? 900) < 610;
    orient(vertical);
    graph.fitBounds(
      vertical
        ? { x: -64, y: -55, width: 699, height: 622 }
        : { x: -28, y: -65, width: 975, height: 525 },
      { padding: 0 },
    );
  }, [graph]);
  useEffect(() => {
    const ro = new ResizeObserver(fit);
    ro.observe(box.current!);
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") expand(false);
    };
    window.addEventListener("keydown", key);
    return () => {
      ro.disconnect();
      window.removeEventListener("keydown", key);
    };
  }, [fit]);
  const nodes = items.map((it, i) => ({
    id: String(i),
    type: "tile",
    position: portrait
      ? { x: it[5] * 209, y: it[4] * 143 }
      : { x: it[4] * 240, y: it[5] * 165 },
    data: {
      item: it,
      pick: () => {
        play(false);
        pick(i);
      },
      active: selected === i,
      status: infra ? state[i] : undefined,
    },
  }));
  const edges = connections.map(([a, b, ports, label]) => {
    const current = !infra && path[step - 1] === a && path[step] === b;
    const focus = current || ((infra || !running) && selected === a);
    const stroke = focus
      ? "var(--pine)"
      : b === 9 && !infra
        ? "var(--red)"
        : "var(--wire)";
    return {
      id: a + "-" + b,
      source: String(a),
      target: String(b),
      sourceHandle:
        (portrait ? "tblr"["lrtb".indexOf(ports[0])] : ports[0]) + "source",
      targetHandle:
        (portrait ? "tblr"["lrtb".indexOf(ports[1])] : ports[1]) + "target",
      type: "smoothstep",
      pathOptions: { offset: 32, borderRadius: 14 },
      label,
      labelStyle: { fill: "var(--ink)", fontSize: 12 },
      labelBgStyle: { fill: "var(--bg)" },
      animated: current && running,
      style: { stroke, strokeWidth: focus ? 3 : 1.6 },
      markerEnd: {
        type: MarkerType.ArrowClosed,
        color: stroke,
        width: 17,
        height: 17,
      },
    };
  });
  return (
    <div className={"network " + (full ? "expanded" : "")}>
      <div className="row nethead">
        {infra ? (
          <b>Service map · dependencies</b>
        ) : (
          <>
            <label>
              Scenario{" "}
              <select
                aria-label="Workflow path"
                value={scenario}
                onChange={(e) => {
                  choose(e.target.value as keyof typeof routes);
                  seek(0);
                }}
              >
                {Object.keys(routes).map((k) => (
                  <option key={k}>{k}</option>
                ))}
              </select>
            </label>
            <small>Architecture demo · no live telemetry</small>
          </>
        )}
        <div className="tools">
          {[Minus, Plus, Scan, full ? Minimize2 : Maximize2].map((I, j) => (
            <button
              key={j}
              title={
                ["Zoom out", "Zoom in", "Fit graph", "Toggle fullscreen"][j]
              }
              onClick={() =>
                [
                  () => graph.zoomOut(),
                  () => graph.zoomIn(),
                  fit,
                  () => expand(!full),
                ][j]()
              }
            >
              <I />
            </button>
          ))}
        </div>
      </div>
      <div className="mapbody">
        <div ref={box} className="canvas">
          <ReactFlow
            nodes={nodes}
            edges={edges}
            nodeTypes={nodeTypes}
            nodesDraggable={false}
            nodesConnectable={false}
            elementsSelectable={false}
            nodesFocusable={false}
            minZoom={0.18}
            onInit={fit}
          >
            <Background gap={18} color="var(--wire)" size={1} />
          </ReactFlow>
        </div>
        <div className="inspector">
          <small>
            {infra
              ? "Service details"
              : "Step " +
                (step + 1) +
                " / " +
                path.length +
                " · " +
                path.slice(0, step + 1).filter((v) => v === 2).length +
                "/3 attempts"}
          </small>
          <div className="enter" key={selected}>
            <h2>{item[0]}</h2>
            <strong>{item[2]}</strong>
            <p>{item[3]}</p>
            {infra && (
              <p>Availability · {state[selected] || "Not monitored"}</p>
            )}
            <small>Outgoing routes</small>
            {connections
              .filter(([a]) => a === selected)
              .map(([, b, , label]) => (
                <button
                  key={b}
                  onClick={() => {
                    play(false);
                    pick(b);
                  }}
                >
                  {label || "Next"} → {items[b][0]}
                </button>
              ))}
            {!connections.some(([a]) => a === selected) && (
              <p>{infra ? "Endpoint" : "End of workflow"}</p>
            )}
          </div>
        </div>
      </div>
      {!infra && (
        <div className="player">
          <div className="tools">
            <button title="Restart" onClick={() => seek(0)}>
              <RotateCcw />
            </button>
            <button
              title="Previous step"
              disabled={!step}
              onClick={() => seek(step - 1)}
            >
              <SkipBack />
            </button>
            <button
              className="primary"
              onClick={() => {
                if (step === path.length - 1) seek(0);
                else pick(path[step]);
                play(!running);
              }}
            >
              {running ? <Pause /> : <Play />}
              {running ? "Pause" : "Replay"}
            </button>
            <button
              title="Next step"
              disabled={step === path.length - 1}
              onClick={() => seek(step + 1)}
            >
              <SkipForward />
            </button>
          </div>
          <div className="ticks">
            {path.map((v, j) => (
              <button
                key={j}
                title={j + 1 + " · " + steps[v][0]}
                aria-current={j === step ? "step" : undefined}
                className={j <= step ? "past" : ""}
                onClick={() => seek(j)}
              >
                {j + 1}
              </button>
            ))}
          </div>
          <b>{steps[path[step]][0]}</b>
        </div>
      )}
    </div>
  );
}
export default function Network({ infra = false }: { infra?: boolean }) {
  return (
    <ReactFlowProvider>
      <Canvas infra={infra} />
    </ReactFlowProvider>
  );
}
