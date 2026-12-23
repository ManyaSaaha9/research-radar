import {
  BarChart3,
  Compass,
  FileSearch,
  Files,
  FileText,
  GitCompare,
  LayoutDashboard,
  Lightbulb,
  MessageSquareText,
  Radar,
  Settings,
  UploadCloud,
  X,
} from 'lucide-react'

export const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'papers', label: 'My Research Papers', icon: Files },
  { id: 'upload', label: 'Upload Papers', icon: UploadCloud },
  { id: 'analysis', label: 'Paper Analysis', icon: FileSearch },
  { id: 'chat', label: 'Research Chat', icon: MessageSquareText },
  { id: 'comparison', label: 'Paper Comparison', icon: GitCompare },
  { id: 'gaps', label: 'Research Gaps', icon: Compass },
  { id: 'solutions', label: 'Solution Explorer', icon: Lightbulb },
  { id: 'feasibility', label: 'Feasibility Analysis', icon: BarChart3 },
  { id: 'proposals', label: 'Project Proposals', icon: FileText },
  { id: 'settings', label: 'Settings', icon: Settings },
]

export function Sidebar({ activePage, onNavigate, isOpen, onClose }) {
  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-30 bg-navy/40 backdrop-blur-sm lg:hidden"
          onClick={onClose}
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-navy text-slate-200 transition-transform duration-200 ease-out lg:static lg:translate-x-0 ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-800 px-5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary/20 text-lavender ring-1 ring-primary/40">
              <Radar className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-semibold tracking-tight text-white">Research Radar</p>
              <p className="text-[11px] text-slate-400">Spot the gaps</p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="rounded-md p-1 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden"
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon
            const isActive = activePage === item.id
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  onNavigate(item.id)
                  onClose()
                }}
                className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-primary text-white shadow-sm'
                    : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                }`}
              >
                <Icon className={`h-4 w-4 shrink-0 ${isActive ? 'text-white' : 'text-slate-400'}`} />
                <span className="truncate">{item.label}</span>
              </button>
            )
          })}
        </nav>

        <div className="border-t border-slate-800 p-4">
          <div className="rounded-lg bg-slate-800/60 p-3">
            <p className="text-xs font-medium text-slate-200">Agentic RAG Workspace</p>
            <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
              LangGraph Multi-Agent · Deterministic Feasibility Engine
            </p>
          </div>
        </div>
      </aside>
    </>
  )
}
