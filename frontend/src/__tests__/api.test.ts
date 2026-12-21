import { describe, expect, it, vi } from "vitest";
import { ApiError, createApiClient } from "@/lib/api";

describe("createApiClient", () => {
  it("sends credentials and parses JSON responses", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify([{ id: "r1", status: "QUEUED" }]), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      })
    );
    const client = createApiClient("http://api.test", fetchMock as unknown as typeof fetch);
    const runs = await client.listRuns();
    expect(runs).toHaveLength(1);
    expect(runs[0].id).toBe("r1");
    expect(fetchMock).toHaveBeenCalledWith(
      "http://api.test/runs",
      expect.objectContaining({ credentials: "include" })
    );
  });

  it("throws ApiError with backend code and detail on error", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ error: "approval_error", detail: "Approval expired" }), {
        status: 409,
      })
    );
    const client = createApiClient("http://api.test", fetchMock as unknown as typeof fetch);
    await expect(client.getRunReview("r1")).rejects.toMatchObject({
      status: 409,
      code: "approval_error",
      message: "Approval expired",
    } satisfies Partial<ApiError>);
  });
});
