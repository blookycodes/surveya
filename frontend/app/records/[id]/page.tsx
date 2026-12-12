import { Suspense } from "react";
import { RecordDetailView } from "@/components/record-detail-view";

type RecordPageProps = {
  params: Promise<{ id: string }>;
};

export default function RecordPage({ params }: RecordPageProps) {
  return (
    <main
      id="main"
      className="mx-auto flex w-full max-w-6xl flex-1 flex-col px-4 py-8 sm:px-6 sm:py-10 lg:px-8"
    >
      <Suspense
        fallback={
          <p role="status" className="text-muted">
            Loading record…
          </p>
        }
      >
        <RecordDetailLoader params={params} />
      </Suspense>
    </main>
  );
}

async function RecordDetailLoader({ params }: RecordPageProps) {
  const { id } = await params;

  return <RecordDetailView recordId={id} />;
}
