import { useCallback, useEffect, useState } from 'react'
import {
  ArrowRight,
  BarChart3,
  FileText,
  Lightbulb,
  Loader2,
  Sparkles,
} from 'lucide-react'
import { api } from '../services/api'

export function SolutionExplorerPage({ onNavigate, onActivityCreated }) {
  const [gaps, setGaps] = useState([])
  const [solutions, setSolutions] = useState([])
  const [selectedGapId, setSelectedGapId] = useState('all')
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState(null)

  const loadData = useCallback(async () => {
    setLoading(true)
    try {
      const [gapList, solList] = await Promise.all([api.listGaps(), api.listSolutions()])
      setGaps(gapList)
      setSolutions(solList)
    } catch (err) {
      setError(err.message || 'Failed to load generated solutions.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadData()
  }, [loadData])

  async function handleGenerateAll() {
    setGenerating(true)
    setError(null)
    try {
      const list = await api.generateAllSolutions()
      setSolutions(list)
      if (onActivityCreated) await onActivityCreated()
    } catch (err) {
      setError(err.message || 'Could not generate solutions.')
    } finally {
      setGenerating(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center rounded-xl border border-slate-200 bg-surface py-16 text-sm text-slate-600">
        <Loader2 className="mr-2 h-4 w-4 animate-spin text-primary" />
        <span>Loading candidate solutions...</span>
      </div>
    )
  }

  const filtered =
    selectedGapId === 'all'
      ? solutions
      : solutions.filter((s) => s.gap_id === Number(selectedGapId))

  return (
    <div className="space-y-6">
      <section className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-surface p-5 shadow-subtle">
        <div>
          <h2 className="text-base font-semibold text-navy">Solution Explorer</h2>
          <p className="text-xs text-slate-500">
            Student-feasible solutions generated for each detected research gap (minimum 3 per gap).
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {gaps.length > 0 && (
            <select
              value={selectedGapId}
              onChange={(e) => setSelectedGapId(e.target.value)}
              className="rounded-lg border border-slate-200 bg-canvas px-3 py-2 text-xs text-navy outline-none focus:border-primary"
            >
              <option value="all">All Gaps ({solutions.length} solutions)</option>
              {gaps.map((g) => (
                <option key={g.id} value={g.id}>
                  Gap #{g.id}: {g.title.slice(0, 48)}
                </option>
              ))}
            </select>
          )}

          <button
            type="button"
            onClick={handleGenerateAll}
            disabled={generating || gaps.length === 0}
            className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-xs font-medium text-white transition hover:bg-indigo-600 disabled:opacity-50"
          >
            {generating ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
            <span>Generate Missing Solutions</span>
          </button>

          <button
            type="button"
            onClick={() => onNavigate('feasibility')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-surface px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <BarChart3 className="h-3.5 w-3.5 text-primary" />
            <span>Compare Feasibility</span>
          </button>
        </div>
      </section>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
          {error}
        </div>
      )}

      {solutions.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-surface p-8 text-center shadow-subtle">
          <Lightbulb className="mx-auto h-10 w-10 text-primary/60" />
          <h3 className="mt-3 text-base font-semibold text-navy">No solutions generated yet</h3>
          <p className="mx-auto mt-1 max-w-md text-sm text-slate-600">
            Detect research gaps first, then generate at least three practical project solutions per gap.
          </p>
          <button
            type="button"
            onClick={() => onNavigate('gaps')}
            className="mt-5 inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-white transition hover:bg-indigo-600"
          >
            <span>Go to Research Gaps</span>
            <ArrowRight className="h-4 w-4" />
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          {filtered.map((sol) => (
            <article key={sol.id} className="flex flex-col justify-between rounded-xl border border-slate-200 bg-surface p-5 shadow-subtle">
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-wide text-primary">
                      Gap #{sol.gap_id}: {sol.gap_title}
                    </p>
                    <h3 className="mt-1 text-base font-semibold text-navy">{sol.title}</h3>
                  </div>
                  {sol.feasibility && (
                    <span className="shrink-0 rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-semibold text-emerald-800">
                      {sol.feasibility.final_score.toFixed(1)} / 100
                    </span>
                  )}
                </div>

                <p className="text-xs leading-relaxed text-slate-700">{sol.description}</p>

                <div className="rounded-lg border border-slate-100 bg-canvas/70 p-3 text-xs">
                  <p className="font-semibold text-navy">How It Addresses the Gap</p>
                  <p className="mt-1 text-slate-700">{sol.how_it_addresses_gap}</p>
                </div>

                <div className="text-xs">
                  <p className="font-semibold text-navy">Proposed Methodology</p>
                  <p className="mt-1 text-slate-600">{sol.proposed_methodology}</p>
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                      Algorithms
                    </p>
                    <div className="mt-1 flex flex-wrap gap-1">
                      {sol.suggested_algorithms.map((alg) => (
                        <span key={alg} className="rounded bg-slate-100 px-2 py-0.5 text-[11px] text-slate-700">
                          {alg}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                      Technologies
                    </p>
                    <div className="mt-1 flex flex-wrap gap-1">
                      {sol.technologies_required.map((tech) => (
                        <span key={tech} className="rounded bg-primary/10 px-2 py-0.5 text-[11px] font-medium text-primary">
                          {tech}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-2 text-xs text-slate-600 sm:grid-cols-2">
                  <div>
                    <span className="font-semibold text-navy">Datasets: </span>
                    {sol.dataset_requirements}
                  </div>
                  <div>
                    <span className="font-semibold text-navy">Outcome: </span>
                    {sol.expected_outcome}
                  </div>
                </div>
              </div>

              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
                <button
                  type="button"
                  onClick={() => onNavigate('feasibility')}
                  className="inline-flex items-center gap-1.5 text-xs font-medium text-primary hover:underline"
                >
                  <BarChart3 className="h-3.5 w-3.5" />
                  <span>Inspect / Edit Feasibility</span>
                </button>
                <button
                  type="button"
                  onClick={() => onNavigate('proposals')}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-navy px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800"
                >
                  <FileText className="h-3.5 w-3.5" />
                  <span>Draft Proposal</span>
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
