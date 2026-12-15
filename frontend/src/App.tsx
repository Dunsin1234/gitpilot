import { publicOnly } from "./build";
import "./refine.css";
import { useState, useEffect, useRef } from "react";
import {
  BrowserRouter,
  Routes,
  Route,
  NavLink,
  useLocation,
  useNavigate,
  Link,
} from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import { motion, MotionConfig } from "motion/react";
import {
  LockKeyhole,
  LogOut,
  House,
  Wrench,
  FolderGit2,
  Workflow,
  Server,
  ChartNoAxesCombined,
  Settings,
  PanelLeft,
  Search,
  Plus,
  X,
  Menu,
} from "lucide-react";
import { useCases, useHistory, useApi, type Ready } from "./api";
import { Workspace } from "./Workspace";
import {
  Overview,
  Infrastructure,
  Benchmarks,
  Architecture,
  Repository,
} from "./Pages";
import "@fontsource/pacifico/latin-400.css";
import { SignIn } from "./Account";
import { OwnerAccess, useSession, signOut } from "./session";
import { saved } from "./recordings.json";
const routes = [
  ["Overview", "/", House],
  ["Repair Workspace", "/repairs", Wrench],
  ["Repository Analysis", "/repository", FolderGit2],
  ["Agent Architecture", "/agents", Workflow],
  ["Infrastructure", "/infrastructure", Server],
  ["Benchmarks", "/benchmarks", ChartNoAxesCombined],
  ["Settings", "/settings", Settings],
] as const;
const choices = {
  Appearance: ["Light", "Dark", "System"],
  Density: ["Comfortable", "Compact"],
  Motion: ["System", "Reduced"],
  "Code size": ["13", "14", "16", "18"],
};
const defaults = {
  Appearance: "Light",
  Density: "Comfortable",
  Motion: "System",
  "Code size": "14",
};
function Palette({ close }: { close: () => void }) {
  const { mode } = useSession();
  const [q, set] = useState(""),
    ref = useRef<HTMLDialogElement>(null),
    go = useNavigate();
  const cases = useCases(),
    history = useHistory();
  const options = [
    ...routes.map(([name, path]) => [name, path]),
    ...(!publicOnly && mode === "owner"
      ? [["New repair", "/repairs"]]
      : saved.map((r, i) => ["Saved · " + r.name, "/repairs?saved=" + i])),
    ...(cases.data || []).map((c) => [
      "Repair · " + c.name,
      "/repairs?case=" + encodeURIComponent(c.case_id),
    ]),
    ...(history.data || []).map((t) => [
      t.issue + " · " + t.id,
      "/repairs/" + t.id,
    ]),
  ].filter(([name]) => name.toLowerCase().includes(q.toLowerCase()));
  function visit(path: string) {
    close();
    go(path);
  }
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  return (
    <dialog
      ref={ref}
      aria-label="Command palette"
      onCancel={close}
      onKeyDown={(e) => {
        if (["ArrowDown", "ArrowUp"].includes(e.key)) {
          e.preventDefault();
          const els = Array.from(
            e.currentTarget.querySelectorAll<HTMLElement>("input,button"),
          );
          els[
            (els.indexOf(document.activeElement as HTMLElement) +
              (e.key === "ArrowDown" ? 1 : -1) +
              els.length) %
              els.length
          ].focus();
        }
      }}
    >
      <div className="row">
        <input
          autoFocus
          aria-label="Search commands"
          placeholder="Search pages, cases and tasks"
          value={q}
          onChange={(e) => set(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && options.length) visit(options[0][1]);
          }}
        />
        <button onClick={close} aria-label="Close">
          <X />
        </button>
      </div>
      {options.map(([name, path]) => (
        <button key={name} onClick={() => visit(path)}>
          {name}
        </button>
      ))}
      {!options.length && <p>No results</p>}
    </dialog>
  );
}
function Shell() {
  const { mode } = useSession();
  const loc = useLocation();
  const owner = !publicOnly && mode === "owner";
  const go = useNavigate();
  const [login, showLogin] = useState(
    mode === "expired" || mode === "unavailable",
  );
  useEffect(() => {
    if (!owner && /^\/repairs\//.test(loc.pathname))
      go("/repairs", { replace: true });
  }, [owner, go, loc.pathname]);

  const [small, collapse] = useState(false),
    [open, menu] = useState(false),
    [cmd, palette] = useState(false);
  const [prefs, save] = useState<typeof defaults>(() => ({
    ...defaults,
    ...JSON.parse(localStorage.getItem("gitpilot") || "{}"),
  }));
  const ready = useApi<Ready>("/ready"),
    title =
      routes.find(
        ([, path]) => path === "/" + loc.pathname.split("/")[1],
      )?.[0] || "Overview";
  useEffect(() => {
    document.title = title + " · Gitpilot";
  }, [title]);
  useEffect(() => {
    localStorage.setItem("gitpilot", JSON.stringify(prefs));
    const el = document.documentElement;
    el.dataset.theme = prefs.Appearance;
    el.dataset.density = prefs.Density;
    el.dataset.motion = prefs.Motion;
    el.style.setProperty("--code", prefs["Code size"] + "px");
  }, [prefs]);
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (login) return;
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        palette((v) => !v);
      }
      if (e.key === "Escape") menu(false);
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [login]);
  return (
    <OwnerAccess.Provider value={() => showLogin(true)}>
      <MotionConfig
        reducedMotion={prefs.Motion === "Reduced" ? "always" : "user"}
      >
        <div
          className={"shell " + (small ? "small " : "") + (open ? "open" : "")}
        >
          <a className="skip" href="#main">
            Skip to content
          </a>
          <aside>
            <div className="row">
              <Link to="/" className="logo" onClick={() => menu(false)}>
                {small ? "G" : "Gitpilot"}
              </Link>
              <button
                className="desktop"
                aria-label="Toggle sidebar"
                onClick={() => collapse(!small)}
              >
                <PanelLeft />
              </button>
              <button
                className="mobile"
                aria-label="Close navigation"
                onClick={() => menu(false)}
              >
                <X />
              </button>
            </div>
            <nav>
              {routes.map(([name, path, Icon]) => (
                <NavLink
                  title={name}
                  key={path}
                  to={path}
                  onClick={() => menu(false)}
                >
                  {({ isActive }) => (
                    <>
                      {isActive && <motion.i layoutId="selection" />}
                      <Icon />
                      <span>{name}</span>
                    </>
                  )}
                </NavLink>
              ))}
            </nav>
          </aside>
          <div className="body">
            <header>
              <Link className="mobile logo" to="/">
                Gitpilot
              </Link>
              <button
                className="mobile"
                aria-expanded={open}
                aria-label="Menu"
                onClick={() => menu(true)}
              >
                <Menu />
              </button>
              <span className="crumb" data-mode={owner ? "Owner" : "Demo"}>
                {owner ? "Owner Workspace" : "Demo Mode"}
              </span>
              <span className="headerTitle">{title}</span>
              <button
                className="search"
                onClick={() => palette(true)}
                aria-label="Command palette"
              >
                <Search />
                <span>
                  Search{" "}
                  <kbd>
                    {/Mac|iPhone|iPad/.test(navigator.platform)
                      ? "Cmd+K"
                      : "Ctrl+K"}
                  </kbd>
                </span>
              </button>
              {owner && (
                <Link className="ready" to="/infrastructure">
                  <i
                    className={
                      ready.isError
                        ? "bad"
                        : ready.data?.status === "ready"
                          ? "ok"
                          : ""
                    }
                  />
                  {ready.isError
                    ? "Disconnected"
                    : ready.data?.status || "Checking"}
                </Link>
              )}
              {!publicOnly && (
                <button
                  className="account"
                  aria-label={owner ? "Sign out" : "Owner access"}
                  title={owner ? "Sign out" : "Owner access"}
                  onClick={() => (owner ? signOut() : showLogin(true))}
                >
                  {owner ? <LogOut /> : <LockKeyhole />}
                  <span>{owner ? "Sign out" : "Owner access"}</span>
                </button>
              )}
            </header>
            <main className="wrap" id="main" key={loc.pathname + loc.search}>
              <Routes>
                <Route path="/repairs/:id?" element={<Workspace />} />
                <Route path="/repository" element={<Repository />} />
                <Route path="/agents" element={<Architecture />} />
                <Route path="/benchmarks" element={<Benchmarks />} />
                <Route path="/infrastructure" element={<Infrastructure />} />
                <Route
                  path="/settings"
                  element={
                    <>
                      <h1>
                        Workspace <b>settings</b>
                      </h1>
                      <section className="settingArea">
                        <h2>Appearance</h2>
                        <p>Choose a theme or follow your device.</p>
                        <div className="themes">
                          {choices.Appearance.map((v) => (
                            <button
                              className={v}
                              key={v}
                              aria-pressed={prefs.Appearance === v}
                              onClick={() => save({ ...prefs, Appearance: v })}
                            >
                              <span className="swatch" />
                              {v}
                            </button>
                          ))}
                        </div>
                        <h2>Workspace preferences</h2>
                        {(Object.keys(choices) as (keyof typeof choices)[]).map(
                          (key, j) =>
                            key === "Appearance" ? null : (
                              <label className="setting" key={key}>
                                <span>
                                  {key}
                                  <small>
                                    {
                                      [
                                        "Choose a theme for this browser.",
                                        "Adjust table and panel spacing.",
                                        "Limit interface transitions and replay motion.",
                                        "Text size in code and test output, in pixels.",
                                      ][j]
                                    }
                                  </small>
                                </span>
                                <select
                                  value={prefs[key]}
                                  onChange={(e) =>
                                    save({ ...prefs, [key]: e.target.value })
                                  }
                                >
                                  {choices[key].map((v) => (
                                    <option key={v}>{v}</option>
                                  ))}
                                </select>
                              </label>
                            ),
                        )}
                        <h3>Code and spacing preview</h3>
                        <div className="sample">
                          <strong>def</strong> calculate_total(prices):
                          <br />
                          　　<strong>return</strong> sum(prices)
                        </div>
                      </section>
                    </>
                  }
                />
                <Route path="*" element={<Overview />} />
              </Routes>
            </main>
          </div>
          {!publicOnly && login && <SignIn close={() => showLogin(false)} />}
          {cmd && <Palette close={() => palette(false)} />}
        </div>
      </MotionConfig>
    </OwnerAccess.Provider>
  );
}
export function NewRepair() {
  return (
    <Link className="primary" to="/repairs">
      <Plus />
      New repair
    </Link>
  );
}
export default function App() {
  const { client, mode } = useSession();
  return (
    <QueryClientProvider key={mode} client={client}>
      <BrowserRouter>
        <Shell />
      </BrowserRouter>
    </QueryClientProvider>
  );
}
