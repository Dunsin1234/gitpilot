import { useQuery } from "@tanstack/react-query";
export type Case = {
  name: string;
  case_id: string;
  issue: string;
  test_count: number;
};
export type Status =
  "pending" | "queued" | "running" | "failed" | "awaiting_human_review";
export type Task = {
  id: string;
  issue: string;
  status: Status;
  attempts: number;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
};
export type Result = {
  analysis?: string;
  plan?: string;
  review?: string;
  patch?: string;
  patch_error?: string;
  tests_passed?: boolean;
  tests_executed?: number;
  test_result?: { output?: string; status?: string };
  worker_pid?: number;
  execution_time?: number;
};
export type Detail = Task & {
  result: Result | null;
  error: string | null;
  updated_at: string;
  payload: { case_id?: string };
};
export type EventRow = {
  id: string;
  to_status: Status;
  message: string | null;
  created_at: string;
};
export type Metrics = {
  total_tasks: number;
  successful_tasks: number;
  failed_tasks: number;
  completed_tasks: number;
  active_tasks: number;
  success_rate: number | null;
  status_counts: Record<Status, number>;
};
export type Ready = {
  status: string;
  services: { postgres: string; redis: string };
};
export type Analysis = {
  issue: string;
  analysis: string;
  plan: string;
  status: string;
  commit: string | null;
  repository_url: string | null;
  selected_files: string[];
  execution_time: number;
};
export const done = (s?: Status) =>
  s === "awaiting_human_review" || s === "failed";
export const label = (s: string) => s.replaceAll("_", " ");
export const date = (s: string) => new Date(s).toLocaleString();
export const repairs = "/api/v1/repairs";

type TaskRequest = { issue: string; repository_url: string | null };
type GitHubIssueRequest = { issue_url: string };

export function analyze(
  fields: FormData,
  github: boolean,
  signal: AbortSignal,
) {
  const url = String(
    fields.get(github ? "issue_url" : "repository_url") ?? "",
  ).trim();
  if (github) {
    const body: GitHubIssueRequest = { issue_url: url };
    return request<Analysis>("/api/v1/tasks/github-issue", signal, body, null);
  }
  const body: TaskRequest = {
    issue: String(fields.get("issue") ?? ""),
    repository_url: url || null,
  };
  return request<Analysis>("/api/v1/tasks/analyze", signal, body, null);
}

// Only display public task errors. Unknown upstream messages and Pydantic
// input/context can contain secrets or entire submitted issues.
const publicDetails = new Set([
  "Enter a valid HTTPS GitHub repository URL.",
  "Invalid repository name.",
  "Invalid GitHub issue URL",
  "Pull requests are not supported yet",
  "Invalid repository name",
  "GitHub issue not found",
  "GitHub access restricted or rate limited",
  "GitHub API request failed",
  "Unable to connect to GitHub",
  "Repository inspection failed",
  "Task execution failed",
]);
function responseError(status: number, detail: unknown) {
  const validation = status === 400 || status === 422;
  const provider =
    [429, 502, 503, 504].includes(status) ||
    detail === "GitHub issue not found";
  const kind = validation
    ? "Validation error"
    : provider
      ? "Provider error"
      : status >= 500
        ? "Server error"
        : "Request error";
  let message = validation
    ? "Check the issue and URL format."
    : status === 404
      ? "Resource not found."
      : provider
        ? "The upstream service is unavailable. Try again later."
        : "The API could not complete the request.";
  if (typeof detail === "string" && publicDetails.has(detail)) message = detail;
  if (status === 422 && Array.isArray(detail)) {
    const errors = detail.flatMap((e) => {
      const field = Array.isArray(e?.loc) ? e.loc.at(-1) : null;
      const label =
        field === "issue"
          ? "Issue description"
          : field === "repository_url"
            ? "Repository URL"
            : field === "issue_url"
              ? "Issue URL"
              : null;
      if (!label) return [];
      if (e.type === "missing") return [label + " is required."];
      if (
        typeof e.msg === "string" &&
        /^String should have at (least|most) \d{1,5} characters$/.test(e.msg)
      )
        return [label + " " + e.msg.slice(7) + "."];
      return [label + " is invalid."];
    });
    if (errors.length) message = errors.join(" ");
  }
  return new Error(kind + " (" + status + "). " + message);
}
export async function request<T>(
  path: string,
  signal: AbortSignal,
  body?: object,
  timeoutMs: number | null = body ? 180000 : 12000,
): Promise<T> {
  // Synchronous analyses run until completion or explicit cancellation.
  const active =
    timeoutMs === null
      ? signal
      : AbortSignal.any([signal, AbortSignal.timeout(timeoutMs)]);
  let response: Response;
  let json;
  try {
    response = await fetch(
      (import.meta.env.VITE_API_BASE || "/backend") + path,
      {
        signal: active,
        ...(body
          ? {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify(body),
            }
          : {}),
      },
    );
    json = await response.json().catch((error) => {
      if (error instanceof SyntaxError) return null;
      throw error;
    });
  } catch (error) {
    if (signal.aborted) throw error;
    throw new Error(
      active.aborted
        ? "Request timed out."
        : "Network error. Check your connection to the API.",
    );
  }
  if (path === "/ready" && response.status === 503 && json?.services)
    return json;
  if (!response.ok || !json) {
    if (json?.detail?.task_id && path === repairs)
      return { ...json.detail, uncertain: true };
    if (response.ok) throw new Error("Server error. Invalid API response.");
    throw responseError(response.status, json?.detail);
  }
  return json;
}
export function useApi<T>(path: string, interval: number | false = 15000) {
  return useQuery({
    queryKey: [path],
    queryFn: ({ signal }) => request<T>(path, signal),
    enabled: !!path,
    refetchInterval: interval,
  });
}
export function useHistory() {
  return useApi<Task[]>(repairs + "?limit=100", 6500);
}
export function useCases() {
  return useApi<Case[]>(repairs + "/cases", false);
}
export function useTask(id: string) {
  const path = id ? repairs + "/" + encodeURIComponent(id) : "";
  return useQuery({
    queryKey: [path],
    enabled: !!id,
    queryFn: ({ signal }) => request<Detail>(path, signal),
    refetchInterval: (q) => (done(q.state.data?.status) ? false : 2200),
  });
}
export function useEvents(id: string, status?: Status) {
  return useQuery({
    queryKey: ["events", id, status],
    enabled: !!id,
    queryFn: ({ signal }) =>
      request<EventRow[]>(
        repairs + "/" + encodeURIComponent(id) + "/events",
        signal,
      ),
    refetchInterval: done(status) ? false : 3000,
  });
}
