import { describe, expect, it } from "vitest";
import { getHeaderLinks } from "../lib/header-navigation";

describe("role-based header navigation", () => {
  it.each([
    ["student", "/dashboard"],
    ["teacher", "/teacher"],
    ["admin", "/admin"],
  ])("shows only the %s dashboard after login", (role, dashboardHref) => {
    const links = getHeaderLinks("authenticated", role);

    expect(links).toContainEqual({ label: "Dashboard", href: dashboardHref });
    expect(links.some((link) => link.href === "/teacher/login")).toBe(false);
    expect(links.some((link) => link.href === "/admin/login")).toBe(false);
  });

  it("shows public menu and sign-in button to guests", () => {
    const links = getHeaderLinks("guest");
    const hrefs = links.map((link) => link.href);

    expect(hrefs).toContain("/features");
    expect(hrefs).toContain("/progress");
    expect(hrefs).toContain("/resources");
    expect(hrefs).toContain("/login");
    expect(links).toContainEqual({
      label: "Sign in",
      href: "/login",
      className: "btn-nav",
    });
  });

  it("keeps sign-in visible while auth status is loading or unavailable", () => {
    for (const status of ["checking", "unavailable"] as const) {
      expect(getHeaderLinks(status).some((link) => link.href === "/login")).toBe(true);
    }
  });
});
