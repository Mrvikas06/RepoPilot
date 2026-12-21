export interface UserProfile {
  id: number;
  github_id: number;
  username: string;
  avatar_url: string;
}

export interface RepositoryItem {
  id: number;
  full_name: string;
  default_branch: string;
  installation_id: number;
}

export interface FindingItem {
  id: string;
  kind: "bug" | "security" | "performance" | "cleanup" | "docs";
  path: string;
  evidence: string;
  confirmed: boolean;
}

export interface RunSummary {
  id: string;
  repository_id: number;
  status: string;
  base_commit: string;
  branch_name: string;
  pr_number: number | null;
  pr_url: string;
  error_message: string;
  created_at: string;
  updated_at: string;
  idempotent_replay?: boolean;
}

export interface RunDetail extends RunSummary {
  findings: FindingItem[];
}

export interface CommitGroup {
  message: string;
  files: string[];
}

export interface CheckResultItem {
  name: string;
  status: "passed" | "failed" | "inconclusive" | "timed_out";
  exit_code?: number | null;
  stdout?: string;
  stderr?: string;
  timed_out?: boolean;
  duration_seconds?: number;
}

export interface ReviewIssueItem {
  severity: "low" | "medium" | "high" | "critical";
  path: string;
  problem: string;
  fix: string;
}

export interface ReviewVerdict {
  verdict: "APPROVED" | "APPROVED_WITH_WARNINGS" | "REJECTED" | "NEEDS_HUMAN_REVIEW";
  issues: ReviewIssueItem[];
}

export interface ReviewPackage {
  run_id: string;
  repo: string;
  base: string;
  tree: string;
  commits: CommitGroup[];
  plan_hash: string;
  report: {
    baseline?: Record<string, CheckResultItem>;
    results?: Record<string, CheckResultItem>;
    review?: ReviewVerdict;
  };
  report_hash: string;
  expires: number;
  diff: string;
}

export interface RunEventItem {
  id?: number;
  event_type: string;
  tree_hash?: string;
  detail?: string;
  created_at?: string;
  status?: string;
}
