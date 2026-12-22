"use client";

import type { ReactNode } from "react";
import { ScrollProgressBar } from "@/components/MotionPrimitives";
import { InitialSplash } from "@/components/InitialSplash";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="relative min-h-screen flex flex-col">
      <InitialSplash />
      <ScrollProgressBar />
      <Navbar />
      <main className="relative z-10 mx-auto w-full max-w-[1480px] flex-1 px-6 lg:px-10 py-8">
        {children}
      </main>
      <Footer />
    </div>
  );
}
