"use client";

import { useState } from "react";

interface StageDetail {
  id: string;
  step: string;
  title: string;
  role: string;
  summary: string;
  guarantee: string;
}

const STAGES: StageDetail[] = [
  {
    id: "analyst",
    step: "01",
    title: "Analyst",
    role: "LLM · Read-Only",
    summary:
      "Maps languages, entry points, and configuration files from <repo>-wrapped context.",
    guarantee: "Zero disk, shell, or Git execution access.",
  },
  {
    id: "auditor",
    step: "02",
    title: "Auditor",
    role: "LLM · Evidence-Only",
    summary:
      "Identifies real bugs, security flaws, and dead code with exact file paths and snippets.",
    guarantee: "Drops unconfirmed or duplicate findings.",
  },
  {
    id: "planner",
    step: "03",
    title: "Planner",
    role: "LLM · Non-Overlapping",
    summary:
      "Splits confirmed findings into minimal, independent tasks with 3-4 word commit titles.",
    guarantee: "Rejects overlapping task files.",
  },
  {
    id: "engineer",
    step: "04",
    title: "Engineer",
    role: "LLM · Bounded Edits",
    summary:
      "Produces full file updates and regression tests strictly within the planned scope.",
    guarantee: "Blocks unseen files, .git/, and secret paths.",
  },
  {
    id: "sandbox",
    step: "05",
    title: "Sandbox Gates",
    role: "Deterministic · Docker",
    summary:
      "Runs tests, lint, type checks, and secret scans on an isolated copy of the workspace.",
    guarantee: "--network=none, --cap-drop=ALL, optional gVisor.",
  },
  {
    id: "reviewer",
    step: "06",
    title: "Reviewer",
    role: "LLM · Skeptical",
    summary:
      "Audits the unified diff and gate outputs for regressions or weakened test assertions.",
    guarantee: "Critical issues block approval and trigger bounded repair.",
  },
  {
    id: "approval",
    step: "07",
    title: "Human Approval",
    role: "Cryptographic Hash Gate",
    summary:
      "Pauses execution until you inspect the split diff and approve the exact tree and plan.",
    guarantee: "Binds base, tree, plan_hash, and report_hash.",
  },
  {
    id: "pr",
    step: "08",
    title: "Pull Request",
    role: "GitHub App",
    summary:
      "Creates an isolated feature branch, commits approved groups, and opens the PR.",
    guarantee: "Refuses default branch pushes.",
  },
];

export function ArchitectureDiagram() {
  const [activeId, setActiveId] = useState<string>(STAGES[0].id);
  const active = STAGES.find((s) => s.id === activeId) ?? STAGES[0];

  return (
    <section className="panel p-6 md:p-8 space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-[var(--accent)]">
            LangGraph Flow Diagram
          </p>
          <h2 className="mt-1 text-2xl md:text-3xl font-normal text-[var(--text-primary)]">
            Eight deterministic stages from untrusted repo to Pull Request
          </h2>
        </div>
        <span className="font-mono text-[11px] uppercase tracking-wider text-[var(--text-muted)]">
          Click any node or card to inspect
        </span>
      </div>

      <div className="overflow-x-auto rounded-[16px] border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-4">
        <svg
          viewBox="0 0 1120 190"
          className="min-w-[820px] w-full h-auto"
          role="img"
          aria-label="RepoPilot AI 8-stage LangGraph flow diagram with bounded repair loop"
        >
          {/* Main forward flow connectors */}
          {STAGES.slice(0, -1).map((stage, idx) => {
            const x1 = 70 + idx * 138 + 48;
            const x2 = 70 + (idx + 1) * 138 - 48;
            return (
              <line
                key={`edge-${stage.id}`}
                x1={x1}
                y1={72}
                x2={x2}
                y2={72}
                stroke="#A8441C"
                strokeWidth="2"
                className="animate-dash-flow"
              />
            );
          })}

          {/* Bounded repair loop back-edge from Reviewer (idx 5) to Engineer (idx 3) */}
          <path
            d="M 760 104 C 760 162, 484 162, 484 104"
            fill="none"
            stroke="#242320"
            strokeWidth="1.75"
            className="animate-dash-flow"
          />
          <text
            x="622"
            y="168"
            textAnchor="middle"
            className="fill-[#6F685D] font-mono text-[10px]"
          >
            BOUNDED REPAIR LOOP (MAX ATTEMPTS)
          </text>

          {/* Nodes */}
          {STAGES.map((stage, idx) => {
            const cx = 70 + idx * 138;
            const selected = stage.id === activeId;
            return (
              <g
                key={stage.id}
                onClick={() => setActiveId(stage.id)}
                className="cursor-pointer"
              >
                <rect
                  x={cx - 48}
                  y={40}
                  width={96}
                  height={64}
                  rx={14}
                  fill={selected ? "#242320" : "#FDF9EE"}
                  stroke={selected ? "#A8441C" : "#C2B8A2"}
                  strokeWidth={selected ? 2.5 : 1.5}
                />
                <text
                  x={cx}
                  y={61}
                  textAnchor="middle"
                  className={`font-mono text-[10px] ${
                    selected ? "fill-[#F0A27C]" : "fill-[#A8441C]"
                  }`}
                >
                  {stage.step}
                </text>
                <text
                  x={cx}
                  y={81}
                  textAnchor="middle"
                  className={`text-[11px] font-semibold ${
                    selected ? "fill-[#FDF9EE]" : "fill-[#242320]"
                  }`}
                >
                  {stage.title}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {STAGES.map((stage) => {
          const selected = stage.id === activeId;
          return (
            <button
              key={stage.id}
              type="button"
              onClick={() => setActiveId(stage.id)}
              className={`rounded-[16px] border p-4 text-left transition ${
                selected
                  ? "border-2 border-[var(--text-primary)] bg-[var(--bg-elevated)] shadow-[4px_4px_0px_0px_#A8441C] -translate-y-0.5"
                  : "border-[var(--border-subtle)] bg-[var(--bg-surface)] hover:-translate-y-0.5 hover:border-[var(--text-primary)]"
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[11px] font-medium text-[var(--accent)]">
                  {stage.step}
                </span>
                <span className="font-mono text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
                  {stage.role.split("·")[0].trim()}
                </span>
              </div>
              <div className="mt-1.5 font-display text-lg font-medium text-[var(--text-primary)]">
                {stage.title}
              </div>
              <p className="mt-1 text-xs text-[var(--text-secondary)] line-clamp-2">
                {stage.summary}
              </p>
            </button>
          );
        })}
      </div>

      <div className="panel-elevated flex flex-col gap-3 p-5 md:flex-row md:items-center md:justify-between">
        <div className="space-y-1">
          <div className="flex items-center gap-2.5">
            <span className="rounded-full bg-[var(--text-primary)] px-2.5 py-0.5 font-mono text-[11px] text-white">
              Stage {active.step}
            </span>
            <span className="font-mono text-xs uppercase tracking-wider text-[var(--accent)]">
              {active.role}
            </span>
          </div>
          <h3 className="font-display text-xl text-[var(--text-primary)]">
            {active.title}
          </h3>
          <p className="text-sm text-[var(--text-secondary)]">{active.summary}</p>
        </div>
        <div className="shrink-0 rounded-[12px] border border-[var(--border-subtle)] bg-[var(--bg-surface)] px-4 py-3">
          <p className="font-mono text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
            Safety Guarantee
          </p>
          <p className="mt-0.5 font-mono text-xs font-medium text-[var(--text-primary)]">
            {active.guarantee}
          </p>
        </div>
      </div>
    </section>
  );
}
