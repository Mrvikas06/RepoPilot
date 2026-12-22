interface ErrorBannerProps {
  message: string;
  onRetry?: () => void;
  onDismiss?: () => void;
}

export function ErrorBanner({
  message,
  onRetry,
  onDismiss,
}: ErrorBannerProps) {
  return (
    <div
      role="alert"
      className="flex flex-wrap items-center justify-between gap-3 rounded-[13px] border border-[#A8441C]/40 bg-[#A8441C]/10 px-4 py-3 text-xs font-medium text-[#242320]"
    >
      <span>{message}</span>
      {(onRetry || onDismiss) && (
        <div className="flex items-center gap-2">
          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="rounded-md border border-[#A8441C]/50 bg-[#FDF9EE] px-2.5 py-1 text-[11px] font-semibold text-[#A8441C] hover:bg-[#EFE7D6]"
            >
              Retry
            </button>
          )}
          {onDismiss && (
            <button
              type="button"
              onClick={onDismiss}
              className="rounded px-2 py-1 text-[11px] text-[#4B463F] hover:text-[#242320]"
            >
              Dismiss
            </button>
          )}
        </div>
      )}
    </div>
  );
}
