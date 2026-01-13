/**
 * Loading skeleton component for perceived performance
 */
export default function LoadingSkeleton({ type = 'text', rows = 3 }) {
  if (type === 'card') {
    return (
      <div className="card p-6 space-y-4 animate-pulse">
        <div className="h-6 skeleton w-1/3" />
        <div className="space-y-2">
          <div className="h-4 skeleton w-full" />
          <div className="h-4 skeleton w-5/6" />
          <div className="h-4 skeleton w-4/6" />
        </div>
      </div>
    );
  }

  if (type === 'table') {
    return (
      <div className="space-y-3 animate-pulse">
        <div className="h-10 skeleton w-full rounded-lg" />
        {[...Array(rows)].map((_, i) => (
          <div key={i} className="h-12 skeleton w-full rounded-lg" />
        ))}
      </div>
    );
  }

  if (type === 'brief') {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 animate-pulse">
        <div className="card p-4 space-y-3">
          <div className="h-5 skeleton w-24" />
          {[...Array(3)].map((_, i) => (
            <div key={i} className="flex justify-between">
              <div className="h-4 skeleton w-16" />
              <div className="h-4 skeleton w-20" />
            </div>
          ))}
        </div>
        <div className="card p-4 space-y-3">
          <div className="h-5 skeleton w-24" />
          {[...Array(3)].map((_, i) => (
            <div key={i} className="flex justify-between">
              <div className="h-4 skeleton w-16" />
              <div className="h-4 skeleton w-20" />
            </div>
          ))}
        </div>
      </div>
    );
  }

  // Default: text skeleton
  return (
    <div className="space-y-3 animate-pulse">
      {[...Array(rows)].map((_, i) => (
        <div
          key={i}
          className="h-4 skeleton"
          style={{ width: `${85 - i * 10}%` }}
        />
      ))}
    </div>
  );
}
