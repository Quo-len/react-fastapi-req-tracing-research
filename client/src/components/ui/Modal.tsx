import { useEffect, type ReactNode } from "react";
import { X } from "lucide-react";

export interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  title: string;
  subtitle?: string;
  children: ReactNode;
  footer?: ReactNode;
  maxWidth?: "md" | "lg" | "xl" | "2xl" | "4xl";
}

const maxWidthStyles = {
  md: "max-w-md",
  lg: "max-w-lg",
  xl: "max-w-xl",
  "2xl": "max-w-2xl",
  "4xl": "max-w-4xl",
};

export function Modal({
  isOpen,
  onClose,
  title,
  subtitle,
  children,
  footer,
  maxWidth = "xl",
}: ModalProps) {
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && isOpen) {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div
        className="fixed inset-0 bg-black/40 backdrop-blur-[2px] transition-opacity"
        onClick={onClose}
        aria-hidden="true"
      />

      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="modal-title"
        className={`relative w-full ${maxWidthStyles[maxWidth]} rounded-[10px] border border-[var(--line)] bg-[var(--panel)] shadow-lg overflow-hidden flex flex-col max-h-[90vh] z-10 transition-transform`}
      >
        <header className="flex items-center justify-between border-b border-[var(--line)] px-5 py-3.5">
          <div>
            <h2
              id="modal-title"
              className="text-[16px] font-semibold text-[var(--ink)]"
            >
              {title}
            </h2>
            {subtitle && (
              <p className="text-[12px] text-[var(--muted)] mt-0.5">
                {subtitle}
              </p>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1 text-[var(--muted)] hover:text-[var(--ink)] rounded-[6px] hover:bg-[var(--line)]/30 transition-colors"
            aria-label="Закрити"
          >
            <X size={18} />
          </button>
        </header>

        <div className="p-5 overflow-y-auto flex-1">{children}</div>

        {footer && (
          <footer className="border-t border-[var(--line)] px-5 py-3 bg-[var(--bg)]/50 flex items-center justify-end gap-2.5">
            {footer}
          </footer>
        )}
      </div>
    </div>
  );
}
