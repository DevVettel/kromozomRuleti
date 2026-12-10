import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "./client";
import { checkServer } from "./serverStatus";
import type { HealthResponse } from "./types";

const healthy: HealthResponse = {
  status: "ok",
  version: "test",
  environment: "test",
  database: "not_configured",
};

function delayedHealth(ms: number, fail = false) {
  return {
    health: () =>
      new Promise<HealthResponse>((resolve, reject) =>
        setTimeout(() => (fail ? reject(new ApiError(0, "network_error", "x")) : resolve(healthy)), ms),
      ),
  };
}

describe("checkServer", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("hızlı yanıtta uyanma göstergesini hiç tetiklemez", async () => {
    const onWaking = vi.fn();
    const result = checkServer(delayedHealth(200), onWaking, 1500);
    await vi.advanceTimersByTimeAsync(5000);
    await expect(result).resolves.toBe("ok");
    expect(onWaking).not.toHaveBeenCalled();
  });

  it("yavaş yanıtta (Render uyanırken) göstergeyi bir kez tetikler", async () => {
    const onWaking = vi.fn();
    const result = checkServer(delayedHealth(40_000), onWaking, 1500);
    await vi.advanceTimersByTimeAsync(2000);
    expect(onWaking).toHaveBeenCalledTimes(1);
    await vi.advanceTimersByTimeAsync(40_000);
    await expect(result).resolves.toBe("ok");
    expect(onWaking).toHaveBeenCalledTimes(1);
  });

  it("sunucuya ulaşılamazsa unreachable döner", async () => {
    const result = checkServer(delayedHealth(100, true), vi.fn(), 1500);
    await vi.advanceTimersByTimeAsync(200);
    await expect(result).resolves.toBe("unreachable");
  });
});
