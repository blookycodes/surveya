import { isChainIntact, sortBySequence } from "@/lib/audit";
import { formatDateTime } from "@/lib/format";
import type { AuditEntry } from "@/lib/types";

export function AuditChain({
  entries,
  verifiable = true,
}: {
  entries: AuditEntry[];
  /** False when `entries` is only this record's slice of the global chain. */
  verifiable?: boolean;
}) {
  const orderedEntries = sortBySequence(entries);
  const linksConsistent = isChainIntact(orderedEntries);

  return (
    <section
      aria-labelledby="audit-chain-heading"
      className="flex flex-col gap-5 rounded-xl border border-border bg-surface p-5 sm:p-6"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-col gap-1">
          <h2 id="audit-chain-heading" className="text-fluid-heading">
            Audit trail
          </h2>
          <p className="text-sm text-muted">Every state change is linked to the entry before it.</p>
        </div>
        {verifiable ? (
          <p className={`text-sm font-medium ${linksConsistent ? "text-pass" : "text-flag"}`}>
            {linksConsistent ? "Chain links consistent" : "Chain link mismatch"}
          </p>
        ) : (
          <p className="text-sm text-muted">Full-chain verification is run by an administrator.</p>
        )}
      </div>
      <ol className="flex flex-col">
        {orderedEntries.map((entry, index) => {
          const isLast = index === orderedEntries.length - 1;

          return (
            <li key={entry.sequence} className="grid grid-cols-[1.25rem_minmax(0,1fr)] gap-x-4">
              <div aria-hidden="true" className="relative flex justify-center">
                <span className="relative z-10 mt-1.5 size-3 rounded-full bg-primary ring-4 ring-surface" />
                {!isLast && <span className="absolute top-3 bottom-0 w-px bg-border" />}
              </div>
              <div className={`flex min-w-0 flex-col gap-1.5 ${isLast ? "" : "pb-6"}`}>
                <p className="font-medium capitalize">
                  {entry.action.replace(/_/g, " ")}
                  <span className="text-sm font-normal text-muted"> by {entry.actor}</span>
                </p>
                <time dateTime={entry.occurredAt} className="text-sm text-muted">
                  {formatDateTime(entry.occurredAt)}
                </time>
                <dl className="grid gap-1 font-mono text-xs text-muted">
                  <div className="flex min-w-0 gap-2">
                    <dt className="w-10 shrink-0">prev</dt>
                    <dd className="truncate">{entry.previousHash}</dd>
                  </div>
                  <div className="flex min-w-0 gap-2">
                    <dt className="w-10 shrink-0">hash</dt>
                    <dd className="truncate text-foreground">{entry.hash}</dd>
                  </div>
                </dl>
              </div>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
