import type { ValidationStatus } from "@/lib/types";

const STATUS_STYLES: Record<ValidationStatus, { label: string; className: string }> = {
  pass: { label: "Pass", className: "bg-pass-soft text-pass" },
  warn: { label: "Warn", className: "bg-warn-soft text-warn" },
  flag: { label: "Flag", className: "bg-flag-soft text-flag" },
};

export function StatusBadge({ status }: { status: ValidationStatus }) {
  const style = STATUS_STYLES[status];

  return (
    <span
      className={`inline-flex shrink-0 items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ${style.className}`}
    >
      <span aria-hidden="true" className="size-1.5 rounded-full bg-current" />
      {style.label}
    </span>
  );
}
