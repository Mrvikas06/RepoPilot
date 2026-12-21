export function statusBadgeClasses(status: string): string {
  switch (status.toUpperCase()) {
    case "COMPLETED":
    case "APPROVED":
    case "PASSED":
      return "bg-emerald-500/15 text-emerald-300 border-emerald-500/30";
    case "FAILED":
    case "REJECTED":
      return "bg-red-500/15 text-red-300 border-red-500/30";
    case "AWAITING_APPROVAL":
    case "REPAIR":
    case "APPROVED_WITH_WARNINGS":
    case "TIMED_OUT":
      return "bg-amber-500/15 text-amber-300 border-amber-500/30";
    default:
      return "bg-sky-500/15 text-sky-300 border-sky-500/30";
  }
}
