import { useEffect, useState } from "react";
import { Copy, Download, Maximize, Minimize } from "lucide-react";
import { parseDiff } from "react-diff-view";
import hljs from "highlight.js/lib/core";
import python from "highlight.js/lib/languages/python";
hljs.registerLanguage("python", python);
export default function Patch({ patch }: { patch: string }) {
  const [split, set] = useState(false),
    [full, expand] = useState(false),
    [file, choose] = useState(0),
    [copy, copied] = useState("Copy");
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") expand(false);
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, []);
  const files = (() => {
    try {
      const text = patch.endsWith("\n") ? patch : patch + "\n";
      const normalized = text.includes("diff --git ")
        ? text
        : text.replace(
            /^--- ([^\n]+)\n\+\+\+ ([^\n]+)\n(?=@@ )/gm,
            "diff --git $1 $2\n$&",
          );
      return parseDiff(normalized);
    } catch {
      return [];
    }
  })();
  function download() {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([patch], { type: "text/plain" }));
    a.download = "proposal.patch";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 500);
  }
  type Change = (typeof files)[number]["hunks"][number]["changes"][number];
  function cell(c: Change | undefined, side: string) {
    const old =
      c?.type === "normal"
        ? c.oldLineNumber
        : c?.type === "delete"
          ? c.lineNumber
          : "";
    const next =
      c?.type === "normal"
        ? c.newLineNumber
        : c?.type === "insert"
          ? c.lineNumber
          : "";
    return (
      <div className={"line " + (c?.type || "")} key={side}>
        {side !== "right" && <i>{old}</i>}
        {side !== "left" && <i>{next}</i>}
        <span>
          {c?.type === "insert" ? "+" : c?.type === "delete" ? "−" : " "}
        </span>
        <code
          dangerouslySetInnerHTML={{
            __html: hljs.highlight(c?.content || "", { language: "python" })
              .value,
          }}
        />
      </div>
    );
  }
  return (
    <div className={full ? "viewer full" : "viewer"}>
      <div className="tools">
        <label className="patchFile">
          File
          <select
            aria-label="Patch file"
            value={file}
            onChange={(e) => choose(+e.target.value)}
          >
            {files.map((f, j) => (
              <option key={j} value={j}>
                {f.newPath ||
                  f.oldPath ||
                  patch.match(/^\+\+\+ (?:b\/)?([^\n]+)/m)?.[1] ||
                  "Proposed patch"}
              </option>
            ))}
          </select>
        </label>
        <button onClick={() => set(!split)}>
          {split ? "Unified" : "Split"}
        </button>
        <button
          onClick={async () => {
            try {
              await navigator.clipboard.writeText(patch);
              copied("Copied");
            } catch {
              copied("Copy failed");
            }
          }}
        >
          <Copy />
          {copy}
        </button>
        <button
          title="Download patch"
          aria-label="Download patch"
          onClick={download}
        >
          <Download />
        </button>
        <button aria-label="Toggle fullscreen" onClick={() => expand(!full)}>
          {full ? <Minimize /> : <Maximize />}
        </button>
      </div>
      <div className="scroll" tabIndex={0}>
        {files[file]?.hunks.length ? (
          files[file].hunks.map((h, j) => {
            const pairs: [Change | undefined, Change | undefined][] = [];
            let inserts = 0;
            for (const c of h.changes) {
              if (c.type === "normal") {
                pairs.push([c, c]);
                inserts = pairs.length;
              } else if (c.type === "delete") {
                pairs.push([c, undefined]);
              } else if (inserts < pairs.length) {
                pairs[inserts++][1] = c;
              } else {
                pairs.push([undefined, c]);
                inserts = pairs.length;
              }
            }
            return (
              <div className="hunk" key={j}>
                <div className="range">{h.content}</div>
                {split
                  ? pairs.map(([a, b], k) => (
                      <div className="pair" key={k}>
                        {cell(a, "left")}
                        {cell(b, "right")}
                      </div>
                    ))
                  : h.changes.map((c, k) => cell(c, String(k)))}
              </div>
            );
          })
        ) : (
          <pre>{patch}</pre>
        )}
      </div>
    </div>
  );
}
