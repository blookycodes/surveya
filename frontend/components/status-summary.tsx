import { StatusBadge } from "@/components/status-badge";
import type { RecordSummary, ValidationStatus } from "@/lib/types";

const SUMMARY_CARDS: { status: ValidationStatus; label: string; description: string }[] = [
  { status: "flag", label: "Flagged", description: "Conflicts that block approval" },
  { status: "warn", label: "Needs review", description: "Within tolerance, but an officer should check" },
  { status: "pass", label: "Passed", description: "Every rule agrees" },
];

export function StatusSummary({ records }: { records: RecordSummary[] }) {
  return (
    <section aria-label="Status summary" className="grid gap-3 sm:grid-cols-3">
      {SUMMARY_CARDS.map((card) => {
        const count = records.filter((record) => record.status === card.status).length;

        return (
          <article
            key={card.status}
            className="flex flex-col gap-3 rounded-xl border border-border bg-surface p-5"
          >
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-sm font-medium text-muted">{card.label}</h2>
              <StatusBadge status={card.status} />
            </div>
            <p className="text-3xl font-semibold tabular-nums">{count}</p>
            <p className="text-sm text-muted">{card.description}</p>
          </article>
        );
      })}
    </section>
  );
}
