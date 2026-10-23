import type { ReactNode } from "react";

export interface SegmentOption<T extends string = string> {
  value: T;
  label: ReactNode;
  disabled?: boolean;
}

export interface SegmentedProps<T extends string = string> {
  value: T;
  onChange: (value: T) => void;
  options: SegmentOption<T>[];
  size?: "sm" | "md";
  className?: string;
  disabled?: boolean;
}

export function Segmented<T extends string = string>({
  value,
  onChange,
  options,
  size = "md",
  className = "",
  disabled = false,
}: SegmentedProps<T>) {
  const containerSize = size === "sm" ? "p-0.5 text-[12px]" : "p-1 text-[13px]";
  const itemPadding = size === "sm" ? "px-2.5 py-1" : "px-3 py-1.5";

  return (
    <div
      role="radiogroup"
      className={`inline-flex items-center rounded-[6px] border border-[var(--line)] bg-[var(--bg)] ${containerSize} ${disabled ? "opacity-50 pointer-events-none" : ""} ${className}`}
    >
      {options.map((opt) => {
        const isSelected = opt.value === value;
        const isDisabled = disabled || opt.disabled;

        return (
          <button
            key={opt.value}
            type="button"
            role="radio"
            aria-checked={isSelected}
            disabled={isDisabled}
            onClick={() => !isDisabled && onChange(opt.value)}
            className={`font-medium rounded-[5px] transition-all select-none ${itemPadding} ${
              isSelected
                ? "bg-[var(--panel)] text-[var(--ink)] shadow-[0_1px_2px_rgba(0,0,0,0.06)] border border-[var(--line)]/60 font-semibold"
                : "text-[var(--muted)] hover:text-[var(--ink)]"
            } ${isDisabled ? "opacity-40 cursor-not-allowed" : "cursor-pointer"}`}
          >
            {opt.label}
          </button>
        );
      })}
    </div>
  );
}
