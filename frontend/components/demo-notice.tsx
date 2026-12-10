export function DemoNotice() {
  return (
    <p
      role="status"
      className="rounded-lg border border-warn bg-warn-soft px-4 py-3 text-sm text-warn"
    >
      Backend unreachable. Showing synthetic demo records so the layout can be
      reviewed. Changes will not be saved until the API responds.
    </p>
  );
}
