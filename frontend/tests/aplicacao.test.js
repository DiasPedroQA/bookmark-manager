import { describe, it, expect } from "vitest";

describe("aplicação", () => {

  it("nome da aplicação existe", () => {

    const appName = "Bookmark Manager";

    expect(appName).toContain("Bookmark");

  });

});
