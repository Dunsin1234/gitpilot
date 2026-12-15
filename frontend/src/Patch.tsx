import { lazy, Suspense } from "react";
const PatchView = lazy(() => import("./PatchView"));
export function Patch({ patch }: { patch: string }) {
  return (
    <Suspense fallback={<div className="skeleton">Loading patch…</div>}>
      <PatchView patch={patch} />
    </Suspense>
  );
}
