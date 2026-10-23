import type { ReactNode } from "react";

export type BadgeVariant =
  | "default"
  | "role"
  | "action"
  | "object"
  | "condition"
  | "entity"
  | "ok"
  | "bad"
  | "outline"
  | "comp-1"
  | "comp-2"
  | "comp-3"
  | "comp-4"
  | "success"
  | "warning"
  | "blue"
  | "purple";

export interface BadgeProps {
  variant?: BadgeVariant;
  dotColor?: string;
  pill?: boolean;
  children: ReactNode;
  className?: string;
  title?: string;
}

const variantStyles: Record<BadgeVariant, string> = {
  default: "bg-[var(--bg)] text-[var(--ink)] border border-[var(--line)]",
  outline: "bg-transparent text-[var(--muted)] border border-[var(--line)]",
  ok: "bg-[var(--ok)]/10 text-[var(--ok)] border border-[var(--ok)]/30",
  success: "bg-[var(--ok)]/10 text-[var(--ok)] border border-[var(--ok)]/30",
  bad: "bg-[var(--bad)]/10 text-[var(--bad)] border border-[var(--bad)]/30",
  warning: "bg-amber-50 text-amber-700 border border-amber-200 dark:bg-amber-950/40 dark:text-amber-300 dark:border-amber-800",
  blue: "bg-blue-50 text-blue-700 border border-blue-200 dark:bg-blue-950/40 dark:text-blue-300 dark:border-blue-800",
  purple: "bg-purple-50 text-purple-700 border border-purple-200 dark:bg-purple-950/40 dark:text-purple-300 dark:border-purple-800",
  // Structural tokens
  role: "bg-purple-50 text-purple-700 border border-purple-200 dark:bg-purple-950/40 dark:text-purple-300 dark:border-purple-800",
  action: "bg-blue-50 text-blue-700 border border-blue-200 dark:bg-blue-950/40 dark:text-blue-300 dark:border-blue-800",
  object: "bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-800",
  condition: "bg-amber-50 text-amber-700 border border-amber-200 dark:bg-amber-950/40 dark:text-amber-300 dark:border-amber-800",
  entity: "bg-indigo-50 text-indigo-700 border border-indigo-200 dark:bg-indigo-950/40 dark:text-indigo-300 dark:border-indigo-800",
  // Component color categories
  "comp-1": "bg-emerald-50 text-emerald-800 border border-emerald-300 dark:bg-emerald-950/50 dark:text-emerald-300 dark:border-emerald-800",
  "comp-2": "bg-cyan-50 text-cyan-800 border border-cyan-300 dark:bg-cyan-950/50 dark:text-cyan-300 dark:border-cyan-800",
  "comp-3": "bg-purple-50 text-purple-800 border border-purple-300 dark:bg-purple-950/50 dark:text-purple-300 dark:border-purple-800",
  "comp-4": "bg-amber-50 text-amber-800 border border-amber-300 dark:bg-amber-950/50 dark:text-amber-300 dark:border-amber-800",
};

export function Badge({
  variant = "default",
  dotColor,
  pill = false,
  children,
  className = "",
  title,
}: BadgeProps) {
  return (
    <span
      title={title}
      className={`inline-flex items-center gap-1.5 px-2 py-0.5 ${
        pill ? "rounded-full" : "rounded-[4px]"
      } text-[11px] font-medium leading-none select-none ${variantStyles[variant]} ${className}`}
    >
      {dotColor && (
        <span
          className="w-1.5 h-1.5 rounded-full shrink-0"
          style={{ backgroundColor: dotColor }}
        />
      )}
      {children}
    </span>
  );
}
