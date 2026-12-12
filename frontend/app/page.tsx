import { RecordsDashboard } from "@/components/records-dashboard";

export default function HomePage() {
  return (
    <main
      id="main"
      className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-8 px-4 py-8 sm:px-6 sm:py-10 lg:px-8"
    >
      <header className="flex flex-col gap-2">
        <h1 className="text-fluid-display">Land records</h1>
        <p className="max-w-2xl text-muted">
          Scanned registers, mutation entries and cadastral maps, checked by
          deterministic rules. Flagged records wait for an officer before any
          approval.
        </p>
      </header>
      <RecordsDashboard />
    </main>
  );
}
