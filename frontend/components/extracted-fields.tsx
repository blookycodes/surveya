import type { ExtractedField } from "@/lib/types";

export function ExtractedFields({ fields }: { fields: ExtractedField[] }) {
  return (
    <section
      aria-labelledby="extracted-fields-heading"
      className="flex flex-col gap-4 rounded-xl border border-border bg-surface p-5 sm:p-6"
    >
      <div className="flex flex-col gap-1">
        <h2 id="extracted-fields-heading" className="text-fluid-heading">
          Extracted fields
        </h2>
        <p className="text-sm text-muted">
          Text read from the scan. Check low-confidence values against the original document.
        </p>
      </div>
      <dl className="flex flex-col divide-y divide-border">
        {fields.map((field) => {
          const confidencePercent = Math.round(field.confidence * 100);

          return (
            <div key={field.label} className="grid grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)] gap-x-4 gap-y-2 py-3">
              <dt className="text-sm text-muted">{field.label}</dt>
              <dd className="break-words text-right text-sm font-medium">{field.value}</dd>
              <div className="col-span-2 flex items-center gap-3">
                <div aria-hidden="true" className="h-1.5 flex-1 overflow-hidden rounded-full bg-background">
                  <div className="h-full rounded-full bg-primary" style={{ width: `${confidencePercent}%` }} />
                </div>
                <span className="text-xs tabular-nums text-muted">{confidencePercent}% confidence</span>
              </div>
            </div>
          );
        })}
      </dl>
    </section>
  );
}
