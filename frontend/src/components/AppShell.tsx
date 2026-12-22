"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import type { ReactNode } from "react";
import { useEffect, useState } from "react";
import { apiClient } from "@/lib/api";
import { ScrollProgressBar } from "@/components/MotionPrimitives";
import { InitialSplash } from "@/components/InitialSplash";
import { BackgroundDecorations } from "@/components/BackgroundDecorations";
import type { UserProfile } from "@/lib/types";

const NAV_ITEMS = [
  { href: "/", label: "Overview" },
  { href: "/architecture", label: "Architecture" },
  { href: "/security", label: "Security" },
  { href: "/benchmarks", label: "Benchmarks" },
  { href: "/runs", label: "Runs" },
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
    <div className="relative min-h-screen flex flex-col">
      <InitialSplash />
      <ScrollProgressBar />
      <BackgroundDecorations />
      <header className="sticky top-0 z-40 border-b border-[var(--border-subtle)] bg-[var(--bg-surface)]/95 backdrop-blur-md">
        <div className="mx-auto flex min-h-16 max-w-[1480px] flex-wrap items-center justify-between gap-3 px-6 lg:px-10 py-2">
          <div className="flex flex-wrap items-center gap-6">
            <Link
              href="/"
              className="font-display text-lg font-medium tracking-tight text-[var(--text-primary)] hover:text-[var(--accent)] transition-colors"
            >
              RepoPilot AI
            </Link>
            <nav aria-label="Primary" className="flex flex-wrap items-center gap-1.5">
              {NAV_ITEMS.map((item) => {
                const active =
                  item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition-all hover:-translate-y-0.5 ${
                      active
                        ? "bg-[var(--text-primary)] text-white shadow-[2px_2px_0px_0px_#A8441C]"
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
      <main className="relative z-10 mx-auto w-full max-w-[1480px] flex-1 px-6 lg:px-10 py-8">{children}</main>
      <footer className="relative z-10 border-t border-[var(--border-subtle)] bg-[#242320] text-[#F7F1E3]">
        <div className="mx-auto flex max-w-[1480px] flex-wrap items-center justify-between gap-4 px-6 lg:px-10 py-7 text-xs">
          <div className="space-y-1">
            <span className="font-display text-base text-[#F6EBC8]">RepoPilot AI</span>
            <p className="text-[#C2B8A2]">
              Untrusted repo isolation · Hash-bound human approval
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-4 text-[#F6EBC8]">
            <Link href="/architecture" className="hover:text-[#F0A27C] transition-colors">
              Architecture
            </Link>
            <Link href="/security" className="hover:text-[#F0A27C] transition-colors">
              Security
            </Link>
            <Link href="/benchmarks" className="hover:text-[#F0A27C] transition-colors">
              Benchmarks
            </Link>
            <Link href="/runs" className="hover:text-[#F0A27C] transition-colors">
              Runs
            </Link>
            <Link href="/repos" className="hover:text-[#F0A27C] transition-colors">
              Repositories
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
