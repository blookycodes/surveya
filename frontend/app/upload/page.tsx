import { UploadForm } from "@/components/upload-form";

export default function UploadPage() {
  return (
    <main
      id="main"
      className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-8 px-4 py-8 sm:px-6 sm:py-10 lg:px-8"
    >
      <header className="flex flex-col gap-2">
        <h1 className="text-fluid-display">Upload a record</h1>
        <p className="max-w-2xl text-muted">
          The scan is extracted, validated and written to the audit trail.
          Anything flagged is held for officer review.
        </p>
      </header>
      <div className="w-full max-w-2xl">
        <UploadForm />
      </div>
    </main>
  );
}
