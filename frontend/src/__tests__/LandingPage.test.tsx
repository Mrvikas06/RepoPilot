import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ArchitectureDiagram } from "../components/ArchitectureDiagram";
import { LandingSection } from "../components/LandingSection";
import { LoadingScreen } from "../components/LoadingScreen";

describe("Landing page, diagram, and loading screen", () => {
  it("renders loading screen with pipeline stages", () => {
    render(<LoadingScreen title="Loading workspace" />);
    expect(screen.getByRole("status")).toBeInTheDocument();
    expect(screen.getByText("Loading workspace")).toBeInTheDocument();
    expect(screen.getByText("Analyst")).toBeInTheDocument();
    expect(screen.getByText("Reviewer")).toBeInTheDocument();
  });

  it("switches active stage details in ArchitectureDiagram", () => {
    render(<ArchitectureDiagram />);
    expect(screen.getByText("Stage 01")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Human Approval/i }));
    expect(screen.getByText("Stage 07")).toBeInTheDocument();
    expect(
      screen.getByText("Binds base, tree, plan_hash, and report_hash."),
    ).toBeInTheDocument();
  });

  it("renders hero, illustrations, agents, guarantees, and benchmarks in LandingSection", () => {
    render(<LandingSection />);
    expect(
      screen.getByText("Fix real defects without trusting unreviewed code."),
    ).toBeInTheDocument();
    expect(
      screen.getByAltText(/code inspection workbench/i),
    ).toBeInTheDocument();
    expect(
      screen.getByAltText(/sandbox container and hash lock/i),
    ).toBeInTheDocument();
    expect(screen.getByText("Hash-Bound Approval")).toBeInTheDocument();
    expect(screen.getByText("Log Secret Redaction")).toBeInTheDocument();
    expect(screen.getByText("Pagination Off-By-One")).toBeInTheDocument();
    expect(screen.getByText("Parameterized SQL Query")).toBeInTheDocument();
  });
});
