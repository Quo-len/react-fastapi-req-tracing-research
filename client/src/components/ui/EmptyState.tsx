import type { ReactNode } from "react";
import { FolderGit2 } from "lucide-react";

export interface EmptyStateProps {
  icon?: ReactNode;
  title: string;
  description?: string;
  action?: ReactNode;
  className?: string;
}

export function EmptyState({
  icon,
  title,
  description,
  action,
  className = "",
}: EmptyStateProps) {
  return (
    <div
      className={`flex flex-col items-center justify-center p-8 text-center rounded-[10px] border border-dashed border-[var(--line)] bg-[var(--panel)]/50 ${className}`}
    >
      <div className="w-10 h-10 rounded-[8px] bg-[var(--bg)] border border-[var(--line)] flex items-center justify-center text-[var(--muted)] mb-3">
        {icon || <FolderGit2 size={20} />}
      </div>
      <h3 className="text-[15px] font-semibold text-[var(--ink)] mb-1">
        {title}
      </h3>
      {description && (
        <p className="text-[13px] text-[var(--muted)] max-w-sm mb-4 leading-relaxed">
          {description}
        </p>
      )}
      {action && <div>{action}</div>}
    </div>
  );
}
