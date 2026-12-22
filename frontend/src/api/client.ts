import type { ApiErrorBody, Approval, ApprovalDetail, Assessment, AuthStatus, Diagnostics, Health, Integration, IsolationStatus, Overview, Page, Policy, Profile, Report, Role, SessionStatus, SystemStatus, VerificationResult, VerificationRun, VerificationSummary, Version } from "./types";

export class ApiError extends Error {
  readonly status: number;
  readonly requestId?: string;
  constructor(status: number, message: string, requestId?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.requestId = requestId;
  }
}

const baseUrl = import.meta.env.VITE_WARDEN_API_BASE_URL ?? "/api/v1";

async function request<T>(path: string, init: RequestInit = {}, signal?: AbortSignal): Promise<T> {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), 12_000);
  const relayAbort = () => controller.abort();
  signal?.addEventListener("abort", relayAbort, { once: true });
  try {
    const response = await fetch(`${baseUrl}${path}`, {
      ...init,
      credentials: "include",
      headers: { Accept: "application/json", ...(init.body ? { "Content-Type": "application/json" } : {}), ...init.headers },
      signal: controller.signal,
    });
    if (!response.ok) {
      const body = await response.json().catch(() => null) as ApiErrorBody | null;
      throw new ApiError(response.status, body?.message ?? "The local API rejected this request.", body?.request_id);
    }
    return response.json() as Promise<T>;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error instanceof DOMException && error.name === "AbortError") throw new ApiError(0, "The local API did not respond before the request timed out.");
    throw new ApiError(0, "The local API is unavailable. Confirm it is running on 127.0.0.1:8001.");
  } finally {
    window.clearTimeout(timeout);
    signal?.removeEventListener("abort", relayAbort);
  }
}

function query(values: Record<string, string | number | undefined>): string {
  const params = new URLSearchParams();
  Object.entries(values).forEach(([key, value]) => { if (value !== undefined && value !== "") params.set(key, String(value)); });
  const encoded = params.toString();
  return encoded ? `?${encoded}` : "";
}

export const api = {
  health: () => request<Health>("/health"),
  version: () => request<Version>("/version"),
  session: () => request<SessionStatus>("/local-session"),
  authStatus: () => request<AuthStatus>("/auth/status"),
  createSession: (role: Role, credential: string) => request<{ status: string; role: Role; expires_in_seconds: string }>("/local-session", { method: "POST", headers: role === "reviewer" ? { "X-Warden-Approval-Key": credential } : { "X-Warden-Client-Key": credential }, body: JSON.stringify({ role }) }),
  logout: () => request<{ status: string }>("/local-session/logout", { method: "POST" }),
  demoSession: () => request<{ status: string; role: Role; mode: string }>("/demo-session", { method: "POST" }),
  systemStatus: () => request<SystemStatus>("/system/status"),
  diagnostics: () => request<Diagnostics>("/system/diagnostics"),
  overview: () => request<Overview>("/overview"),
  overviewVerification: () => request<{ latest: VerificationSummary | null; count: number; empty: boolean }>("/overview/verification"),
  overviewActivity: (limit = 12) => request<Page<Record<string, unknown>>>(`/overview/activity${query({ limit })}`),
  verifications: (limit = 25, offset = 0) => request<Page<VerificationSummary>>(`/verifications${query({ limit, offset })}`),
  verification: (id: string) => request<VerificationRun>(`/verifications/${encodeURIComponent(id)}`),
  verificationResults: (id: string) => request<VerificationResult[]>(`/verifications/${encodeURIComponent(id)}/results`),
  verificationEvidence: (id: string) => request<Record<string, unknown>[]>(`/verifications/${encodeURIComponent(id)}/evidence`),
  runVerification: (profile: string, reportFormat: "json" | "markdown" | "html") => request<{ id: string; report_id?: string }>("/verifications", { method: "POST", body: JSON.stringify({ profile, report_format: reportFormat }) }),
  profiles: () => request<Profile[]>("/profiles"),
  profile: (id: string) => request<Profile>(`/profiles/${encodeURIComponent(id)}`),
  policies: () => request<Policy[]>("/policies"),
  policy: (id: string) => request<Policy>(`/policies/${encodeURIComponent(id)}`),
  policyVersions: (id: string) => request<{ version: string; status: string }[]>(`/policies/${encodeURIComponent(id)}/versions`),
  approvals: (limit = 50, offset = 0, status?: string) => request<Page<Approval>>(`/approvals${query({ limit, offset, status })}`),
  approval: (id: string) => request<ApprovalDetail>(`/approvals/${encodeURIComponent(id)}`),
  approvalAction: (id: string, action: "approve" | "reject" | "revoke", reason: string) => request<{ changed: boolean; request_id: string }>(`/approvals/${encodeURIComponent(id)}/${action}`, { method: "POST", body: JSON.stringify({ reason }) }),
  audit: (limit = 50, offset = 0, filters: Record<string, string> = {}) => request<Page<Record<string, unknown>>>(`/audit${query({ limit, offset, ...filters })}`),
  auditSummary: () => request<Record<string, unknown>>("/audit/summary"),
  auditIntegrity: () => request<{ chain_valid: boolean; outbox_pending: number; limitation: string }>("/audit/integrity"),
  integrations: () => request<Integration[]>("/integrations"),
  assessments: () => request<Page<Assessment>>("/assessments"),
  assess: (provider: "claude-code" | "codex" | "gemini-cli" | "generic", configurationContent: string) => request<Assessment>("/assessments", { method: "POST", body: JSON.stringify({ provider, configuration_content: configurationContent }) }),
  isolationStatus: () => request<IsolationStatus>("/isolation/status"),
  isolationEvidence: () => request<Record<string, unknown>>("/isolation/evidence"),
  reports: () => request<Page<Report>>("/reports"),
  report: (id: string) => request<Report>(`/reports/${encodeURIComponent(id)}`),
  history: () => request<Page<VerificationSummary>>("/history"),
  comparisons: () => request<Record<string, unknown>[]>("/comparisons"),
  reportDownloadUrl: (id: string) => `${baseUrl}/reports/${encodeURIComponent(id)}/download`,
};
