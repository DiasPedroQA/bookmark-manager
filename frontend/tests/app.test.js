import { describe, it, expect } from "vitest";

describe("app", () => {

  it("application name exists", () => {

    const appName = "Bookmark Manager";

    expect(appName).toContain("Bookmark");

  });

});
