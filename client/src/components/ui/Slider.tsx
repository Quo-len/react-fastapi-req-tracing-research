import { useState } from "react";

export interface SliderProps {
  label: string;
  value: number;
  onChange: (val: number) => void;
  onValidityChange?: (valid: boolean) => void;
  min: number;
  max: number;
  step?: number;
  disabled?: boolean;
  disabledReason?: string;
  className?: string;
}

export function Slider({
  label,
  value,
  onChange,
  onValidityChange,
  min,
  max,
  step = 0.01,
  disabled = false,
  disabledReason,
  className = "",
}: SliderProps) {
  const [localText, setLocalText] = useState(value.toFixed(2));
  const [error, setError] = useState<string | null>(null);

  const [previousValue, setPreviousValue] = useState(value);
  if (value !== previousValue) {
    setPreviousValue(value);
    setLocalText(value.toFixed(2));
    setError(null);
  }

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const raw = e.target.value;
    setLocalText(raw);

    const parsed = raw.trim() ? Number(raw) : NaN;
    if (!Number.isFinite(parsed)) {
      setError("Введіть число");
      onValidityChange?.(false);
      return;
    }

    if (parsed < min || parsed > max) {
      setError(`Діапазон від ${min.toFixed(2)} до ${max.toFixed(2)}`);
      onValidityChange?.(false);
      return;
    }

    setError(null);
    onValidityChange?.(true);
    onChange(parsed);
  };

  const handleSliderChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = parseFloat(e.target.value);
    setLocalText(val.toFixed(2));
    setError(null);
    onValidityChange?.(true);
    onChange(val);
  };

  return (
    <div
      className={`flex flex-col gap-1 ${disabled ? "opacity-50" : ""} ${className}`}
      title={disabled && disabledReason ? disabledReason : undefined}
    >
      <div className="flex items-center justify-between gap-2">
        <label className="text-[12px] font-medium text-[var(--muted)] flex items-center gap-1.5 select-none">
          {label}
        </label>
        <div className="relative">
          <input
            type="number"
            aria-label={`${label}: числове значення`}
            min={min}
            max={max}
            step={step}
            value={localText}
            disabled={disabled}
            onChange={handleInputChange}
            className={`w-14 h-7 text-right px-1.5 text-[12px] font-mono rounded-[6px] border bg-[var(--panel)] text-[var(--ink)] focus:outline-none focus:ring-1 focus:ring-[var(--accent)] ${
              error
                ? "border-[var(--bad)] text-[var(--bad)]"
                : "border-[var(--line)]"
            }`}
          />
        </div>
      </div>

      <div className="flex items-center gap-2">
        <input
          type="range"
          aria-label={label}
          min={min}
          max={max}
          step={step}
          value={value}
          disabled={disabled}
          onChange={handleSliderChange}
          className="w-full h-1.5 rounded-[3px] accent-[var(--accent)] cursor-pointer disabled:cursor-not-allowed bg-[var(--line)]"
        />
      </div>

      {error ? (
        <span className="text-[11px] text-[var(--bad)] leading-tight">
          {error}
        </span>
      ) : disabled && disabledReason ? (
        <span className="text-[11px] text-[var(--muted)] leading-tight italic">
          {disabledReason}
        </span>
      ) : null}
    </div>
  );
}
