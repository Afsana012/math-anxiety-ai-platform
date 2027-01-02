"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { apiFetch, clearToken, getToken, type UserOut } from "@/lib/api";
import { getHeaderLinks } from "@/lib/header-navigation";

type AuthStatus = "checking" | "guest" | "authenticated" | "unavailable";

export default function SiteHeader() {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<UserOut | null>(null);
  const [authStatus, setAuthStatus] = useState<AuthStatus>("checking");

  useEffect(() => {
    let active = true;

    async function loadUser() {
      if (!getToken()) {
        if (active) {
          setUser(null);
          setAuthStatus("guest");
        }
        return;
      }

      if (active) setAuthStatus("checking");
      try {
        const response = await apiFetch("/api/v1/users/me");
        if (!response.ok) {
          if (response.status === 401) clearToken();
          if (active) {
            setUser(null);
            setAuthStatus(response.status === 401 ? "guest" : "unavailable");
          }
          return;
        }

        const currentUser: UserOut = await response.json();
        if (active) {
          setUser(currentUser);
          setAuthStatus("authenticated");
        }
      } catch {
        if (active) {
          setUser(null);
          setAuthStatus("unavailable");
        }
      }
    }

    void loadUser();
    window.addEventListener("auth-changed", loadUser);
    return () => {
      active = false;
      window.removeEventListener("auth-changed", loadUser);
    };
  }, [pathname]);

  function logout() {
    clearToken();
    setUser(null);
    setAuthStatus("guest");
    router.push("/");
  }

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <a className="logo" href="/">
          <span className="logo-badge">∑</span>
          <span>
            Math Anxiety Platform
            <small>Diagnose · Learn · Succeed in STEM</small>
          </span>
        </a>
        <nav className="nav-links">
          {getHeaderLinks(authStatus, user?.role).map((link) => (
            <a className={link.className} href={link.href} key={link.href}>
              {link.label}
            </a>
          ))}
          {authStatus === "authenticated" && user ? (
            <details className="profile-menu">
              <summary aria-label={`Account menu for ${user.name}`}>
                <span className="profile-avatar" aria-hidden="true">
                  {user.name.trim().charAt(0).toLocaleUpperCase()}
                </span>
                <span className="profile-menu-name">{user.name}</span>
                <span className="profile-menu-caret" aria-hidden="true">⌄</span>
              </summary>
              <div className="profile-menu-panel">
                <div className="profile-menu-identity">
                  <strong>{user.name}</strong>
                  <span>{user.email}</span>
                  <small>{user.role}</small>
                </div>
                <a href="/profile">Edit profile</a>
                <button type="button" onClick={logout}>Log out</button>
              </div>
            </details>
          ) : authStatus === "guest" ? null : (
            <span className="nav-auth-placeholder" aria-hidden="true" />
          )}
        </nav>
      </div>
    </header>
  );
}
