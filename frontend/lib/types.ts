export type ValidationStatus = "pass" | "warn" | "flag";

export type RecordKind = "register" | "mutation" | "survey_map";

export type RecordSummary = {
  id: string;
  parcelNumber: string;
  village: string;
  district: string;
  state: string;
  recordKind: RecordKind;
  receivedAt: string;
  status: ValidationStatus;
};

export type ExtractedField = {
  label: string;
  value: string;
  confidence: number;
};

export type RuleResult = {
  ruleId: string;
  title: string;
  status: ValidationStatus;
  detail: string;
};

export type AuditEntry = {
  sequence: number;
  action: string;
  actor: string;
  occurredAt: string;
  previousHash: string;
  hash: string;
};

export type RecordDetail = RecordSummary & {
  extractedFields: ExtractedField[];
  rules: RuleResult[];
  audit: AuditEntry[];
};
