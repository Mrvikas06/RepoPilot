export function statusBadgeClasses(status: string): string {
  switch (status.toUpperCase()) {
    case "COMPLETED":
    case "APPROVED":
    case "PASSED":
      return "bg-emerald-500/15 text-emerald-900 border-emerald-700/30";
    case "FAILED":
    case "REJECTED":
      return "bg-red-500/15 text-red-900 border-red-700/30";
    case "AWAITING_APPROVAL":
    case "REPAIR":
    case "APPROVED_WITH_WARNINGS":
    case "TIMED_OUT":
      return "bg-amber-500/20 text-amber-950 border-amber-700/35";
    default:
      return "bg-sky-500/15 text-sky-900 border-sky-700/30";
  }
}
