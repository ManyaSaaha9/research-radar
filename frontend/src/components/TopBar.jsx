import { Menu, RefreshCw } from 'lucide-react'

export function TopBar({ title, health, loading, onRefresh, onOpenMenu }) {
  const isHealthy = health?.status === 'ok'
  const providerLabel = health?.llm_provider ? health.llm_provider.toUpperCase() : 'UNAVAILABLE'

  return (
    <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200 bg-surface/90 px-4 backdrop-blur-sm sm:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenMenu}
          className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
          aria-label="Open navigation"
        >
          <Menu className="h-5 w-5" />
        </button>
        <div>
          <h1 className="text-base font-semibold text-navy sm:text-lg">{title}</h1>
          <p className="hidden text-xs text-slate-500 sm:block">
            Spot the gaps. Discover what&apos;s next.
          </p>
        </div>
      </div>

      <div className="flex items-center gap-2.5">
        <div className="hidden items-center gap-2 rounded-full border border-slate-200 bg-canvas px-3 py-1.5 text-xs font-medium text-slate-700 sm:flex">
          <span
            className={`h-2 w-2 rounded-full ${
              isHealthy ? 'bg-emerald-500' : 'bg-amber-500'
            }`}
          />
          <span>{isHealthy ? 'API Connected' : 'API Offline'}</span>
          <span className="text-slate-300">•</span>
          <span className="text-primary">{providerLabel}</span>
          {health?.demo_mode_active && (
            <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800">
              DEMO MODE
            </span>
          )}
        </div>

        <button
          type="button"
          onClick={onRefresh}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-surface px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-50 disabled:opacity-60"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>
    </header>
  )
}
