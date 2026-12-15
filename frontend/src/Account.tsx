import { publicOnly } from "./build";
import { useContext, useEffect, useRef, useState } from "react";
import { Eye, EyeOff, LockKeyhole, X, ArrowRight } from "lucide-react";
import { OwnerAccess, signIn, useSession } from "./session";

export function PrivateAction({ children }: { children: string }) {
  const open = useContext(OwnerAccess);
  if (publicOnly)
    return (
      <p>
        Historical repair recordings · Read only. Live execution is unavailable
        in this demo.
      </p>
    );
  return (
    <div className="privateAction">
      <LockKeyhole aria-hidden="true" />
      <span>{children}</span>
      <button onClick={open}>
        Owner access <ArrowRight />
      </button>
    </div>
  );
}
export function SignIn({ close }: { close: () => void }) {
  const modal = useRef<HTMLDialogElement>(null);
  const pending = useRef<AbortController | null>(null);
  const [visible, toggle] = useState(false);
  const [busy, setBusy] = useState(false);
  const { mode } = useSession();
  const [error, setError] = useState(
    mode === "expired"
      ? "Your session ended. Enter a valid token to continue."
      : mode === "unavailable"
        ? "Owner authentication is unavailable. Check the server configuration."
        : "",
  );
  useEffect(() => {
    modal.current?.showModal();
    return () => pending.current?.abort();
  }, []);
  return (
    <dialog
      ref={modal}
      className="signin"
      aria-labelledby="ownerTitle"
      onCancel={close}
    >
      <div className="row">
        <span className="kicker">
          <LockKeyhole /> Private workspace
        </span>
        <button aria-label="Close sign-in" onClick={close}>
          <X />
        </button>
      </div>
      <h2 id="ownerTitle">Owner sign-in</h2>
      <p>
        Use your Gitpilot access token to run repairs, analyze repositories and
        review private history.
      </p>
      <form
        autoComplete="off"
        onSubmit={async (e) => {
          e.preventDefault();
          if (pending.current) return;
          const input = e.currentTarget.querySelector("input")!;
          const token = input.value.trim();
          input.value = "";
          toggle(false);
          if (!token || /[^!-~]/.test(token)) {
            setError("Enter a valid access token.");
            return;
          }
          const controller = new AbortController();
          pending.current = controller;
          setBusy(true);
          setError("");
          try {
            await signIn(token, controller.signal);
          } catch (error) {
            if (controller.signal.aborted) return;
            setError(
              error instanceof Error && error.name === "TimeoutError"
                ? "Network timeout. Try again."
                : (error as Error).message,
            );
            setBusy(false);
            pending.current = null;
            input.focus();
          }
        }}
      >
        <label htmlFor="access">Access token</label>
        <div className="tokenField">
          <input
            id="access"
            required
            autoFocus
            readOnly={busy}
            type={visible ? "text" : "password"}
            autoComplete="off"
            autoCapitalize="none"
            spellCheck={false}
            placeholder="Paste your token"
            aria-describedby="lifetime"
          />
          <button
            type="button"
            disabled={busy}
            aria-label={visible ? "Hide token" : "Show token"}
            onClick={() => toggle(!visible)}
          >
            {visible ? <EyeOff /> : <Eye />}
          </button>
        </div>
        {error && <p role="alert">{error}</p>}
        <small id="lifetime">
          Held in memory until you refresh or sign out.
        </small>
        <button className="primary" disabled={busy}>
          {busy ? "Verifying…" : "Sign in"}
          <ArrowRight />
        </button>
        <button type="button" onClick={close}>
          Continue in demo mode
        </button>
      </form>
    </dialog>
  );
}
