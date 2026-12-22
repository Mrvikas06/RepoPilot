"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import type { ReactNode } from "react";
import { useEffect, useState } from "react";
import { apiClient } from "@/lib/api";
import type { UserProfile } from "@/lib/types";

const NAV_ITEMS = [
  { href: "/", label: "Runs" },
  { href: "/repos", label: "Repositories" },
];

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);

  useEffect(() => {
    let active = true;
    apiClient
      .getMe()
      .then((profile) => {
        if (active) setUser(profile);
      })
      .catch(() => {
        if (active) setUser(null);
      });
    return () => {
      active = false;
    };
  }, [pathname]);

  async function handleLogout() {
    await apiClient.logout().catch(() => undefined);
    setUser(null);
    router.push("/login");
  }

  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-[var(--border-subtle)] bg-[var(--bg-surface)]/90 backdrop-blur-sm">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
          <div className="flex items-center gap-8">
            <Link
              href="/"
              className="font-display text-lg font-medium tracking-tight text-[var(--text-primary)] hover:text-[var(--accent)] transition-colors"
            >
              RepoPilot AI
            </Link>
            <nav aria-label="Primary" className="flex items-center gap-2">
              {NAV_ITEMS.map((item) => {
                const active =
                  item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    className={`rounded-full px-3.5 py-1.5 text-sm font-medium transition ${
                      active
                        ? "bg-[var(--text-primary)] text-white"
                        : "text-[var(--text-secondary)] hover:bg-[var(--bg-elevated)] hover:text-[var(--text-primary)]"
                    }`}
                  >
                    {item.label}
                  </Link>
                );
              })}
            </nav>
          </div>
          <div className="flex items-center gap-3">
            {user ? (
              <>
                <span className="font-mono text-xs uppercase tracking-wider text-[var(--text-secondary)]">
                  {user.username}
                </span>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="btn-secondary px-3 py-1.5 text-xs"
                >
                  Sign out
                </button>
              </>
            ) : (
              <Link
                href="/login"
                className="btn-primary px-4 py-2 text-xs"
              >
                Sign in
              </Link>
            )}
          </div>
        </div>
      </header>
      <main className="mx-auto w-full max-w-6xl flex-1 px-6 py-8">{children}</main>
      <footer className="border-t border-[var(--border-subtle)] bg-[#242320] text-[#F7F1E3]">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-6 text-xs">
          <span className="font-display text-sm text-[#F6EBC8]">RepoPilot AI</span>
          <span className="text-[#C2B8A2]">
            Untrusted repo isolation · Hash-bound human approval
          </span>
        </div>
      </footer>
    </div>
  );
}
