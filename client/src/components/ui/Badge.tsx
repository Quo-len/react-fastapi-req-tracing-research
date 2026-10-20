import type { HTMLAttributes } from "react";

export type BadgeVariant =
  | "default"
  | "blue"
  | "success"
  | "warning"
  | "danger"
  | "purple";

export interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: BadgeVariant;
  pill?: boolean;
}

const badgeVariants: Record<BadgeVariant, string> = {
  default: "bg-gray-100 text-gray-700 border-gray-200",
  blue: "bg-blue-100 text-blue-800 border-blue-200",
  success: "bg-emerald-100 text-emerald-800 border-emerald-200",
  warning: "bg-amber-100 text-amber-800 border-amber-200",
  danger: "bg-red-100 text-red-800 border-red-200",
  purple: "bg-purple-100 text-purple-800 border-purple-200",
};

export const Badge: React.FC<BadgeProps> = ({
  variant = "default",
  pill = false,
  className = "",
  children,
  ...props
}) => {
  return (
    <span
      className={`inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-0.5 border ${
        pill ? "rounded-full" : "rounded-md"
      } ${badgeVariants[variant]} ${className}`}
      {...props}
    >
      {children}
    </span>
  );
};
