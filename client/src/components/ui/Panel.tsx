import type { ReactNode, HTMLAttributes } from "react";

export interface PanelProps extends Omit<
  HTMLAttributes<HTMLDivElement>,
  "title"
> {
  title?: ReactNode;
  subtitle?: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
  noPadding?: boolean;
}

export function Panel({
  title,
  subtitle,
  actions,
  children,
  className = "",
  noPadding = false,
  ...props
}: PanelProps) {
  const hasHeader = Boolean(title || actions);

  return (
    <section
      className={`rounded-[10px] border border-[var(--line)] bg-[var(--panel)] overflow-hidden transition-colors ${className}`}
      {...props}
    >
      {hasHeader && (
        <header className="flex items-center justify-between border-b border-[var(--line)] px-4 py-3 min-h-[44px]">
          <div>
            {title && (
              <h2 className="text-[15px] font-semibold text-[var(--ink)] leading-snug">
                {title}
              </h2>
            )}
            {subtitle && (
              <p className="text-[12px] text-[var(--muted)] mt-0.5">
                {subtitle}
              </p>
            )}
          </div>
          {actions && <div className="flex items-center gap-2">{actions}</div>}
        </header>
      )}
      <div className={noPadding ? "" : "p-4"}>{children}</div>
    </section>
  );
}
