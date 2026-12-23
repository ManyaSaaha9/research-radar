import { useCallback, useEffect, useState } from 'react'
import { Download, FileText, Loader2, Sparkles } from 'lucide-react'
import { api } from '../services/api'

export function ProjectProposalsPage({ onNavigate, onActivityCreated }) {
  const [gaps, setGaps] = useState([])
  const [solutions, setSolutions] = useState([])
  const [proposals, setProposals] = useState([])
  const [selectedGapId, setSelectedGapId] = useState('')
  const [selectedSolutionId, setSelectedSolutionId] = useState('')
  const [activeProposal, setActiveProposal] = useState(null)
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState(null)

  const loadData = useCallback(async () => {
    setLoading(true)
    try {
      const [gapList, solList, propList] = await Promise.all([
        api.listGaps(),
        api.listSolutions(),
        api.listProposals(),
      ])
      setGaps(gapList)
      setSolutions(solList)
      setProposals(propList)
      if (gapList.length > 0 && !selectedGapId) {
        const gId = gapList[0].id
        setSelectedGapId(String(gId))
        const matchingSol = solList.find((s) => s.gap_id === gId) || solList[0]
        if (matchingSol) setSelectedSolutionId(String(matchingSol.id))
      }
      if (propList.length > 0 && !activeProposal) {
        setActiveProposal(propList[0])
      }
    } catch (err) {
      setError(err.message || 'Failed to load proposals workspace.')
    } finally {
      setLoading(false)
    }
  }, [activeProposal, selectedGapId])

  useEffect(() => {
    loadData()
  }, [loadData])

  function handleGapChange(newGapId) {
    setSelectedGapId(newGapId)
    const firstSol = solutions.find((s) => s.gap_id === Number(newGapId))
    if (firstSol) setSelectedSolutionId(String(firstSol.id))
  }

  async function handleGenerateProposal(e) {
    e.preventDefault()
    if (!selectedGapId || !selectedSolutionId) {
      setError('Please select both a research gap and a solution.')
      return
    }
    setGenerating(true)
    setError(null)
    try {
      const created = await api.generateProposal({
        gap_id: Number(selectedGapId),
        solution_id: Number(selectedSolutionId),
      })
      setProposals((prev) => [created, ...prev])
      setActiveProposal(created)
      if (onActivityCreated) await onActivityCreated()
    } catch (err) {
      setError(err.message || 'Proposal generation failed.')
    } finally {
      setGenerating(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center rounded-xl border border-slate-200 bg-surface py-16 text-sm text-slate-600">
        <Loader2 className="mr-2 h-4 w-4 animate-spin text-primary" />
        <span>Loading Project Proposals...</span>
      </div>
    )
  }

  if (gaps.length === 0 || solutions.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 bg-surface p-8 text-center shadow-subtle">
        <FileText className="mx-auto h-10 w-10 text-primary/60" />
        <h2 className="mt-3 text-base font-semibold text-navy">Generate gaps and solutions first</h2>
        <p className="mx-auto mt-1 max-w-md text-sm text-slate-600">
          Project proposals combine a chosen research gap, a ranked solution, and references to your uploaded papers.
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

  const gapSolutions = solutions.filter((s) => s.gap_id === Number(selectedGapId))
  const dropdownSolutions = gapSolutions.length > 0 ? gapSolutions : solutions

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-slate-200 bg-surface p-5 shadow-subtle">
        <h2 className="text-base font-semibold text-navy">Generate Project Proposal</h2>
        <p className="mt-1 text-xs text-slate-500">
          Select a research gap and solution to produce a complete proposal ready for PDF export.
        </p>

        <form onSubmit={handleGenerateProposal} className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-12">
          <div className="md:col-span-5">
            <label className="block text-xs font-semibold text-slate-600">Research Gap</label>
            <select
              value={selectedGapId}
              onChange={(e) => handleGapChange(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-200 bg-canvas px-3 py-2 text-xs text-navy outline-none focus:border-primary"
            >
              {gaps.map((g) => (
                <option key={g.id} value={g.id}>
                  #{g.id}: {g.title}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-5">
            <label className="block text-xs font-semibold text-slate-600">Selected Solution</label>
            <select
              value={selectedSolutionId}
              onChange={(e) => setSelectedSolutionId(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-200 bg-canvas px-3 py-2 text-xs text-navy outline-none focus:border-primary"
            >
              {dropdownSolutions.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.title} {s.feasibility ? `(${s.feasibility.final_score.toFixed(1)}/100)` : ''}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-end md:col-span-2">
            <button
              type="submit"
              disabled={generating}
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-xs font-medium text-white hover:bg-indigo-600 disabled:opacity-60"
            >
              {generating ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
              <span>Generate</span>
            </button>
          </div>
        </form>

        {error && (
          <div className="mt-3 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">
            {error}
          </div>
        )}
      </section>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <aside className="space-y-2.5 lg:col-span-4">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Saved Proposals ({proposals.length})
          </h3>
          {proposals.length === 0 ? (
            <p className="rounded-xl border border-dashed border-slate-200 bg-surface p-4 text-xs text-slate-500">
              No proposals generated yet. Use the form above to create one.
            </p>
          ) : (
            proposals.map((p) => (
              <div
                key={p.id}
                onClick={() => setActiveProposal(p)}
                className={`cursor-pointer rounded-xl border p-4 transition ${
                  activeProposal?.id === p.id
                    ? 'border-primary bg-primary/5 ring-1 ring-primary'
                    : 'border-slate-200 bg-surface hover:border-slate-300'
                }`}
              >
                <p className="line-clamp-2 text-sm font-semibold text-navy">{p.project_title}</p>
                <p className="mt-1 text-[11px] text-slate-500">
                  {new Date(p.created_at).toLocaleDateString()} · {p.technology_stack.slice(0, 3).join(', ')}
                </p>
              </div>
            ))
          )}
        </aside>

        <section className="rounded-xl border border-slate-200 bg-surface p-6 shadow-subtle lg:col-span-8">
          {!activeProposal ? (
            <div className="flex flex-col items-center justify-center py-16 text-center text-sm text-slate-500">
              <FileText className="h-9 w-9 text-slate-300" />
              <p className="mt-2">Generate or select a proposal to preview and download as PDF.</p>
            </div>
          ) : (
            <div className="space-y-5">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
                <div>
                  <h3 className="text-lg font-semibold text-navy">{activeProposal.project_title}</h3>
                  {activeProposal.is_demo_mode && (
                    <span className="mt-1 inline-block rounded bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-800">
                      Demo Mode Proposal
                    </span>
                  )}
                </div>
                <a
                  href={api.getProposalPdfUrl(activeProposal.id)}
                  target="_blank"
                  rel="noreferrer"
                  download
                  className="inline-flex items-center gap-1.5 rounded-lg bg-navy px-4 py-2 text-xs font-medium text-white transition hover:bg-slate-800"
                >
                  <Download className="h-3.5 w-3.5" />
                  <span>Download PDF</span>
                </a>
              </div>

              <ProposalTextBlock label="Abstract" text={activeProposal.abstract} />
              <ProposalTextBlock label="Problem Statement" text={activeProposal.problem_statement} />
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <ProposalTextBlock label="Existing System" text={activeProposal.existing_system} />
                <ProposalTextBlock label="Existing Limitations" text={activeProposal.existing_limitations} />
              </div>
              <ProposalTextBlock label="Proposed System" text={activeProposal.proposed_system} />
              <ProposalListBlock label="Objectives" items={activeProposal.objectives} />
              <ProposalTextBlock label="Proposed Methodology" text={activeProposal.proposed_methodology} />
              <div className="rounded-lg border border-slate-100 p-3.5">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Technology Stack
                </p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {activeProposal.technology_stack.map((tech) => (
                    <span key={tech} className="rounded bg-primary/10 px-2.5 py-0.5 text-xs font-medium text-primary">
                      {tech}
                    </span>
                  ))}
                </div>
              </div>
              <ProposalListBlock label="Expected Outcomes" items={activeProposal.expected_outcomes} />
              <ProposalListBlock label="Implementation Roadmap" items={activeProposal.implementation_roadmap} />
              <ProposalTextBlock label="Future Scope" text={activeProposal.future_scope} />
              <ProposalListBlock label="References (Uploaded Papers)" items={activeProposal.references} />
            </div>
          )}
        </section>
      </div>
    </div>
  )
}

function ProposalTextBlock({ label, text }) {
  return (
    <div className="rounded-lg border border-slate-100 bg-canvas/60 p-3.5">
      <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</p>
      <p className="mt-1.5 whitespace-pre-line text-xs leading-relaxed text-slate-700">{text}</p>
    </div>
  )
}

function ProposalListBlock({ label, items }) {
  return (
    <div className="rounded-lg border border-slate-100 p-3.5">
      <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</p>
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
