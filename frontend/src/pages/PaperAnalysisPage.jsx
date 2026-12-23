import { useCallback, useEffect, useState } from 'react'
import {
  AlertCircle,
  CheckCircle2,
  FileSearch,
  Loader2,
  Play,
  RefreshCw,
  UploadCloud,
} from 'lucide-react'
import { api } from '../services/api'

export function PaperAnalysisPage({ onNavigate, onActivityCreated }) {
  const [papers, setPapers] = useState([])
  const [analysesByPaper, setAnalysesByPaper] = useState({})
  const [selectedPaperId, setSelectedPaperId] = useState(null)
  const [loading, setLoading] = useState(true)
  const [runningId, setRunningId] = useState(null)
  const [runningAll, setRunningAll] = useState(false)
  const [error, setError] = useState(null)

  const loadData = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [paperList, analysisList] = await Promise.all([
        api.listPapers(),
        api.listAnalyses(),
      ])
      const textPapers = paperList.filter((p) => !p.is_scanned)
      setPapers(textPapers)
      const map = {}
      analysisList.forEach((a) => {
        map[a.paper_id] = a
      })
      setAnalysesByPaper(map)
      if (textPapers.length > 0 && !selectedPaperId) {
        setSelectedPaperId(textPapers[0].id)
      }
    } catch (err) {
      setError(err.message || 'Failed to load paper analyses.')
    } finally {
      setLoading(false)
    }
  }, [selectedPaperId])

  useEffect(() => {
    loadData()
  }, [loadData])

  async function handleAnalyzeOne(paperId, forceRefresh = false) {
    setRunningId(paperId)
    setError(null)
    try {
      const report = await api.analyzePaper(paperId, forceRefresh)
      setAnalysesByPaper((prev) => ({ ...prev, [paperId]: report }))
      setSelectedPaperId(paperId)
      if (onActivityCreated) await onActivityCreated()
    } catch (err) {
      setError(err.message || 'Paper analysis failed.')
    } finally {
      setRunningId(null)
    }
  }

  async function handleAnalyzeAll() {
    setRunningAll(true)
    setError(null)
    try {
      const res = await api.analyzeAllPapers(false)
      const map = {}
      res.reports.forEach((r) => {
        map[r.paper_id] = r
      })
      setAnalysesByPaper((prev) => ({ ...prev, ...map }))
      if (onActivityCreated) await onActivityCreated()
    } catch (err) {
      setError(err.message || 'Batch analysis failed.')
    } finally {
      setRunningAll(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center rounded-xl border border-slate-200 bg-surface py-16 text-sm text-slate-600">
        <Loader2 className="mr-2 h-4 w-4 animate-spin text-primary" />
        <span>Loading paper analysis workspace...</span>
      </div>
    )
  }

  if (papers.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 bg-surface p-8 text-center shadow-subtle">
        <FileSearch className="mx-auto h-10 w-10 text-primary/70" />
        <h2 className="mt-3 text-base font-semibold text-navy">No text-selectable papers to analyze</h2>
        <p className="mx-auto mt-1 max-w-md text-sm text-slate-600">
          Upload research paper PDFs first to generate structured reports of objectives, methodologies, datasets, strengths, and limitations.
        </p>
        <button
          type="button"
          onClick={() => onNavigate('upload')}
          className="mt-5 inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-white transition hover:bg-indigo-600"
        >
          <UploadCloud className="h-4 w-4" />
          <span>Upload Papers</span>
        </button>
      </div>
    )
  }

  const activePaper = papers.find((p) => p.id === selectedPaperId) || papers[0]
  const activeReport = analysesByPaper[activePaper?.id]

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-surface p-4 shadow-subtle">
        <div>
          <h2 className="text-sm font-semibold text-navy">Structured Paper Analysis</h2>
          <p className="text-xs text-slate-500">
            Paper Analysis Agent extracts objectives, methodologies, datasets, strengths, limitations, and future directions.
          </p>
        </div>
        <button
          type="button"
          onClick={handleAnalyzeAll}
          disabled={runningAll}
          className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-xs font-medium text-white transition hover:bg-indigo-600 disabled:opacity-60"
        >
          {runningAll ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
          <span>{runningAll ? 'Analyzing All...' : `Analyze All Papers (${papers.length})`}</span>
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Paper Selector */}
        <aside className="space-y-2.5 lg:col-span-4">
          {papers.map((paper) => {
            const report = analysesByPaper[paper.id]
            const isSelected = paper.id === activePaper?.id
            return (
              <div
                key={paper.id}
                onClick={() => setSelectedPaperId(paper.id)}
                className={`cursor-pointer rounded-xl border p-4 transition ${
                  isSelected
                    ? 'border-primary bg-primary/5 ring-1 ring-primary'
                    : 'border-slate-200 bg-surface hover:border-slate-300'
                }`}
              >
                <p className="line-clamp-2 text-sm font-semibold text-navy">
                  {paper.title || paper.filename}
                </p>
                <div className="mt-2 flex items-center justify-between gap-2">
                  {report ? (
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-medium text-emerald-800">
                      <CheckCircle2 className="h-3 w-3" />
                      Analyzed {report.is_demo_mode ? '(Demo)' : ''}
                    </span>
                  ) : (
                    <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600">
                      Pending Analysis
                    </span>
                  )}

                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation()
                      handleAnalyzeOne(paper.id, Boolean(report))
                    }}
                    disabled={runningId === paper.id}
                    className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:border-primary hover:text-primary"
                  >
                    {runningId === paper.id ? (
                      <Loader2 className="h-3 w-3 animate-spin" />
                    ) : (
                      <RefreshCw className="h-3 w-3" />
                    )}
                    <span>{report ? 'Re-run' : 'Analyze'}</span>
                  </button>
                </div>
              </div>
            )
          })}
        </aside>

        {/* Report Viewer */}
        <section className="rounded-xl border border-slate-200 bg-surface p-6 shadow-subtle lg:col-span-8">
          {!activeReport ? (
            <div className="flex flex-col items-center justify-center py-16 text-center">
              <FileSearch className="h-9 w-9 text-slate-300" />
              <p className="mt-3 text-sm font-semibold text-navy">
                {activePaper.title || activePaper.filename}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Click &quot;Analyze&quot; to generate the structured research report for this paper.
              </p>
              <button
                type="button"
                onClick={() => handleAnalyzeOne(activePaper.id, false)}
                disabled={runningId === activePaper.id}
                className="mt-4 inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-xs font-medium text-white hover:bg-indigo-600"
              >
                {runningId === activePaper.id ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Play className="h-3.5 w-3.5" />
                )}
                <span>Generate Analysis Report</span>
              </button>
            </div>
          ) : (
            <div className="space-y-5">
              <div className="flex flex-wrap items-start justify-between gap-2 border-b border-slate-100 pb-4">
                <div>
                  <h3 className="text-base font-semibold text-navy">{activeReport.paper_title}</h3>
                  <p className="text-xs text-slate-500">{activeReport.filename}</p>
                </div>
                {activeReport.is_demo_mode && (
                  <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-semibold text-amber-800">
                    Demo Mode (Extracted Sections)
                  </span>
                )}
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div className="rounded-lg border border-slate-100 bg-canvas/60 p-3.5">
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Research Objective
                  </p>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-700">
                    {activeReport.research_objective}
                  </p>
                </div>
                <div className="rounded-lg border border-slate-100 bg-canvas/60 p-3.5">
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Problem Addressed
                  </p>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-700">
                    {activeReport.problem_addressed}
                  </p>
                </div>
              </div>

              <div className="rounded-lg border border-slate-100 bg-canvas/60 p-3.5">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Research Methodology
                </p>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-700">
                  {activeReport.research_methodology}
                </p>
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div className="rounded-lg border border-slate-100 p-3.5">
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Technologies Used
                  </p>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {activeReport.technologies_used.map((tech) => (
                      <span
                        key={tech}
                        className="rounded-md bg-primary/10 px-2 py-0.5 text-[11px] font-medium text-primary"
                      >
                        {tech}
                      </span>
                    ))}
                  </div>
                </div>
                <div className="rounded-lg border border-slate-100 p-3.5">
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Dataset Used
                  </p>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-700">
                    {activeReport.dataset_used}
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <ReportListCard title="Key Findings" items={activeReport.key_findings} />
                <ReportListCard title="Strengths" items={activeReport.strengths} tone="emerald" />
                <ReportListCard title="Limitations" items={activeReport.limitations} tone="amber" />
                <ReportListCard
                  title="Future Research Directions"
                  items={activeReport.future_research_directions}
                  tone="indigo"
                />
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  )
}

function ReportListCard({ title, items, tone = 'slate' }) {
  const borderColors = {
    slate: 'border-slate-200',
    emerald: 'border-emerald-200 bg-emerald-50/30',
    amber: 'border-amber-200 bg-amber-50/30',
    indigo: 'border-indigo-200 bg-indigo-50/30',
  }
  return (
    <div className={`rounded-lg border p-3.5 ${borderColors[tone] || borderColors.slate}`}>
      <p className="text-xs font-semibold uppercase tracking-wide text-navy">{title}</p>
      <ul className="mt-2 space-y-1.5 text-xs leading-relaxed text-slate-700">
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
