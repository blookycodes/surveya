import { StatusBadge } from "@/components/status-badge";
import type { RuleResult } from "@/lib/types";

export function ValidationRules({ rules }: { rules: RuleResult[] }) {
  return (
    <section
      aria-labelledby="validation-rules-heading"
      className="flex flex-col gap-4 rounded-xl border border-border bg-surface p-5 sm:p-6"
    >
      <div className="flex flex-col gap-1">
        <h2 id="validation-rules-heading" className="text-fluid-heading">
          Validation rules
        </h2>
        <p className="text-sm text-muted">
          Each result comes from a deterministic rule. No model makes the pass, warn or flag decision.
        </p>
      </div>
      <ul className="flex flex-col gap-3">
        {rules.map((rule) => (
          <li key={rule.ruleId} className="flex flex-col gap-2 rounded-lg border border-border p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-medium">{rule.title}</h3>
              <StatusBadge status={rule.status} />
            </div>
            <p className="text-sm text-muted">{rule.detail}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}
