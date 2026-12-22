"use client";

import { useState } from "react";

interface StageDetail {
  id: string;
  step: string;
  title: string;
  role: string;
  modulePath: string;
  inputs: string;
  outputs: string;
  summary: string;
  guarantee: string;
}

const STAGES: StageDetail[] = [
  {
    id: "analyst",
    step: "01",
    title: "Analyst",
    role: "Read-Only Agent",
    modulePath: "repopilot/agents/analyst.py",
    inputs: "Tracked UTF-8 files wrapped in <repo> tags (100 KB/file cap, 200K char total)",
    outputs: "AnalystReport (languages, frameworks, entry points, key files)",
    summary:
      "Reads tracked source and config files to map the project layout without trusting README claims. It produces a structured inventory of entry points and dependencies for downstream stages.",
    guarantee: "Zero disk, shell, or Git execution access.",
  },
  {
    id: "auditor",
    step: "02",
    title: "Auditor",
    role: "Evidence Agent",
    modulePath: "repopilot/agents/auditor.py",
    inputs: "AnalystReport + repository file contents",
    outputs: "Deduplicated Finding[] with file paths, snippets, and trigger reasoning",
    summary:
      "Searches for real bugs, security flaws, and dead code. Every finding must cite an exact file path and code snippet; unconfirmed or duplicate findings are filtered out before planning.",
    guarantee: "Drops unconfirmed or duplicate findings.",
  },
  {
    id: "planner",
    step: "03",
    title: "Planner",
    role: "Task Planner",
    modulePath: "repopilot/agents/planner.py",
    inputs: "Confirmed Finding[] from Auditor",
    outputs: "Non-overlapping Task[] with 1–4 word commit messages",
    summary:
      "Groups confirmed findings into minimal, independent repair tasks. Validation rejects any plan where two tasks touch the same file or exceed the commit message length limit.",
    guarantee: "Rejects overlapping task files.",
  },
  {
    id: "engineer",
    step: "04",
    title: "Engineer",
    role: "Patch Author",
    modulePath: "repopilot/agents/engineer.py",
    inputs: "Task[] + full contents of target files",
    outputs: "File Edit[] + regression test files + unified diff",
    summary:
      "Generates complete updated file contents and regression tests strictly for files assigned in the plan. Edits are applied through safety checks that block unseen files, .git/, and secret paths.",
    guarantee: "Blocks unseen files, .git/, and secret paths.",
  },
  {
    id: "sandbox",
    step: "05",
    title: "Sandbox Gates",
    role: "Docker Runner",
    modulePath: "repopilot/verify/runner.py",
    inputs: "Workspace copy (excluding .git and .env*) + check commands",
    outputs: "Baseline & post-edit CheckResult (tests, lint, types, secret scan)",
    summary:
      "Copies the modified workspace into a temporary directory and runs tests, Ruff, mypy, and secret scans inside a locked-down container. Timed-out containers are killed with docker rm -f.",
    guarantee: "--network=none, --cap-drop=ALL, optional gVisor.",
  },
  {
    id: "reviewer",
    step: "06",
    title: "Reviewer",
    role: "Diff Reviewer",
    modulePath: "repopilot/agents/reviewer.py",
    inputs: "Unified diff + planned tasks + sandbox CheckResult logs",
    outputs: "ReviewVerdict (APPROVED, APPROVED_WITH_WARNINGS, REJECTED)",
    summary:
      "Compares the unified diff and verification logs against the original tasks to catch regressions, weakened assertions, or unsafe deletions. Critical findings block approval and trigger a bounded repair attempt.",
    guarantee: "Critical issues block approval and trigger repair.",
  },
  {
    id: "approval",
    step: "07",
    title: "Human Approval",
    role: "Hash Gate",
    modulePath: "repopilot/approval/gate.py",
    inputs: "ReviewPackage (base, tree, plan_hash, report_hash, diff)",
    outputs: "Signed ApprovalRecord or change-request feedback",
    summary:
      "Pauses execution until a human inspects the split diff, gate logs, and commit plan. Approval succeeds only when the submitted base, tree, plan_hash, and report_hash match the reviewed package.",
    guarantee: "Binds base, tree, plan_hash, and report_hash.",
  },
  {
    id: "pr",
    step: "08",
    title: "Pull Request",
    role: "GitHub App",
    modulePath: "repopilot/github/pr.py",
    inputs: "Approved branch + commit groups + GitHub installation token",
    outputs: "Feature branch commits + GitHub Pull Request URL",
    summary:
      "Rechecks the base commit, creates an isolated feature branch, commits the approved file groups, verifies the final Git tree hash, pushes without force, and opens the Pull Request.",
    guarantee: "Refuses default branch pushes.",
  },
];

