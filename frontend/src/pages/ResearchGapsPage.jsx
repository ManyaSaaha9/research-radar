import { useCallback, useEffect, useState } from 'react'
import {
  AlertTriangle,
  Compass,
  Lightbulb,
  Loader2,
  ShieldCheck,
  Sparkles,
  UploadCloud,
} from 'lucide-react'
import { api } from '../services/api'

export function ResearchGapsPage({ onNavigate, onActivityCreated }) {
  const [gaps, setGaps] = useState([])
  const [workflowTrace, setWorkflowTrace] = useState([])
  const [validationSummary, setValidationSummary] = useState(null)
  const [loading, setLoading] = useState(true)
  const [detecting, setDetecting] = useState(false)
  const [generatingGapId, setGeneratingGapId] = useState(null)
  const [error, setError] = useState(null)

  const loadGaps = useCallback(async () => {
    setLoading(true)
    try {
      const list = await api.listGaps()
      setGaps(list)
    } catch (err) {
      setError(err.message || 'Failed to load research gaps.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadGaps()
  }, [loadGaps])

  async function handleRunAgenticWorkflow(runFullPipeline) {
    setDetecting(true)
    setError(null)
    try {
      const res = await api.detectGaps({ run_full_pipeline: runFullPipeline })
      setGaps(res.gaps)
      setWorkflowTrace(res.workflow_trace || [])
      setValidationSummary(res.validation_summary || null)
      if (onActivityCreated) await onActivityCreated()
    } catch (err) {
      setError(err.message || 'Could not detect research gaps. Make sure at least one PDF is uploaded.')
    } finally {
      setDetecting(false)
    }
  }

  async function handleGenerateSolutions(gapId) {
    setGeneratingGapId(gapId)
    setError(null)
    try {
      await api.generateSolutionsForGap(gapId)
      if (onActivityCreated) await onActivityCreated()
      onNavigate('solutions')
    } catch (err) {
      setError(err.message || 'Failed to generate solutions.')
    } finally {
      setGeneratingGapId(null)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center rounded-xl border border-slate-200 bg-surface py-16 text-sm text-slate-600">
        <Loader2 className="mr-2 h-4 w-4 animate-spin text-primary" />
        <span>Loading research gaps...</span>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-slate-200 bg-surface p-5 shadow-subtle">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-base font-semibold text-navy">Agentic Research Gap Discovery</h2>
            <p className="mt-1 text-xs text-slate-600">
              Coordinated by LangGraph Supervisor: Retrieval Agent → Paper Analysis → Comparison → Gap Detection → Validation Agent.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => handleRunAgenticWorkflow(false)}
              disabled={detecting}
              className="inline-flex items-center gap-1.5 rounded-lg border border-primary/40 bg-primary/5 px-3.5 py-2 text-xs font-medium text-primary transition hover:bg-primary/10 disabled:opacity-60"
            >
              {detecting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Compass className="h-3.5 w-3.5" />}
              <span>Detect Gaps Only</span>
            </button>
            <button
              type="button"
              onClick={() => handleRunAgenticWorkflow(true)}
              disabled={detecting}
              className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-xs font-medium text-white shadow-sm transition hover:bg-indigo-600 disabled:opacity-60"
            >
              {detecting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
              <span>Run Full Agentic Pipeline (Gaps + Solutions + Scoring)</span>
            </button>
          </div>
        </div>

        {workflowTrace.length > 0 && (
          <div className="mt-4 rounded-lg border border-indigo-100 bg-indigo-50/50 p-3">
            <p className="text-[11px] font-semibold uppercase tracking-wide text-indigo-900">
              LangGraph Supervisor Execution Trace
            </p>
            <div className="mt-1.5 flex flex-wrap items-center gap-1.5 text-[11px] text-indigo-800">
              {workflowTrace.map((step, i) => (
                <span key={i} className="rounded bg-white px-2 py-0.5 ring-1 ring-indigo-200">
                  {step}
                </span>
              ))}
            </div>
            {validationSummary && (
              <p className="mt-2 flex items-center gap-1.5 text-xs text-indigo-900">
                <ShieldCheck className="h-4 w-4 text-emerald-600" />
                <span>
                  Validation Agent checked {validationSummary.total_gaps_checked} gap(s) · Flagged:{' '}
                  {validationSummary.flagged_gaps}
                </span>
              </p>
            )}
          </div>
        )}

        {error && (
          <div className="mt-4 flex items-center justify-between gap-3 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
            <span>{error}</span>
            <button
              type="button"
              onClick={() => onNavigate('upload')}
              className="inline-flex items-center gap-1 rounded bg-rose-700 px-2.5 py-1 font-medium text-white"
            >
              <UploadCloud className="h-3 w-3" />
              <span>Upload PDFs</span>
            </button>
          </div>
        )}
      </section>

      {gaps.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-surface p-8 text-center shadow-subtle">
          <Compass className="mx-auto h-10 w-10 text-primary/60" />
          <h3 className="mt-3 text-base font-semibold text-navy">No research gaps detected yet</h3>
          <p className="mx-auto mt-1 max-w-md text-sm text-slate-600">
            Click &quot;Run Full Agentic Pipeline&quot; above once your research papers are uploaded to extract evidence-backed potential research gaps.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {gaps.map((gap) => (
            <article key={gap.id} className="rounded-xl border border-slate-200 bg-surface p-5 shadow-subtle">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                        gap.origin_type === 'explicit'
                          ? 'bg-emerald-100 text-emerald-800'
                          : 'bg-amber-100 text-amber-800'
                      }`}
                    >
                      {gap.origin_type === 'explicit' ? 'Author-Explicit' : 'Inferred Potential Gap'}
                    </span>
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-medium text-slate-700">
                      Gap Confidence: {gap.confidence_level.toUpperCase()}
                    </span>
                  </div>
                  <h3 className="text-base font-semibold text-navy">{gap.title}</h3>
                </div>

                <button
                  type="button"
                  onClick={() => handleGenerateSolutions(gap.id)}
                  disabled={generatingGapId === gap.id}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-navy px-3.5 py-2 text-xs font-medium text-white transition hover:bg-slate-800 disabled:opacity-60"
                >
                  {generatingGapId === gap.id ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    <Lightbulb className="h-3.5 w-3.5" />
                  )}
                  <span>Generate 3+ Solutions</span>
                </button>
              </div>

              {gap.origin_type === 'inferred' && (
                <div className="mt-3 flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50/70 px-3 py-2 text-xs text-amber-900">
                  <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />
                  <span>
                    Inferred potential research gap based only on your uploaded papers; validate novelty against broader external literature before claiming absolute novelty.
                  </span>
                </div>
              )}

              <p className="mt-3 text-sm leading-relaxed text-slate-700">{gap.explanation}</p>

              <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2">
                <div className="rounded-lg border border-slate-100 bg-canvas/70 p-3 text-xs">
                  <p className="font-semibold uppercase tracking-wide text-slate-500">
                    Supporting Evidence
                  </p>
                  <p className="mt-1 leading-relaxed text-slate-700">{gap.supporting_evidence}</p>
                </div>
                <div className="rounded-lg border border-slate-100 bg-canvas/70 p-3 text-xs">
                  <p className="font-semibold uppercase tracking-wide text-slate-500">
                    Why This Gap Matters
                  </p>
                  <p className="mt-1 leading-relaxed text-slate-700">{gap.why_it_matters}</p>
                </div>
              </div>

              <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-slate-600">
                <span className="font-semibold text-slate-500">Page References:</span>
                {gap.page_references.map((ref, idx) => (
                  <span key={idx} className="rounded bg-slate-100 px-2 py-0.5 text-[11px]">
                    {ref}
                  </span>
                ))}
              </div>

              {gap.validation_notes && (
                <p className="mt-2.5 flex items-center gap-1.5 text-[11px] text-slate-500">
                  <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
                  <span>Validation Agent: {gap.validation_notes}</span>
                </p>
              )}
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
