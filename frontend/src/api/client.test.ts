import { afterEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "./client";

describe("typed local API client", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("uses the cookie-enabled local session status endpoint", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ authenticated: true, role: "viewer" }), { status: 200, headers: { "Content-Type": "application/json" } }));
    vi.stubGlobal("fetch", fetchMock);
    await expect(api.session()).resolves.toEqual({ authenticated: true, role: "viewer" });
    expect(fetchMock).toHaveBeenCalledWith("/api/v1/local-session", expect.objectContaining({ credentials: "include" }));
  });

  it("uses only local auth status, demo, and logout routes with cookies", async () => {
    const fetchMock = vi.fn().mockImplementation(() => Promise.resolve(new Response(JSON.stringify({ configured: true, demo_mode: true }), { status: 200, headers: { "Content-Type": "application/json" } })));
    vi.stubGlobal("fetch", fetchMock);
    await api.authStatus(); await api.demoSession(); await api.logout();
    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual(["/api/v1/auth/status", "/api/v1/demo-session", "/api/v1/local-session/logout"]);
    expect(fetchMock.mock.calls.every(([, init]) => (init as RequestInit).credentials === "include")).toBe(true);
  });

  it("normalises backend errors without echoing request bodies", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ error: "request_rejected", message: "Local viewer authentication is required.", request_id: "api_safe" }), { status: 401, headers: { "Content-Type": "application/json" } })));
    try {
      await api.overview();
      throw new Error("Expected overview to reject.");
    } catch (error) {
      expect(error).toBeInstanceOf(ApiError);
      if (!(error instanceof ApiError)) throw error;
      expect(error.status).toBe(401);
      expect(error.requestId).toBe("api_safe");
    }
  });

  it("turns a fetch cancellation into a readable local timeout", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new DOMException("Aborted", "AbortError")));
    try {
      await api.health();
      throw new Error("Expected health to reject.");
    } catch (error) {
      expect(error).toBeInstanceOf(ApiError);
      if (!(error instanceof ApiError)) throw error;
      expect(error.status).toBe(0);
    }
  });
});
