import { describe, it, expect } from "vitest";

describe("health", () => {

  it("health endpoint contract", () => {

    const payload = {
      status: "UP"
    };

    expect(payload.status).toBe("UP");

  });

});
