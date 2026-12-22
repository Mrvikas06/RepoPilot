import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ArchitectureDiagram } from "../components/ArchitectureDiagram";
import { LandingSection } from "../components/LandingSection";
import { LoadingScreen } from "../components/LoadingScreen";
import { InitialSplash } from "../components/InitialSplash";
import { Navbar } from "../components/Navbar";
import { Footer } from "../components/Footer";
import { vi } from "vitest";

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push: vi.fn() }),
}));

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
    expect(
      screen.getByRole("img", { name: /8-stage LangGraph flow diagram/i }),
    ).toBeInTheDocument();
    expect(screen.getByText("Stage 01")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Human Approval/i }));
    expect(screen.getByText("Stage 07")).toBeInTheDocument();
    expect(
      screen.getByText("Binds base, tree, plan_hash, and report_hash."),
    ).toBeInTheDocument();
  });

  it("renders and skips InitialSplash on first visit", () => {
    sessionStorage.clear();
    render(<InitialSplash />);
    expect(
      screen.getByRole("dialog", { name: /RepoPilot AI startup splash/i }),
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Skip Intro" }));
    expect(
      screen.queryByRole("dialog", { name: /RepoPilot AI startup splash/i }),
    ).not.toBeInTheDocument();
  });

  it("renders redesigned Navbar with all tabs and mobile menu toggle", () => {
    render(<Navbar />);
    expect(screen.getByText("Overview")).toBeInTheDocument();
    expect(screen.getByText("Architecture")).toBeInTheDocument();
    expect(screen.getByText("Security")).toBeInTheDocument();
    expect(screen.getByText("Benchmarks")).toBeInTheDocument();
    expect(screen.getByText("Runs")).toBeInTheDocument();
    expect(screen.getByText("Repositories")).toBeInTheDocument();
    expect(screen.getByText("+ New Run")).toBeInTheDocument();

    fireEvent.click(
      screen.getByRole("button", { name: "Toggle navigation menu" }),
    );
    expect(screen.getByRole("navigation", { name: "Mobile" })).toBeInTheDocument();
  });

  it("renders Footer with contact email and support links", () => {
    render(<Footer />);
    expect(screen.getByText("Contact & Support")).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "vikaskrsingh2106@gmail.com" }),
    ).toHaveAttribute("href", "mailto:vikaskrsingh2106@gmail.com");
    expect(screen.getByText("Vikas Kumar Singh")).toBeInTheDocument();
  });

  it("renders hero, illustrations, agents, guarantees, and benchmarks in LandingSection", () => {
    render(<LandingSection />);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      /Every bug fixed\. Every diff verified before commit\./i,
    );
    expect(
      screen.queryByText(/HUMAN-APPROVED AUTONOMOUS REPAIR/i),
    ).not.toBeInTheDocument();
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
