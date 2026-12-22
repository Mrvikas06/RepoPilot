"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { apiClient, ApiError } from "@/lib/api";
import type { UserProfile } from "@/lib/types";

const NAV_ITEMS = [
  { href: "/", label: "Overview" },
  { href: "/architecture", label: "Architecture" },
  { href: "/security", label: "Security" },
  { href: "/benchmarks", label: "Benchmarks" },
  { href: "/runs", label: "Runs" },
  { href: "/repos", label: "Repositories" },
];

export function Navbar() {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    let active = true;
    apiClient
      .getMe()
      .then((profile) => {
        if (active) {
          setUser(profile);
          setApiOnline(true);
        }
      })
      .catch((err) => {
        if (!active) return;
        setUser(null);
        setApiOnline(err instanceof ApiError);
      });
    return () => {
      active = false;
    };
  }, [pathname]);

  useEffect(() => {
    setMenuOpen(false);
  }, [pathname]);

  async function handleLogout() {
    await apiClient.logout().catch(() => undefined);
    setUser(null);
    router.push("/login");
  }

  return (
    <header className="sticky top-0 z-40 border-b-2 border-[#242320]/15 bg-[var(--bg-surface)]/95 backdrop-blur-md">
      <div className="mx-auto flex min-h-[78px] max-w-[1480px] items-center justify-between gap-4 px-6 lg:px-10 py-3">
        {/* Brand Lockup */}
        <Link
          href="/"
          className="group flex items-center gap-3 shrink-0"
        >
          <span className="flex h-10 w-10 items-center justify-center rounded-[12px] border-2 border-[#242320] bg-[#242320] font-display text-base font-medium text-[#F6EBC8] shadow-[3px_3px_0px_0px_#A8441C] transition-transform group-hover:-rotate-3">
            RP
          </span>
          <div className="leading-tight">
            <span className="block font-display text-xl font-medium tracking-tight text-[var(--text-primary)] group-hover:text-[var(--accent)] transition-colors">
              RepoPilot AI
            </span>
            <span className="block font-mono text-[10px] uppercase tracking-[0.16em] text-[var(--text-muted)]">
              v0.1 · Isolated PR Engine
            </span>
          </div>
        </Link>

        {/* Desktop Pill Tab Track */}
        <nav
          aria-label="Primary"
          className="hidden lg:flex items-center gap-1 rounded-full border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-1.5"
        >
          {NAV_ITEMS.map((item) => {
            const active =
              item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`rounded-full px-4 py-2 text-sm font-medium transition-all ${
                  active
                    ? "bg-[#242320] text-[#F6EBC8] shadow-[2px_2px_0px_0px_#A8441C]"
                    : "text-[var(--text-secondary)] hover:bg-[var(--bg-surface)] hover:text-[var(--text-primary)]"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        {/* Right Functional Actions */}
        <div className="flex items-center gap-3 shrink-0">
          {apiOnline !== null && (
            <span
              title={apiOnline ? "Backend API reachable" : "Backend API offline"}
              className="hidden xl:inline-flex items-center gap-2 rounded-full border border-[var(--border-subtle)] bg-[var(--bg-surface)] px-3 py-1.5 font-mono text-[11px] text-[var(--text-secondary)]"
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  apiOnline ? "bg-emerald-600 animate-pulse" : "bg-[#A8441C]"
                }`}
              />
              {apiOnline ? "API Ready" : "API Offline"}
            </span>
          )}

          <Link
            href="/repos"
            className="btn-accent hidden sm:inline-flex items-center px-4 py-2.5 text-xs"
          >
            + New Run
          </Link>

          {user ? (
            <div className="hidden sm:flex items-center gap-2.5">
              <span className="rounded-full border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3 py-1.5 font-mono text-xs text-[var(--text-primary)]">
                @{user.username}
              </span>
              <button
                type="button"
                onClick={handleLogout}
                className="btn-secondary px-3.5 py-2 text-xs"
              >
                Sign out
              </button>
            </div>
          ) : (
            <Link
              href="/login"
              className="btn-primary hidden sm:inline-flex items-center px-4 py-2.5 text-xs"
            >
              Sign in
            </Link>
          )}

          {/* Mobile Menu Toggle */}
          <button
            type="button"
            aria-label="Toggle navigation menu"
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((prev) => !prev)}
            className="btn-secondary inline-flex lg:hidden items-center justify-center px-3 py-2 text-xs"
          >
            {menuOpen ? "Close" : "Menu"}
          </button>
        </div>
      </div>

      {/* Responsive Mobile/Tablet Drawer */}
      {menuOpen && (
        <div className="border-t border-[var(--border-subtle)] bg-[var(--bg-surface)] px-6 py-4 lg:hidden space-y-3">
          <nav aria-label="Mobile" className="grid gap-1.5 sm:grid-cols-2">
            {NAV_ITEMS.map((item) => {
              const active =
                item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`rounded-[12px] px-3.5 py-2.5 text-sm font-medium ${
                    active
                      ? "bg-[#242320] text-[#F6EBC8]"
                      : "bg-[var(--bg-elevated)] text-[var(--text-primary)]"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
          <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-[var(--border-subtle)]">
            <Link href="/repos" className="btn-accent px-4 py-2 text-xs">
              + New Run
            </Link>
            {user ? (
              <button
                type="button"
                onClick={handleLogout}
                className="btn-secondary px-4 py-2 text-xs"
              >
                Sign out (@{user.username})
              </button>
            ) : (
              <Link href="/login" className="btn-primary px-4 py-2 text-xs">
                Sign in with GitHub
              </Link>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