export function ArchitectureDiagram() {
  const [activeId, setActiveId] = useState<string>(STAGES[0].id);
  const active = STAGES.find((s) => s.id === activeId) ?? STAGES[0];

  return (
    <section className="panel p-6 md:p-8 space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h2 className="text-2xl md:text-3xl font-normal text-[var(--text-primary)]">
          How a run works
        </h2>
        <span className="font-mono text-xs text-[var(--text-muted)]">
          Select any stage to inspect inputs, outputs, and source module
        </span>
      </div>

      <div className="overflow-x-auto rounded-[16px] border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-4">
        <svg
          viewBox="0 0 1120 190"
          className="min-w-[820px] w-full h-auto"
          role="img"
          aria-label="RepoPilot AI 8-stage LangGraph flow diagram with bounded repair loop"
        >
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
            REPAIR LOOP (MAX ATTEMPTS)
          </text>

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

      <div className="grid gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
        {STAGES.map((stage) => {
          const selected = stage.id === activeId;
          return (
            <button
              key={stage.id}
              type="button"
              onClick={() => setActiveId(stage.id)}
              className={`rounded-[18px] border p-5 text-left transition-all ${
                selected
                  ? "border-2 border-[var(--text-primary)] bg-[var(--bg-elevated)] shadow-[5px_5px_0px_0px_#A8441C] -translate-y-0.5"
                  : "border-[var(--border-subtle)] bg-[var(--bg-surface)] hover:-translate-y-0.5 hover:border-[var(--text-primary)]"
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs font-semibold text-[var(--accent)]">
                  {stage.step}
                </span>
                <span className="rounded-full border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-2.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
                  {stage.role}
                </span>
              </div>
              <div className="mt-3 font-display text-xl font-normal text-[var(--text-primary)]">
                {stage.title}
              </div>
            </button>
          );
        })}
      </div>

      <div className="panel-elevated p-6 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border-subtle)] pb-4">
          <div className="flex items-center gap-3">
            <span className="rounded-full bg-[var(--text-primary)] px-3 py-1 font-mono text-xs text-[#F6EBC8]">
              Stage {active.step}
            </span>
            <h3 className="font-display text-2xl text-[var(--text-primary)]">
              {active.title}
            </h3>
            <span className="font-mono text-xs text-[var(--accent)]">
              {active.role}
            </span>
          </div>
          <code className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-surface)] px-2.5 py-1 text-xs text-[var(--text-primary)]">
            {active.modulePath}
          </code>
        </div>

        <p className="text-sm leading-relaxed text-[var(--text-secondary)]">
          {active.summary}
        </p>

        <div className="grid gap-3 sm:grid-cols-3">
          <div className="rounded-[12px] border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4">
            <p className="font-mono text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
              Input
            </p>
            <p className="mt-1 text-xs leading-relaxed text-[var(--text-primary)]">
              {active.inputs}
            </p>
          </div>
          <div className="rounded-[12px] border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4">
            <p className="font-mono text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
              Output
            </p>
            <p className="mt-1 text-xs leading-relaxed text-[var(--text-primary)]">
              {active.outputs}
            </p>
          </div>
          <div className="rounded-[12px] border border-[#A8441C]/35 bg-[var(--bg-surface)] p-4">
            <p className="font-mono text-[10px] uppercase tracking-wider text-[var(--accent)]">
              Boundary
            </p>
            <p className="mt-1 font-mono text-xs leading-relaxed text-[var(--text-primary)]">
              {active.guarantee}
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
