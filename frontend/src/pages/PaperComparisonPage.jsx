import { useCallback, useEffect, useState } from 'react'
import { AlertCircle, GitCompare, Loader2, UploadCloud } from 'lucide-react'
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

export function PaperComparisonPage({ onNavigate, onActivityCreated }) {
  const [papers, setPapers] = useState([])
  const [selectedIds, setSelectedIds] = useState([])
  const [matrix, setMatrix] = useState(null)
  const [loading, setLoading] = useState(true)
  const [comparing, setComparing] = useState(false)
  const [error, setError] = useState(null)

  const loadPapers = useCallback(async () => {
    setLoading(true)
    try {
      const list = await api.listPapers()
      const valid = list.filter((p) => !p.is_scanned)
      setPapers(valid)
      setSelectedIds(valid.map((p) => p.id))
    } catch (err) {
      setError(err.message || 'Failed to load papers.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadPapers()
  }, [loadPapers])

  function toggleId(id) {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    )
  }

  async function handleCompare() {
    if (selectedIds.length < 2) {
      setError('Select at least 2 papers to compare.')
      return
    }
    setComparing(true)
    setError(null)
    try {
      const res = await api.comparePapers(selectedIds)
      setMatrix(res)
      if (onActivityCreated) await onActivityCreated()
    } catch (err) {
      setError(err.message || 'Cross-paper comparison failed.')
    } finally {
      setComparing(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center rounded-xl border border-slate-200 bg-surface py-16 text-sm text-slate-600">
        <Loader2 className="mr-2 h-4 w-4 animate-spin text-primary" />
        <span>Loading papers for comparison...</span>
      </div>
    )
  }

  if (papers.length < 2) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 bg-surface p-8 text-center shadow-subtle">
        <GitCompare className="mx-auto h-10 w-10 text-primary/70" />
        <h2 className="mt-3 text-base font-semibold text-navy">Upload at least 2 papers to compare</h2>
        <p className="mx-auto mt-1 max-w-md text-sm text-slate-600">
          Cross-paper comparison evaluates methodologies, algorithms, datasets, limitations, and contradictory findings across multiple studies.
        </p>
        <button
          type="button"
          onClick={() => onNavigate('upload')}
          className="mt-5 inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-white transition hover:bg-indigo-600"
        >
          <UploadCloud className="h-4 w-4" />
          <span>Upload More Papers</span>
        </button>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-slate-200 bg-surface p-5 shadow-subtle">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold text-navy">Select Papers to Compare</h2>
            <p className="text-xs text-slate-500">
              Choose 2 or more papers for structured comparison and cross-study synthesis.
            </p>
          </div>
          <button
            type="button"
            onClick={handleCompare}
            disabled={comparing || selectedIds.length < 2}
            className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-xs font-medium text-white transition hover:bg-indigo-600 disabled:opacity-60"
          >
            {comparing ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <GitCompare className="h-3.5 w-3.5" />}
            <span>{comparing ? 'Comparing...' : `Compare Selected (${selectedIds.length})`}</span>
          </button>
        </div>

        <div className="mt-4 flex flex-wrap gap-2.5">
          {papers.map((p) => {
            const active = selectedIds.includes(p.id)
            return (
              <button
                key={p.id}
                type="button"
                onClick={() => toggleId(p.id)}
                className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                  active
                    ? 'border-primary bg-primary/10 text-primary'
                    : 'border-slate-200 bg-canvas text-slate-600 hover:border-slate-300'
                }`}
              >
                {p.title || p.filename}
              </button>
            )
          })}
        </div>

        {error && (
          <div className="mt-4 flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}
      </section>

      {matrix && (
        <>
          <section className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <InsightCard title="Similarities" items={matrix.similarities} accent="emerald" />
            <InsightCard title="Key Differences" items={matrix.differences} accent="indigo" />
            <InsightCard title="Repeated Limitations" items={matrix.repeated_limitations} accent="amber" />
            <InsightCard
              title="Contradictory Findings & Open Areas"
              items={[...matrix.contradictory_findings, ...matrix.further_investigation_areas]}
              accent="slate"
            />
          </section>

          {matrix.technology_overlap_chart?.length > 0 && (
            <section className="rounded-xl border border-slate-200 bg-surface p-5 shadow-subtle">
              <h3 className="text-sm font-semibold text-navy">Technology &amp; Algorithm Frequency</h3>
              <p className="mb-4 text-xs text-slate-500">
                Number of compared papers mentioning each technique
              </p>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={matrix.technology_overlap_chart} margin={{ top: 8, right: 16, left: -16, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                    <XAxis dataKey="technology" tick={{ fontSize: 11, fill: '#64748B' }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#64748B' }} />
                    <Tooltip />
                    <Bar dataKey="paper_count" fill="#6366F1" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>
          )}

          <section className="overflow-hidden rounded-xl border border-slate-200 bg-surface shadow-subtle">
            <div className="border-b border-slate-100 px-5 py-3.5">
              <h3 className="text-sm font-semibold text-navy">Structured Comparison Matrix</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                <thead className="bg-canvas text-slate-500">
                  <tr>
                    <th className="px-4 py-3 font-semibold">Paper</th>
                    <th className="px-4 py-3 font-semibold">Problem &amp; Objectives</th>
                    <th className="px-4 py-3 font-semibold">Methodology &amp; Algorithms</th>
                    <th className="px-4 py-3 font-semibold">Datasets &amp; Results</th>
                    <th className="px-4 py-3 font-semibold">Limitations &amp; Future Work</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {matrix.papers.map((row) => (
                    <tr key={row.paper_id} className="align-top">
                      <td className="px-4 py-3 font-semibold text-navy min-w-[180px]">
                        {row.paper_title}
                      </td>
                      <td className="px-4 py-3 text-slate-700 min-w-[220px]">
                        <p className="font-medium text-navy">Problem:</p>
                        <p className="mb-2">{row.research_problem}</p>
                        <p className="font-medium text-navy">Objective:</p>
                        <p>{row.objectives}</p>
                      </td>
                      <td className="px-4 py-3 text-slate-700 min-w-[220px]">
                        <p className="mb-2">{row.methodologies}</p>
                        <div className="flex flex-wrap gap-1">
                          {row.algorithms.map((alg) => (
                            <span key={alg} className="rounded bg-primary/10 px-1.5 py-0.5 text-[10px] font-medium text-primary">
                              {alg}
                            </span>
                          ))}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-slate-700 min-w-[200px]">
                        <p className="font-medium text-navy">Datasets:</p>
                        <p className="mb-2">{row.datasets}</p>
                        <p className="font-medium text-navy">Results:</p>
                        <p>{row.results}</p>
                      </td>
                      <td className="px-4 py-3 text-slate-700 min-w-[220px]">
                        <p className="font-medium text-navy">Limitations:</p>
                        <ul className="mb-2 list-disc pl-4 space-y-1">
                          {row.limitations.map((l, i) => (
                            <li key={i}>{l}</li>
                          ))}
                        </ul>
                        <p className="font-medium text-navy">Future:</p>
                        <ul className="list-disc pl-4 space-y-1">
                          {row.future_directions.map((f, i) => (
                            <li key={i}>{f}</li>
                          ))}
                        </ul>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </div>
  )
}

function InsightCard({ title, items, accent }) {
  const styles = {
    emerald: 'border-emerald-200 bg-emerald-50/40',
    indigo: 'border-indigo-200 bg-indigo-50/40',
    amber: 'border-amber-200 bg-amber-50/40',
    slate: 'border-slate-200 bg-surface',
  }
  return (
    <div className={`rounded-xl border p-4 shadow-subtle ${styles[accent] || styles.slate}`}>
      <h3 className="text-xs font-semibold uppercase tracking-wide text-navy">{title}</h3>
      <ul className="mt-2.5 space-y-1.5 text-xs leading-relaxed text-slate-700">
        {(items || []).map((item, idx) => (
          <li key={idx} className="flex items-start gap-2">
            <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-primary" />
            <span>{item}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}
