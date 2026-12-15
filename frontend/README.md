# Gitpilot public demo

Run these commands from the repository root. The image builds from the frontend
alone and serves the read-only demo on port 8080.

```sh
docker build -t gitpilot-demo:local ./frontend
docker run -d --name gitpilot-demo --read-only \
  --tmpfs /tmp:rw,noexec,nosuid,size=16m --cap-drop ALL \
  --security-opt=no-new-privileges -p 127.0.0.1:18080:8080 gitpilot-demo:local
curl -fsS http://127.0.0.1:18080/healthz
```

Open http://127.0.0.1:18080/ to explore the recordings. No backend, credentials,
Docker socket, or mounted application files are needed. With a read-only root
filesystem, keep the temporary filesystem at `/tmp` for Nginx.

From `frontend/`, with Node 24, dependencies and Playwright Chromium installed,
run the public tests against the container.

```sh
GITPILOT_DEMO_URL=http://127.0.0.1:18080 npm test
```

Unset `GITPILOT_DEMO_URL` for the standard regression suite. The Docker build
always sets `VITE_PUBLIC_DEMO_ONLY=true`. For a standalone public build without
Docker use `VITE_PUBLIC_DEMO_ONLY=true npm run build`. The normal `npm run build`
with that flag unset retains owner authentication. Never copy the standard build
into the public image. Runtime flags cannot change an already compiled bundle.

Public records come from `src/recordings.json`. Review changes to this snapshot
before publishing. Keep database exports, task identifiers and worker process IDs
out of the snapshot. Run `docker stop gitpilot-demo` to stop the local preview.

---

# React + TypeScript + Vite

This template provides a minimal setup to get React working in Vite with HMR and some Oxlint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the Oxlint configuration

If you are developing a production application, we recommend enabling type-aware lint rules by installing `tsrs` and editing `.oxlintrc.json`:

```json
{
  "$schema": "./node_modules/oxlint/configuration_schema.json",
  "plugins": ["react", "typescript", "oxc"],
  "options": {
    "typeAware": true
  },
  "rules": {
    "react/rules-of-hooks": "error",
    "react/only-export-components": ["warn", { "allowConstantExport": true }]
  }
}
```

See the [Oxlint rules documentation](https://oxc.rs/docs/guide/usage/linter/rules) for the full list of rules and categories.
