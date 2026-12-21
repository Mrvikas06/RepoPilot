import Link from "next/link";

interface EmptyStateProps {
  title: string;
  description?: string;
  actionHref?: string;
  actionLabel?: string;
}

export function EmptyState({
  title,
  description,
  actionHref,
  actionLabel,
}: EmptyStateProps) {
  return (
    <div className="panel p-8 text-center space-y-2">
      <p className="text-sm font-medium text-[var(--text-primary)]">{title}</p>
      {description && (
        <p className="text-xs text-[var(--text-muted)]">{description}</p>
      )}
      {actionHref && actionLabel && (
        <div className="pt-2">
          <Link
            href={actionHref}
            className="inline-block rounded-md bg-[var(--accent)] px-3.5 py-1.5 text-xs font-medium text-white hover:opacity-90"
          >
            {actionLabel}
          </Link>
        </div>
      )}
    </div>
  );
}
