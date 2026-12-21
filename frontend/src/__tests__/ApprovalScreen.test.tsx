import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ApprovalActions } from "../components/ApprovalActions";
import { ChangeRequestForm } from "../components/ChangeRequestForm";
import { PullRequestBanner } from "../components/PullRequestBanner";
import { EmptyState } from "../components/EmptyState";
import { ErrorBanner } from "../components/ErrorBanner";
import type { ReviewPackage } from "../lib/types";

const SAMPLE_REVIEW: ReviewPackage = {
  run_id: "run-123",
  repo: "Mrvikas06/RepoPilot",
  base: "base-sha-111",
  tree: "tree-sha-222",
  commits: [{ message: "Fix off-by-one bug", files: ["app/calc.py"] }],
  plan_hash: "plan-hash-333",
  report: {},
  report_hash: "report-hash-444",
  expires: 9999999999,
  diff: "",
};

describe("Approval screen components", () => {
  it("sends exact review hashes and request_id on approve", () => {
    const onApprove = vi.fn();
    const onToggleChanges = vi.fn();
    const onReject = vi.fn();

    render(
      <ApprovalActions
        review={SAMPLE_REVIEW}
        onApprove={onApprove}
        onToggleChanges={onToggleChanges}
        onReject={onReject}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Approve & Open PR" }));
    expect(onApprove).toHaveBeenCalledTimes(1);
    const payload = onApprove.mock.calls[0][0];
    expect(payload.base).toBe("base-sha-111");
    expect(payload.tree).toBe("tree-sha-222");
    expect(payload.plan_hash).toBe("plan-hash-333");
    expect(payload.report_hash).toBe("report-hash-444");
    expect(typeof payload.request_id).toBe("string");
    expect(payload.request_id.length).toBeGreaterThan(0);

    fireEvent.click(screen.getByRole("button", { name: "Reject" }));
    expect(onReject).toHaveBeenCalledTimes(1);
    expect(onReject.mock.calls[0][0].request_id).toBeTruthy();
  });

  it("blocks empty change requests and submits trimmed feedback", () => {
    const onSubmit = vi.fn();
    render(<ChangeRequestForm onSubmit={onSubmit} />);

    fireEvent.click(
      screen.getByRole("button", { name: "Submit Change Request" }),
    );
    expect(onSubmit).not.toHaveBeenCalled();
    expect(screen.getByRole("alert")).toHaveTextContent(
      "Please describe the changes you want.",
    );

    fireEvent.change(screen.getByLabelText("Requested Changes"), {
      target: { value: "  Keep helper signature intact  " },
    });
    fireEvent.click(
      screen.getByRole("button", { name: "Submit Change Request" }),
    );
    expect(onSubmit).toHaveBeenCalledTimes(1);
    expect(onSubmit.mock.calls[0][0].feedback).toBe(
      "Keep helper signature intact",
    );
    expect(onSubmit.mock.calls[0][0].request_id).toBeTruthy();
  });

  it("renders Pull Request link when prUrl is present", () => {
    const { container, rerender } = render(
      <PullRequestBanner prUrl="" prNumber={null} branchName="" />,
    );
    expect(container.firstChild).toBeNull();

    rerender(
      <PullRequestBanner
        prUrl="https://github.com/Mrvikas06/RepoPilot/pull/42"
        prNumber={42}
        branchName="repopilot/fix-42"
      />,
    );
    expect(screen.getByText(/Pull Request Opened #42/i)).toBeInTheDocument();
    expect(screen.getByText("repopilot/fix-42")).toBeInTheDocument();
    const link = screen.getByRole("link", { name: "View Pull Request" });
    expect(link).toHaveAttribute(
      "href",
      "https://github.com/Mrvikas06/RepoPilot/pull/42",
    );
  });

  it("renders empty and error states with retry callback", () => {
    const onRetry = vi.fn();
    render(
      <>
        <EmptyState title="Nothing here" description="Try another repo" />
        <ErrorBanner message="Network timeout" onRetry={onRetry} />
      </>,
    );

    expect(screen.getByText("Nothing here")).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent("Network timeout");
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});
