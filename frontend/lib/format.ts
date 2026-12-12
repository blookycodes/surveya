import type { RecordKind } from "@/lib/types";

export const RECORD_KIND_LABELS: Record<RecordKind, string> = {
  register: "Ownership register",
  mutation: "Mutation entry",
  survey_map: "Cadastral map",
};

export function recordKindLabel(kind?: RecordKind): string {
  return kind ? RECORD_KIND_LABELS[kind] : "Land record";
}

// Fixed to UTC so server and client render identical text and avoid hydration mismatches.
const dateFormatter = new Intl.DateTimeFormat("en-GB", { dateStyle: "medium", timeZone: "UTC" });
const dateTimeFormatter = new Intl.DateTimeFormat("en-GB", {
  dateStyle: "medium",
  timeStyle: "short",
  timeZone: "UTC",
});

export function formatDate(isoDate: string): string {
  return dateFormatter.format(new Date(isoDate));
}

export function formatDateTime(isoDate: string): string {
  return `${dateTimeFormatter.format(new Date(isoDate))} UTC`;
}
