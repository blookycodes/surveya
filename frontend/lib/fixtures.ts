import type { RecordDetail, RecordSummary } from "@/lib/types";

// Synthetic records only, per the project's data rules. Used when the backend cannot be reached.
export const DEMO_RECORDS: RecordDetail[] = [
  {
    id: "rec-1001",
    parcelNumber: "SYN-2026-0001",
    village: "Sample Village A",
    district: "Demo District North",
    state: "Demo State",
    recordKind: "register",
    receivedAt: "2026-11-02T09:30:00Z",
    status: "pass",
    extractedFields: [
      { label: "Owner name", value: "Synthetic Owner One", confidence: 0.97 },
      { label: "Survey number", value: "41/2", confidence: 0.94 },
      { label: "Area", value: "1.20 ha", confidence: 0.92 },
      { label: "Last mutation date", value: "14 Mar 2019", confidence: 0.88 },
    ],
    rules: [
      {
        ruleId: "R-OWN-01",
        title: "Owner matches mutation history",
        status: "pass",
        detail: "Owner name agrees with the most recent mutation entry.",
      },
      {
        ruleId: "R-AREA-01",
        title: "Area agrees with cadastral map",
        status: "pass",
        detail: "Register 1.20 ha and map 1.19 ha differ by 0.8%, within the 2% tolerance.",
      },
      {
        ruleId: "R-CONF-01",
        title: "Extraction confidence",
        status: "pass",
        detail: "All fields are at or above the 0.85 confidence threshold.",
      },
      {
        ruleId: "R-CONFL-01",
        title: "No conflicting active registration",
        status: "pass",
        detail: "No other active registration references survey number 41/2.",
      },
    ],
    audit: [
      {
        sequence: 1,
        action: "ingested",
        actor: "pipeline:ocr-v1",
        occurredAt: "2026-11-02T09:30:12Z",
        previousHash: "GENESIS",
        hash: "3b7e91a0c4d2f658",
      },
      {
        sequence: 2,
        action: "fields extracted",
        actor: "pipeline:extract-v1",
        occurredAt: "2026-11-02T09:31:40Z",
        previousHash: "3b7e91a0c4d2f658",
        hash: "c81d04fa27e6b913",
      },
      {
        sequence: 3,
        action: "validated",
        actor: "rules:v1.4",
        occurredAt: "2026-11-02T09:32:05Z",
        previousHash: "c81d04fa27e6b913",
        hash: "5fa2d7e09b18c4a6",
      },
    ],
  },
  {
    id: "rec-1002",
    parcelNumber: "SYN-2026-0002",
    village: "Sample Village A",
    district: "Demo District North",
    state: "Demo State",
    recordKind: "mutation",
    receivedAt: "2026-11-05T14:12:00Z",
    status: "warn",
    extractedFields: [
      { label: "Owner name", value: "Synthetic Owner Two", confidence: 0.95 },
      { label: "Survey number", value: "41/5", confidence: 0.93 },
      { label: "Area", value: "1.20 ha", confidence: 0.93 },
      { label: "Mutation date", value: "02 Jul 2024", confidence: 0.9 },
    ],
    rules: [
      {
        ruleId: "R-OWN-01",
        title: "Owner matches mutation history",
        status: "pass",
        detail: "Owner name agrees with the most recent mutation entry.",
      },
      {
        ruleId: "R-AREA-01",
        title: "Area agrees with cadastral map",
        status: "warn",
        detail:
          "Register 1.20 ha and map 1.24 ha differ by 3.3%. This exceeds the 2% warning threshold and is below the 5% flag threshold.",
      },
      {
        ruleId: "R-CONF-01",
        title: "Extraction confidence",
        status: "pass",
        detail: "All fields are at or above the 0.85 confidence threshold.",
      },
      {
        ruleId: "R-CONFL-01",
        title: "No conflicting active registration",
        status: "pass",
        detail: "No other active registration references survey number 41/5.",
      },
    ],
    audit: [
      {
        sequence: 1,
        action: "ingested",
        actor: "pipeline:ocr-v1",
        occurredAt: "2026-11-05T14:12:30Z",
        previousHash: "GENESIS",
        hash: "9d0c2e71b4a85f30",
      },
      {
        sequence: 2,
        action: "fields extracted",
        actor: "pipeline:extract-v1",
        occurredAt: "2026-11-05T14:13:55Z",
        previousHash: "9d0c2e71b4a85f30",
        hash: "e4a71c9d2b06f158",
      },
      {
        sequence: 3,
        action: "validated",
        actor: "rules:v1.4",
        occurredAt: "2026-11-05T14:14:20Z",
        previousHash: "e4a71c9d2b06f158",
        hash: "27b9f0c3e18d6a4b",
      },
    ],
  },
  {
    id: "rec-1003",
    parcelNumber: "SYN-2026-0003",
    village: "Sample Village B",
    district: "Demo District South",
    state: "Demo State",
    recordKind: "register",
    receivedAt: "2026-11-07T11:05:00Z",
    status: "flag",
    extractedFields: [
      { label: "Owner name", value: "Synthetic Owner Three", confidence: 0.95 },
      { label: "Survey number", value: "41/7", confidence: 0.9 },
      { label: "Area", value: "0.45 ha", confidence: 0.91 },
      { label: "Registration year", value: "2021", confidence: 0.86 },
    ],
    rules: [
      {
        ruleId: "R-OWN-01",
        title: "Owner matches mutation history",
        status: "pass",
        detail: "Owner name agrees with the most recent mutation entry.",
      },
      {
        ruleId: "R-AREA-01",
        title: "Area agrees with cadastral map",
        status: "pass",
        detail: "Register 0.45 ha and map 0.45 ha match exactly.",
      },
      {
        ruleId: "R-CONF-01",
        title: "Extraction confidence",
        status: "pass",
        detail: "All fields are at or above the 0.85 confidence threshold.",
      },
      {
        ruleId: "R-CONFL-01",
        title: "No conflicting active registration",
        status: "flag",
        detail:
          "Survey number 41/7 also appears on an active sale deed in Demo District North with a different owner. Hold for officer review.",
      },
    ],
    audit: [
      {
        sequence: 1,
        action: "ingested",
        actor: "pipeline:ocr-v1",
        occurredAt: "2026-11-07T11:05:40Z",
        previousHash: "GENESIS",
        hash: "0a6f5d2c8e1b7943",
      },
      {
        sequence: 2,
        action: "fields extracted",
        actor: "pipeline:extract-v1",
        occurredAt: "2026-11-07T11:07:10Z",
        previousHash: "0a6f5d2c8e1b7943",
        hash: "b13e97a0d4c52f81",
      },
      {
        sequence: 3,
        action: "validated",
        actor: "rules:v1.4",
        occurredAt: "2026-11-07T11:07:32Z",
        previousHash: "b13e97a0d4c52f81",
        hash: "d8c40e2a6b9f1753",
      },
    ],
  },
];

export function toRecordSummary(record: RecordDetail): RecordSummary {
  return {
    id: record.id,
    parcelNumber: record.parcelNumber,
    village: record.village,
    district: record.district,
    state: record.state,
    recordKind: record.recordKind,
    receivedAt: record.receivedAt,
    status: record.status,
  };
}
