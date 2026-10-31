import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from "react";
import { Loader2 } from "lucide-react";

export type ButtonVariant =
  | "primary"
  | "outline"
  | "ghost"
  | "danger"
  | "ok"
  | "secondary"
  | "warning"
  | "success";

export type ButtonSize = "sm" | "md" | "lg";

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  icon?: ReactNode;
  isLoading?: boolean;
}

const variantStyles: Record<ButtonVariant, string> = {
  primary:
    "bg-[var(--accent)] text-white hover:brightness-105 active:brightness-95 focus-visible:ring-2 focus-visible:ring-[var(--accent)]/30 border border-transparent shadow-none",
  outline:
    "border border-[var(--line)] bg-[var(--panel)] text-[var(--ink)] hover:bg-[var(--bg)] active:bg-[var(--line)]/30 focus-visible:ring-2 focus-visible:ring-[var(--accent)]/20",
  ghost:
    "border border-transparent bg-transparent text-[var(--muted)] hover:text-[var(--ink)] hover:bg-[var(--line)]/20 active:bg-[var(--line)]/40 focus-visible:ring-2 focus-visible:ring-[var(--accent)]/20",
  danger:
    "border border-[var(--bad)] bg-transparent text-[var(--bad)] hover:bg-[var(--bad)]/10 active:bg-[var(--bad)]/20 focus-visible:ring-2 focus-visible:ring-[var(--bad)]/30",
  ok: "border border-[var(--ok)] bg-transparent text-[var(--ok)] hover:bg-[var(--ok)]/10 active:bg-[var(--ok)]/20 focus-visible:ring-2 focus-visible:ring-[var(--ok)]/30",
  secondary:
    "border border-[var(--line)] bg-[var(--bg)] text-[var(--ink)] hover:bg-[var(--line)]/20 active:bg-[var(--line)]/40 focus-visible:ring-2 focus-visible:ring-[var(--accent)]/20",
  warning:
    "border border-amber-300 bg-amber-50 text-amber-800 hover:bg-amber-100 active:bg-amber-200 focus-visible:ring-2 focus-visible:ring-amber-400",
  success:
    "border border-[var(--ok)] bg-[var(--ok)] text-white hover:brightness-105 active:brightness-95 focus-visible:ring-2 focus-visible:ring-[var(--ok)]/30",
};

const sizeStyles: Record<ButtonSize, string> = {
  sm: "h-8 px-2.5 text-[12px] gap-1.5",
  md: "h-9 px-3.5 text-[13px] gap-2",
  lg: "h-11 px-4 text-[15px] gap-2.5",
};

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  (
    {
      variant = "outline",
      size = "md",
      icon,
      isLoading = false,
      disabled,
      className = "",
      children,
      ...props
    },
    ref,
  ) => {
    return (
      <button
        ref={ref}
        disabled={disabled || isLoading}
        className={`inline-flex items-center justify-center font-medium rounded-[6px] transition-colors focus:outline-none disabled:pointer-events-none disabled:opacity-45 select-none ${variantStyles[variant]} ${sizeStyles[size]} ${className}`}
        {...props}
      >
        {isLoading ? (
          <Loader2
            className="animate-spin text-current"
            size={size === "sm" ? 14 : 16}
          />
        ) : (
          icon && <span className="inline-flex shrink-0">{icon}</span>
        )}
        {children}
      </button>
    );
  },
);

Button.displayName = "Button";
