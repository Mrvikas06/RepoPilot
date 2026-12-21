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
      className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs text-rose-200"
    >
      <span>{message}</span>
      {(onRetry || onDismiss) && (
        <div className="flex items-center gap-2">
          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="rounded border border-rose-400/40 px-2.5 py-1 text-[11px] font-medium text-rose-100 hover:bg-rose-500/20"
            >
              Retry
            </button>
          )}
          {onDismiss && (
            <button
              type="button"
              onClick={onDismiss}
              className="rounded px-2 py-1 text-[11px] text-rose-300 hover:text-rose-100"
            >
              Dismiss
            </button>
          )}
        </div>
      )}
    </div>
  );
}
