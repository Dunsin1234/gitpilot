# Gitpilot public releases

The only production target is the existing `gitpilot` Worker at
https://gitpilot.dunsinn.workers.dev. The Worker uses its ASSETS binding
and the checked-in `wrangler.jsonc`, `worker.js` and `_headers`. No private
services or backend configuration are required.

## One-time setup

1. Review the files going into the default branch. Include the frontend Docker
   build inputs, all test suites, the benchmark fixtures, both workflows and
   this deployment directory including its npm lockfile. Exclude actual
   environment files, local credentials, caches and generated assets.
2. Enable Actions and allow the pinned GitHub-owned actions. Protect the default
   branch and require review for edits to workflows and deployment inputs.
3. Create the GitHub **production** environment. Limit deployment branches
   to the exact default branch, allow no tags and add a required reviewer
   where supported. This restriction matters because workflows can also be
   edited on other branches. Update the rule if the default branch changes.
4. Under **Settings → Secrets and variables → Actions**, configure two
   **repository secrets**. Set `CLOUDFLARE_ACCOUNT_ID` to the account that owns
   the existing Workers subdomain and `CLOUDFLARE_API_TOKEN` to a token scoped
   to Workers Scripts Edit on that account. No global key, DNS edits, backend
   credentials or Gemini key are needed.

The `production` environment controls deployment approvals and branch rules.
The credentials are currently repository secrets. Other eligible workflows
could reference them, so review workflow changes carefully. To restrict access
to that environment, explicitly migrate both secrets and remove the repository
copies after validating the migration.

## Release

CI runs on pushes, pull requests and manual dispatch. To release, record the
current production Worker version ID and source commit from the Cloudflare
deployment history and previous successful run. Choose **Actions → Deploy
Gitpilot public demo → Run workflow** on the default branch. Automatic
deployment is disabled. Approve the environment only after checking the commit.

The release runs the same CI jobs at the selected SHA. The frontend job tests
the Docker image on localhost and copies only `/srv/gitpilot` from that
container. The deployment job downloads the exact same-run artifact by ID,
checks the index SHA-256, copies `_headers` into `dist-public/` and runs
Wrangler 4.173.1 from `npm ci`. Only the publish step in this workflow references the Cloudflare secrets.
The checks and rollout share a concurrency group. A new run cannot cancel a
deployment in progress. Rerun the complete workflow if the one-day artifact
expires.

A fresh job checks the published index fingerprint, health, API isolation and
four Playwright tests against the existing URL. A failure after publication
marks the workflow failed and can leave the new version active.

## Rollback

1. Stop pending releases and confirm no publish step is still running.
2. In Cloudflare Workers & Pages, open **gitpilot → Deployments**. Select
   the last known-good version recorded before the release, choose **Rollback**
   and confirm. Check that the selected version receives all production traffic.
   See [Cloudflare rollback guidance](https://developers.cloudflare.com/workers/versions-and-deployments/rollbacks/).
3. Verify from the repository root with Node 24. Supply the previous index
   SHA-256 as the optional second argument to the HTTP check when available.

   ```bash
   export GITPILOT_DEMO_URL=https://gitpilot.dunsinn.workers.dev
   bash deploy/cloudflare/check-http.sh "$GITPILOT_DEMO_URL"
   cd frontend
   npm ci
   npx --no-install playwright install --with-deps chromium
   npm test
   ```

4. Revert the faulty change through a reviewed pull request before the next
   manual release. If Cloudflare cannot restore the prior version, use that
   reviewed revert and run the full deployment workflow on the default branch.
