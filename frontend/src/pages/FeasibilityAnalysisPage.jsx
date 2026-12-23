import { useCallback, useEffect, useState } from 'react'
import {
  Award,
  BarChart3,
  CheckCircle2,
  Info,
  Loader2,
  Save,
  SlidersHorizontal,
} from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api } from '../services/api'

const CRITERIA = [
  { key: 'technical_feasibility', label: 'Technical Feasibility', weight: 25 },
  { key: 'dataset_availability', label: 'Dataset Availability', weight: 20 },
  { key: 'implementation_time', label: 'Implementation Time', weight: 20 },
  { key: 'cost_and_resources', label: 'Cost & Resources', weight: 15 },
  { key: 'required_skills', label: 'Required Skills & Complexity', weight: 10 },
  { key: 'expected_impact', label: 'Expected Impact', weight: 10 },
]

function categoryBadge(category) {
  if (category === 'Highly Feasible') return 'bg-emerald-100 text-emerald-800'
  if (category === 'Moderately Feasible') return 'bg-indigo-100 text-indigo-800'
  if (category === 'Challenging') return 'bg-amber-100 text-amber-800'
  return 'bg-rose-100 text-rose-800'
}

export function FeasibilityAnalysisPage({ onNavigate, onActivityCreated }) {
  const [rankedData, setRankedData] = useState(null)
  const [selectedId, setSelectedId] = useState(null)
  const [draftRatings, setDraftRatings] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [feedback, setFeedback] = useState(null)
  const [error, setError] = useState(null)

  const loadRanked = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await api.getRankedSolutions()
      setRankedData(data)
      if (data.ranked_solutions.length > 0) {
        const target =
          data.ranked_solutions.find((s) => s.id === selectedId) || data.ranked_solutions[0]
        setSelectedId(target.id)
        if (target.feasibility) {
          setDraftRatings({
            technical_feasibility: target.feasibility.technical_feasibility,
            dataset_availability: target.feasibility.dataset_availability,
            implementation_time: target.feasibility.implementation_time,
            cost_and_resources: target.feasibility.cost_and_resources,
            required_skills: target.feasibility.required_skills,
            expected_impact: target.feasibility.expected_impact,
          })
        }
      }
    } catch (err) {
      setError(err.message || 'Failed to load feasibility rankings.')
    } finally {
      setLoading(false)
    }
  }, [selectedId])

  useEffect(() => {
    loadRanked()
  }, [loadRanked])

  function selectSolution(sol) {
    setSelectedId(sol.id)
    setFeedback(null)
    if (sol.feasibility) {
      setDraftRatings({
        technical_feasibility: sol.feasibility.technical_feasibility,
        dataset_availability: sol.feasibility.dataset_availability,
        implementation_time: sol.feasibility.implementation_time,
        cost_and_resources: sol.feasibility.cost_and_resources,
        required_skills: sol.feasibility.required_skills,
        expected_impact: sol.feasibility.expected_impact,
      })
    }
  }

  async function handleSaveRecalculation() {
    if (!selectedId || !draftRatings) return
    setSaving(true)
    setFeedback(null)
    setError(null)
    try {
      await api.updateFeasibilityRatings(selectedId, draftRatings)
      await loadRanked()
      if (onActivityCreated) await onActivityCreated()
      setFeedback('Ratings saved and deterministic feasibility score recalculated in Python.')
    } catch (err) {
      setError(err.message || 'Failed to recalculate feasibility score.')
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center rounded-xl border border-slate-200 bg-surface py-16 text-sm text-slate-600">
        <Loader2 className="mr-2 h-4 w-4 animate-spin text-primary" />
        <span>Loading Research Feasibility Scoring Engine...</span>
      </div>
    )
  }

  const solutions = rankedData?.ranked_solutions || []
  const recommended = rankedData?.recommended_solution
  const activeSolution = solutions.find((s) => s.id === selectedId) || solutions[0]

  if (solutions.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 bg-surface p-8 text-center shadow-subtle">
        <BarChart3 className="mx-auto h-10 w-10 text-primary/60" />
        <h2 className="mt-3 text-base font-semibold text-navy">No solutions scored yet</h2>
        <p className="mx-auto mt-1 max-w-md text-sm text-slate-600">
          Run Research Gap Detection and Solution Generation first to evaluate and rank solutions with the deterministic Feasibility Scoring Engine.
        </p>
        <button
          type="button"
          onClick={() => onNavigate('gaps')}
          className="mt-5 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-white hover:bg-indigo-600"
        >
          Go to Research Gaps
        </button>
      </div>
    )
  }

  const chartData = solutions.slice(0, 8).map((s, idx) => ({
    name: `#${idx + 1} ${s.title.slice(0, 18)}...`,
    score: s.feasibility?.final_score || 0,
  }))

  const livePreviewScore = draftRatings
    ? CRITERIA.reduce((acc, c) => acc + (c.weight * (draftRatings[c.key] || 1)) / 5, 0)
    : 0

  return (
    <div className="space-y-6">
      {/* Disclaimer */}
      <div className="flex items-start gap-2.5 rounded-xl border border-indigo-200 bg-indigo-50/70 px-4 py-3 text-xs text-indigo-950">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
        <span>{rankedData?.disclaimer}</span>
      </div>

      {/* Best Recommended Banner */}
      {recommended && recommended.feasibility && (
        <section className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-5 shadow-subtle">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-emerald-800">
                <Award className="h-4 w-4" />
                <span>Top Recommended Solution</span>
              </div>
              <h2 className="text-lg font-semibold text-navy">{recommended.title}</h2>
              <p className="text-xs text-slate-700">
                {recommended.feasibility.recommendation_reason}
              </p>
            </div>
            <div className="text-right">
              <p className="text-3xl font-bold text-emerald-700">
                {recommended.feasibility.final_score.toFixed(1)}
                <span className="text-sm font-normal text-slate-500"> / 100</span>
              </p>
              <span
                className={`mt-1 inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold ${categoryBadge(
                  recommended.feasibility.category
                )}`}
              >
                {recommended.feasibility.category}
              </span>
            </div>
          </div>
        </section>
      )}

      {/* Comparison Chart */}
      <section className="rounded-xl border border-slate-200 bg-surface p-5 shadow-subtle">
        <h3 className="text-sm font-semibold text-navy">Solution Feasibility Score Comparison</h3>
        <p className="mb-4 text-xs text-slate-500">
          Deterministic score out of 100 calculated via Σ(Weight × Rating) / 5
        </p>
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} margin={{ top: 8, right: 16, left: -16, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
              <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#64748B' }} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: '#64748B' }} />
              <Tooltip />
              <Bar dataKey="score" fill="#6366F1" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
          {error}
        </div>
      )}

      {/* Ranked List + Transparent Rating Editor */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <section className="space-y-2.5 lg:col-span-5">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Ranked Solutions ({solutions.length})
          </h3>
          {solutions.map((sol, idx) => {
            const f = sol.feasibility
            const isSelected = sol.id === activeSolution?.id
            return (
              <div
                key={sol.id}
                onClick={() => selectSolution(sol)}
                className={`cursor-pointer rounded-xl border p-4 transition ${
                  isSelected
                    ? 'border-primary bg-primary/5 ring-1 ring-primary'
                    : 'border-slate-200 bg-surface hover:border-slate-300'
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <span className="text-[11px] font-semibold text-primary">Rank #{idx + 1}</span>
                    <p className="truncate text-sm font-semibold text-navy">{sol.title}</p>
                    <p className="truncate text-[11px] text-slate-500">Gap: {sol.gap_title}</p>
                  </div>
                  {f && (
                    <div className="shrink-0 text-right">
                      <p className="text-base font-bold text-navy">{f.final_score.toFixed(1)}</p>
                      <span
                        className={`inline-block rounded-full px-2 py-0.5 text-[10px] font-semibold ${categoryBadge(
                          f.category
                        )}`}
                      >
                        {f.category}
                      </span>
                    </div>
                  )}
                </div>
              </div>
            )
          })}
        </section>

        <section className="rounded-xl border border-slate-200 bg-surface p-5 shadow-subtle lg:col-span-7">
          {activeSolution && activeSolution.feasibility && draftRatings && (
            <div className="space-y-5">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
                <div>
                  <div className="flex items-center gap-2 text-xs font-semibold text-primary">
                    <SlidersHorizontal className="h-3.5 w-3.5" />
                    <span>Transparent &amp; Editable Criterion Breakdown</span>
                  </div>
                  <h3 className="mt-1 text-base font-semibold text-navy">{activeSolution.title}</h3>
                </div>
                <div className="text-right">
                  <p className="text-xs text-slate-500">Preview Weighted Score</p>
                  <p className="text-2xl font-bold text-primary">{livePreviewScore.toFixed(2)} / 100</p>
                </div>
              </div>

              <div className="space-y-4">
                {CRITERIA.map((c) => {
                  const val = draftRatings[c.key] || 1
                  const contrib = ((c.weight * val) / 5).toFixed(2)
                  const explanation = activeSolution.feasibility.criterion_explanations?.[c.key]
                  return (
                    <div key={c.key} className="rounded-lg border border-slate-100 bg-canvas/60 p-3">
                      <div className="flex items-center justify-between text-xs">
                        <span className="font-semibold text-navy">
                          {c.label} <span className="text-slate-400">({c.weight}% weight)</span>
                        </span>
                        <span className="font-semibold text-primary">
                          {val} / 5 <span className="text-slate-400">(+{contrib} pts)</span>
                        </span>
                      </div>
                      <input
                        type="range"
                        min="1"
                        max="5"
                        step="0.5"
                        value={val}
                        onChange={(e) =>
                          setDraftRatings((prev) => ({
                            ...prev,
                            [c.key]: parseFloat(e.target.value),
                          }))
                        }
                        className="mt-2 w-full accent-primary"
                      />
                      {explanation && (
                        <p className="mt-1 text-[11px] text-slate-600">{explanation}</p>
                      )}
                    </div>
                  )
                })}
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="rounded-lg border border-emerald-200 bg-emerald-50/40 p-3 text-xs">
                  <p className="font-semibold text-emerald-900">Strengths</p>
                  <ul className="mt-1.5 list-disc pl-4 space-y-1 text-slate-700">
                    {(activeSolution.feasibility.strengths || []).map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>
                <div className="rounded-lg border border-amber-200 bg-amber-50/40 p-3 text-xs">
                  <p className="font-semibold text-amber-900">Weaknesses / Risks</p>
                  <ul className="mt-1.5 list-disc pl-4 space-y-1 text-slate-700">
                    {(activeSolution.feasibility.weaknesses || []).map((w, i) => (
                      <li key={i}>{w}</li>
                    ))}
                  </ul>
                </div>
              </div>

              {feedback && (
                <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
                  <CheckCircle2 className="h-4 w-4 shrink-0" />
                  <span>{feedback}</span>
                </div>
              )}

              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
                <button
                  type="button"
                  onClick={() => onNavigate('proposals')}
                  className="text-xs font-medium text-primary hover:underline"
                >
                  Generate Project Proposal for this Solution →
                </button>
                <button
                  type="button"
                  onClick={handleSaveRecalculation}
                  disabled={saving}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-xs font-medium text-white hover:bg-indigo-600 disabled:opacity-60"
                >
                  {saving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
                  <span>Save &amp; Recalculate Score</span>
                </button>
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  )
}
