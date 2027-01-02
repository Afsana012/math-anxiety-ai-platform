import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import RoleChooser from "../components/auth/RoleChooser";

describe("role-based auth entry points", () => {
  it("offers a separate login portal for each account role", () => {
    const markup = renderToStaticMarkup(<RoleChooser mode="login" />);

    expect(markup).toContain('href="/student/login"');
    expect(markup).toContain('href="/teacher/login"');
    expect(markup).toContain('href="/admin/login"');
  });

  it("only offers student and teacher registration", () => {
    const markup = renderToStaticMarkup(<RoleChooser mode="register" />);

    expect(markup).toContain('href="/student/register"');
    expect(markup).toContain('href="/teacher/register"');
    expect(markup).not.toContain('href="/admin/register"');
  });
});
