import { ArrowLeft, Layers } from 'lucide-react'

const MODULE_META = {
  papers: {
    phase: 'Phase 2',
    summary: 'Manage uploaded research PDFs, inspect extraction status, metadata, and delete files.',
    dependencies: ['PyMuPDF extraction pipeline', 'SQLite paper metadata table'],
  },
  upload: {
    phase: 'Phase 2',
    summary: 'Multi-PDF uploader with file type/size validation, page count preservation, and scanned-PDF detection.',
    dependencies: ['FastAPI multipart upload endpoint', 'PyMuPDF section parser'],
  },
  analysis: {
    phase: 'Phase 4',
    summary: 'Structured single-paper analysis reports covering objectives, methodologies, datasets, strengths, and limitations.',
    dependencies: ['Paper Analysis Agent', 'Configurable Gemini / Ollama provider'],
  },
  chat: {
    phase: 'Phase 3',
    summary: 'Citation-grounded Research Chatbot backed by Sentence Transformers embeddings and ChromaDB retrieval.',
    dependencies: ['ChromaDB vector store', 'Retrieval QA with page references'],
  },
  comparison: {
    phase: 'Phase 5',
    summary: 'Cross-paper comparison matrix and visualizations highlighting similarities, differences, and contradictions.',
    dependencies: ['Comparison Agent', 'Multi-paper structured extraction'],
  },
  gaps: {
    phase: 'Phases 6–7',
    summary: 'LangGraph multi-agent gap discovery separating author-explicit future work from inferred research gaps.',
    dependencies: ['Supervisor + Research Gap + Validation Agents', 'Evidence verification'],
  },
  solutions: {
    phase: 'Phase 8',
    summary: 'Generates at least three student-feasible candidate solutions per identified research gap.',
    dependencies: ['Solution Generation Agent', 'Gap-to-solution mapping'],
  },
  feasibility: {
    phase: 'Phase 9',
    summary: 'Deterministic weighted Research Feasibility Scoring Engine (Technical 25%, Dataset 20%, Time 20%, Cost 15%, Skills 10%, Impact 10%).',
    dependencies: ['Feasibility Agent criterion ratings', 'Deterministic Python scoring & editable weights/ratings'],
  },
  proposals: {
    phase: 'Phase 10',
    summary: 'Generates complete academic project proposals from a chosen gap and solution with PDF export.',
    dependencies: ['Proposal generator service', 'Downloadable PDF export'],
  },
}

export function ModuleWorkspacePage({ pageId, title, onNavigate }) {
  const info = MODULE_META[pageId] || {
    phase: 'Upcoming Phase',
    summary: 'This workspace module will be connected in the upcoming build phase.',
    dependencies: [],
  }

  return (
    <div className="max-w-3xl rounded-xl border border-slate-200 bg-surface p-6 shadow-subtle">
      <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-primary">
        <Layers className="h-4 w-4" />
        <span>Scheduled for {info.phase}</span>
      </div>
      <h2 className="mt-2 text-lg font-semibold text-navy">{title}</h2>
      <p className="mt-2 text-sm leading-relaxed text-slate-600">{info.summary}</p>

      {info.dependencies.length > 0 && (
        <div className="mt-5 rounded-lg border border-slate-100 bg-canvas p-4">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Module Building Blocks
          </p>
          <ul className="mt-2 space-y-1.5 text-sm text-slate-700">
            {info.dependencies.map((dep) => (
              <li key={dep} className="flex items-center gap-2">
                <span className="h-1.5 w-1.5 rounded-full bg-primary" />
                <span>{dep}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="mt-6 flex flex-wrap gap-3">
        <button
          type="button"
          onClick={() => onNavigate('dashboard')}
          className="inline-flex items-center gap-2 rounded-lg bg-navy px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800"
        >
          <ArrowLeft className="h-4 w-4" />
          <span>Back to Dashboard</span>
        </button>
        <button
          type="button"
          onClick={() => onNavigate('settings')}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-surface px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
        >
          <span>Check LLM & API Settings</span>
        </button>
      </div>
    </div>
  )
}
