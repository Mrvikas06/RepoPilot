import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { RunList } from "../components/RunList";
import { NewRunForm } from "../components/NewRunForm";
import { FindingsReport } from "../components/FindingsReport";
import { ChangedFileTree } from "../components/ChangedFileTree";
import { SplitDiffView } from "../components/SplitDiffView";
import { GateResultsPanel } from "../components/GateResultsPanel";
import { ReviewerPanel } from "../components/ReviewerPanel";
import { CommitPlanPreview } from "../components/CommitPlanPreview";
import { ApprovalActions } from "../components/ApprovalActions";
import { PullRequestBanner } from "../components/PullRequestBanner";
import { parseUnifiedDiff } from "../lib/diff";
import { apiClient } from "../lib/api";
import type { ReviewPackage, RunDetail } from "../lib/types";

const pushMock = vi.fn();
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock }),
}));

const SAMPLE_DIFF = `diff --git a/app/calc.py b/app/calc.py
index 1111111..2222222 100644
--- a/app/calc.py
+++ b/app/calc.py
@@ -1,2 +1,2 @@
 def add(a, b):
-    return a - b
+    return a + b
`;

const SAMPLE_RUN: RunDetail = {
  id: "run-e2e-001",
  repository_id: 7,
  status: "awaiting_approval",
  base_commit: "a".repeat(40),
  branch_name: "repopilot/fix-calc",
  pr_number: null,
  pr_url: "",
  error_message: "",
  created_at: "2026-12-22T10:00:00Z",
  updated_at: "2026-12-22T10:05:00Z",
  findings: [
    {
      id: "f-1",
      kind: "bug",
      path: "app/calc.py",
      evidence: "return a - b",
      confirmed: true,
    },
  ],
};

const SAMPLE_REVIEW: ReviewPackage = {
  run_id: "run-e2e-001",
  repo: "Mrvikas06/RepoPilot",
  base: "a".repeat(40),
  tree: "b".repeat(40),
  commits: [{ message: "Fix add sign bug", files: ["app/calc.py"] }],
  plan_hash: "c".repeat(64),
  report: {
    baseline: { tests: { name: "tests", status: "failed" } },
    results: {
      tests: { name: "tests", status: "passed", duration_seconds: 1.2 },
      secret_scan: { name: "secret_scan", status: "passed", duration_seconds: 0.1 },
    },
    review: { verdict: "APPROVED", issues: [] },
  },
  report_hash: "d".repeat(64),
  expires: 9999999999,
  diff: SAMPLE_DIFF,
};

describe("End-to-end browser workflow", () => {
  it("submits a new run form and navigates to the run page", async () => {
    const spy = vi
      .spyOn(apiClient, "createRun")
      .mockResolvedValue({ ...SAMPLE_RUN, status: "queued" });

    render(
      <NewRunForm
        repository={{
          id: 7,
          full_name: "Mrvikas06/RepoPilot",
          default_branch: "main",
          installation_id: 1,
        }}
      />,
    );

    fireEvent.click(
      screen.getByRole("button", { name: "Start Analysis & Repair" }),
    );

    await waitFor(() => {
      expect(spy).toHaveBeenCalledTimes(1);
      expect(pushMock).toHaveBeenCalledWith("/runs/run-e2e-001");
    });
    spy.mockRestore();
  });

  it("walks through dashboard, diff inspection, gates, review, and approval to PR", () => {
    const onApprove = vi.fn();
    const files = parseUnifiedDiff(SAMPLE_REVIEW.diff);

    const { rerender } = render(
      <>
        <RunList runs={[SAMPLE_RUN]} />
        <FindingsReport findings={SAMPLE_RUN.findings} />
        <ChangedFileTree
          files={files}
          selectedPath={files[0].path}
          onSelect={vi.fn()}
        />
        <SplitDiffView file={files[0]} />
        <GateResultsPanel
          baseline={SAMPLE_REVIEW.report.baseline}
          results={SAMPLE_REVIEW.report.results}
        />
        <ReviewerPanel review={SAMPLE_REVIEW.report.review} />
        <CommitPlanPreview
          commits={SAMPLE_REVIEW.commits}
          treeHash={SAMPLE_REVIEW.tree}
          planHash={SAMPLE_REVIEW.plan_hash}
        />
        <ApprovalActions
          review={SAMPLE_REVIEW}
          onApprove={onApprove}
          onToggleChanges={vi.fn()}
          onReject={vi.fn()}
        />
      </>,
    );

    expect(screen.getByText("awaiting_approval")).toBeInTheDocument();
    expect(screen.getByText("return a + b")).toBeInTheDocument();
    expect(screen.getByText("APPROVED")).toBeInTheDocument();
    expect(screen.getByText("Fix add sign bug")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Approve & Open PR" }));
    expect(onApprove).toHaveBeenCalledWith(
      expect.objectContaining({
        base: SAMPLE_REVIEW.base,
        tree: SAMPLE_REVIEW.tree,
        plan_hash: SAMPLE_REVIEW.plan_hash,
        report_hash: SAMPLE_REVIEW.report_hash,
      }),
    );

    rerender(
      <PullRequestBanner
        prUrl="https://github.com/Mrvikas06/RepoPilot/pull/99"
        prNumber={99}
        branchName="repopilot/fix-calc"
      />,
    );
    expect(screen.getByRole("link", { name: "View Pull Request" })).toHaveAttribute(
      "href",
      "https://github.com/Mrvikas06/RepoPilot/pull/99",
    );
  });
});
