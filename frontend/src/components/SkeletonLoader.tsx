export function SkeletonLoader({ label }: { label: string }) {
  return (
    <div className="loading-state" role="status" aria-live="polite">
      <div className="w-full max-w-xl space-y-3" aria-hidden="true">
        <div className="skeleton-bar h-5 w-1/3" />
        <div className="grid grid-cols-3 gap-3">
          <div className="skeleton-bar h-12" />
          <div className="skeleton-bar h-12" />
          <div className="skeleton-bar h-12" />
        </div>
        <div className="skeleton-bar h-3 w-4/5" />
        <div className="skeleton-bar h-3 w-3/5" />
      </div>
      <span className="text-sm text-slate-400">{label}</span>
    </div>
  );
}
