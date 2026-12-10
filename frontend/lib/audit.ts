import type { AuditEntry } from "@/lib/types";

export const GENESIS_HASH = "GENESIS";

export function sortBySequence(entries: AuditEntry[]): AuditEntry[] {
  return [...entries].sort((a, b) => a.sequence - b.sequence);
}

// Checks only that each entry points at its predecessor. Cryptographic re-hashing is the backend's job.
export function isChainIntact(orderedEntries: AuditEntry[]): boolean {
  return orderedEntries.every((entry, index) =>
    index === 0
      ? entry.previousHash === GENESIS_HASH
      : entry.previousHash === orderedEntries[index - 1].hash,
  );
}
