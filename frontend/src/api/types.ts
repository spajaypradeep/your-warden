export type Role = "viewer" | "reviewer";
export type Status = "PASS" | "FAIL" | "WARNING" | "UNVERIFIED" | "ERROR" | "ALLOW" | "DENY" | "REQUIRE_APPROVAL" | string;
export type Json = string | number | boolean | null | Json[] | { [key: string]: Json };

export interface ApiErrorBody { error: string; message: string; request_id: string }
export interface Page<T> { items: T[]; limit: number; offset: number; total: number }
export interface SessionStatus { authenticated: boolean; identity_id?: string; role?: Role; expires_at?: string }
export interface AuthStatus { configured: boolean; active_credentials: number; credential_count: number; demo_mode: boolean }
export interface Health { status: string; bind_recommendation: string; api_version: string }
export interface Version { product: string; version: string; api_version: string }
export interface Overview { verification_runs: number; reports: number; approvals: Record<string, number>; audit: Record<string, Json>; limitations: string[] }
export interface VerificationSummary { id: string; timestamp: string; profile: { name?: string; version?: string } | string; metrics: Metrics; result_count: number }
export interface Metrics { total?: number; coverage?: number; pass_rate?: number; by_result?: Record<string, number>; [key: string]: Json | undefined }
export interface VerificationResult { check_id: string; result: Status; severity?: string; category?: string; expected?: string; observed?: string; remediation?: string; evidence?: Record<string, Json>; known_limitations?: string[]; verification_method?: string }
export interface VerificationRun { timestamp: string; profile?: { name?: string; version?: string } | string; results: VerificationResult[]; metrics?: Metrics }
export interface Profile { id: string; version: string; description: string; requirements?: Requirement[] }
export interface Requirement { id?: string; name?: string; description?: string; severity?: string; category?: string; expected?: string; [key: string]: Json | undefined }
export interface Policy { id: string; version: string; rule_ids?: string[]; rules?: PolicyRule[] }
export interface PolicyRule { id: string; effect: string; explanation: string }
export interface Approval { approval_id: string; requester_identity_id: string; tool_name: string; policy_version: string; status: string; created_at: string; expires_at: string; reviewer_identity_id?: string; reason?: string; [key: string]: Json | undefined }
export interface ApprovalDetail { approval: Approval; events: Record<string, Json>[] }
export interface AuditEvent { event_id: string; timestamp: string; correlation_id?: string; trusted_identity_id?: string; tool_name?: string; decision: string; rule_id?: string; approval_id?: string; execution_status?: string; event_hash?: string; [key: string]: Json | undefined }
export interface Integration { provider: string; [key: string]: string }
export interface Assessment { id: string; timestamp: string; provider: string; scope: string; runtime_guarantees: string; inventory: Record<string, Json> }
export interface Report { id: string; name: string; format: string; size_bytes: number; created_at: string }
export interface IsolationStatus { process_isolation: string; current_api_runtime_resource_service: string; os_identity_isolation: string; docker_runtime_isolation: string; scope: string }
export interface Diagnostics { python: string; platform: string; database: Record<string, Json>; network: string; telemetry: string; localhost_only_recommendation: boolean }
export interface SystemStatus { mode: string; windows_path_fallback: boolean; audit_chain_valid: boolean; approval_audit_pending: number; resource_service: string; production_ready: boolean }
