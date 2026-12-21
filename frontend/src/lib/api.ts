import type {
  RepositoryItem,
  ReviewPackage,
  RunDetail,
  RunSummary,
  UserProfile,
} from "./types";

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(message: string, status: number, code = "api_error") {
    super(message);
    this.status = status;
    this.code = code;
  }
}

const DEFAULT_API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export function createApiClient(
  baseUrl: string = DEFAULT_API_BASE,
  fetchImpl: typeof fetch = fetch
) {
  async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const resp = await fetchImpl(`${baseUrl}${path}`, {
      ...init,
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
        ...(init.headers ?? {}),
      },
    });
    if (!resp.ok) {
      let detail = `Request failed (${resp.status})`;
      let code = "api_error";
      try {
        const body = (await resp.json()) as { detail?: string; error?: string };
        if (body.detail) detail = body.detail;
        if (body.error) code = body.error;
      } catch {
        // non-JSON error body
      }
      throw new ApiError(detail, resp.status, code);
    }
    return (await resp.json()) as T;
  }

  return {
    getLoginUrl: () => request<{ authorize_url: string; state: string }>("/auth/github/login"),
    getMe: () => request<UserProfile>("/auth/me"),
    logout: () => request<{ status: string }>("/auth/logout", { method: "POST" }),
    listRepositories: () => request<RepositoryItem[]>("/repos"),
    listRuns: () => request<RunSummary[]>("/runs"),
    createRun: (payload: {
      repository_id: number;
      workspace?: string;
      checks: Record<string, string>;
      image?: string;
    }) =>
      request<RunSummary>("/runs", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    getRun: (runId: string) => request<RunDetail>(`/runs/${encodeURIComponent(runId)}`),
    getRunReview: (runId: string) =>
      request<ReviewPackage>(`/runs/${encodeURIComponent(runId)}/review`),
    approveRun: (
      runId: string,
      payload: {
        base: string;
        tree: string;
        plan_hash: string;
        report_hash: string;
        request_id: string;
      }
    ) =>
      request<RunSummary>(`/runs/${encodeURIComponent(runId)}/approve`, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    requestChanges: (runId: string, payload: { feedback: string; request_id: string }) =>
      request<RunSummary>(`/runs/${encodeURIComponent(runId)}/request-changes`, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    rejectRun: (runId: string, payload: { reason?: string; request_id: string }) =>
      request<RunSummary>(`/runs/${encodeURIComponent(runId)}/reject`, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    eventsUrl: (runId: string) => `${baseUrl}/runs/${encodeURIComponent(runId)}/events`,
  };
}

export const apiClient = createApiClient();
