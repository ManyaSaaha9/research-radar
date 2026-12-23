export function StatCard({ label, value, helper, icon: Icon, accentClass = 'text-primary bg-primary/10' }) {
  return (
    <div className="rounded-xl border border-slate-200/80 bg-surface p-4 shadow-subtle transition hover:border-slate-300">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
          <p className="mt-2 text-2xl font-semibold tracking-tight text-navy">{value}</p>
          {helper && <p className="mt-1 text-xs text-slate-500">{helper}</p>}
        </div>
        <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg ${accentClass}`}>
          <Icon className="h-5 w-5" />
        </div>
      </div>
    </div>
  )
}
