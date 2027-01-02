import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import Home from "../app/page";

describe("home page", () => {
  it("renders the assessment entry points", () => {
    const markup = renderToStaticMarkup(<Home />);

    expect(markup).toContain("Start your assessment");
    expect(markup).toContain('href="/register"');
    expect(markup).toContain('href="/login"');
  });
});
