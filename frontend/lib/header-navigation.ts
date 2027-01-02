export type HeaderAuthStatus = "checking" | "guest" | "authenticated" | "unavailable";

export interface HeaderLink {
  label: string;
  href: string;
  className?: string;
}

export function getHeaderLinks(authStatus: HeaderAuthStatus, role?: string): HeaderLink[] {
  const links: HeaderLink[] = [
    { label: "Features", href: "/features" },
    { label: "Progress", href: "/progress" },
    { label: "Resources", href: "/resources" },
  ];

  if (authStatus === "authenticated") {
    const dashboardHref = role === "admin"
      ? "/admin"
      : role === "teacher"
        ? "/teacher"
        : "/dashboard";
    links.push({ label: "Dashboard", href: dashboardHref });
  } else if (authStatus === "guest" || authStatus === "unavailable" || authStatus === "checking") {
    links.push(
      { label: "Sign in", href: "/login", className: "btn-nav" },
    );
  }

  return links;
}
