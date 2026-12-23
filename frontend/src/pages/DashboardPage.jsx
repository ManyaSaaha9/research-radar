import {
  Activity,
  ArrowRight,
  Award,
  CheckCircle2,
  Compass,
  FileSearch,
  Files,
  Lightbulb,
  MessageSquareText,
  UploadCloud,
} from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { StatCard } from '../components/StatCard'

const STAGE_COLORS = ['#6366F1', '#4F46E5', '#818CF8', '#A5B4FC', '#10B981']

export function DashboardPage({ summary, health, loading, error, onNavigate }) {
  const metrics = summary?.metrics || {
    total_papers: 0,
    papers_analyzed: 0,
    research_gaps_discovered: 0,
    solutions_generated: 0,
    recommended_solutions: 0,
  }

  const pipelineData = summary?.pipeline_overview || []
  const feasibilityData = summary?.feasibility_distribution || []
  const recentActivity = summary?.recent_activity || []
  const topRecommended = summary?.top_recommended || []
  const hasPapers = Boolean(summary?.has_papers)

  const quickActions = [
    {
      label: 'Upload Papers',
      description: 'Upload and extract research PDFs',
      icon: UploadCloud,
      page: 'upload',
      primary: true,
    },
    {
      label: 'Analyze Papers',
      description: 'Generate structured paper reports',
      icon: FileSearch,
      page: 'analysis',
    },
    {
      label: 'Research Chat',
      description: 'Ask citation-backed questions',
      icon: MessageSquareText,
      page: 'chat',
    },
    {
      label: 'Discover Gaps',
      description: 'Detect gaps & feasibility scores',
      icon: Compass,
      page: 'gaps',
    },
  ]

  return (
    <div className="space-y-6">
      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      {health?.demo_mode_active && (
        <div className="flex flex-col justify-between gap-3 rounded-xl border border-indigo-200 bg-indigo-50/70 px-4 py-3 sm:flex-row sm:items-center">
          <div className="text-xs sm:text-sm text-indigo-950">
            <span className="font-semibold">Demo Mode Indicator:</span> No `GEMINI_API_KEY` is configured in the backend environment yet. You can configure Gemini or switch to local Ollama in Settings.
          </div>
          <button
            type="button"
            onClick={() => onNavigate('settings')}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-primary px-3 py-1.5 text-xs font-medium text-white transition hover:bg-indigo-600"
          >
            <span>Open Settings</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {/* KPI Cards */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <StatCard
          label="Total Papers"
          value={loading && !summary ? '—' : metrics.total_papers}
          helper="Uploaded PDFs"
          icon={Files}
        />
        <StatCard
          label="Papers Analyzed"
          value={loading && !summary ? '—' : metrics.papers_analyzed}
          helper="Structured reports"
          icon={FileSearch}
          accentClass="text-indigo-700 bg-indigo-100"
        />
        <StatCard
          label="Research Gaps"
          value={loading && !summary ? '—' : metrics.research_gaps_discovered}
          helper="Detected across papers"
          icon={Compass}
          accentClass="text-amber-700 bg-amber-100"
        />
        <StatCard
          label="Solutions Generated"
          value={loading && !summary ? '—' : metrics.solutions_generated}
          helper="Student-ready concepts"
          icon={Lightbulb}
          accentClass="text-sky-700 bg-sky-100"
        />
        <StatCard
          label="Recommended"
          value={loading && !summary ? '—' : metrics.recommended_solutions}
          helper="Top feasibility picks"
          icon={Award}
          accentClass="text-emerald-700 bg-emerald-100"
        />
      </section>

      {/* Empty State Banner when no papers uploaded */}
      {!loading && !hasPapers && (
        <section className="rounded-xl border border-dashed border-slate-300 bg-surface p-6 shadow-subtle">
          <div className="flex flex-col items-start justify-between gap-4 md:flex-row md:items-center">
            <div className="max-w-2xl">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary">
                Workspace Ready
              </span>
              <h2 className="mt-2.5 text-lg font-semibold text-navy">
                No research papers uploaded yet
              </h2>
              <p className="mt-1 text-sm leading-relaxed text-slate-600">
                Research Radar is connected to the FastAPI backend, ChromaDB vector store, and SQLite database. Upload research PDFs to populate paper analytics, RAG citations, detected research gaps, and feasibility rankings.
              </p>
            </div>
            <div className="flex flex-wrap gap-2.5">
              <button
                type="button"
                onClick={() => onNavigate('upload')}
                className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-white shadow-sm transition hover:bg-indigo-600"
              >
                <UploadCloud className="h-4 w-4" />
                <span>Go to Upload Papers</span>
              </button>
              <button
                type="button"
                onClick={() => onNavigate('settings')}
                className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-surface px-4 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
              >
                <span>Verify LLM Settings</span>
              </button>
            </div>
          </div>
        </section>
      )}

      {/* Quick Actions */}
      <section>
        <h2 className="mb-3 text-sm font-semibold text-navy">Quick Actions</h2>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {quickActions.map((action) => {
            const Icon = action.icon
            return (
              <button
                key={action.page}
                type="button"
                onClick={() => onNavigate(action.page)}
                className={`group flex items-center justify-between rounded-xl border p-4 text-left transition ${
                  action.primary
                    ? 'border-primary/30 bg-primary/5 hover:border-primary hover:bg-primary/10'
                    : 'border-slate-200 bg-surface hover:border-slate-300 hover:bg-slate-50/70'
                }`}
              >
                <div className="flex items-center gap-3">
                  <div
                    className={`flex h-9 w-9 items-center justify-center rounded-lg ${
                      action.primary ? 'bg-primary text-white' : 'bg-slate-100 text-slate-700'
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                  </div>
                  <div>
                    <p className="text-sm font-medium text-navy">{action.label}</p>
                    <p className="text-xs text-slate-500">{action.description}</p>
                  </div>
                </div>
                <ArrowRight className="h-4 w-4 text-slate-400 transition group-hover:translate-x-0.5 group-hover:text-primary" />
              </button>
            )
          })}
        </div>
      </section>

      {/* Charts Row */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200/80 bg-surface p-5 shadow-subtle">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-navy">Research Pipeline Overview</h3>
              <p className="text-xs text-slate-500">Item counts across analysis stages</p>
            </div>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={pipelineData} margin={{ top: 8, right: 12, left: -16, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis dataKey="stage" tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    borderRadius: '8px',
                    border: '1px solid #E2E8F0',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                  {pipelineData.map((_, idx) => (
                    <Cell key={idx} fill={STAGE_COLORS[idx % STAGE_COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200/80 bg-surface p-5 shadow-subtle">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-navy">Feasibility Score Distribution</h3>
              <p className="text-xs text-slate-500">Solutions grouped by deterministic scoring tier</p>
            </div>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={feasibilityData} margin={{ top: 8, right: 12, left: -16, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis dataKey="category" tick={{ fontSize: 11, fill: '#64748B' }} axisLine={false} tickLine={false} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    borderRadius: '8px',
                    border: '1px solid #E2E8F0',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="count" fill="#6366F1" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>

      {/* Bottom Row: Top Recommended & Recent Activity */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200/80 bg-surface p-5 shadow-subtle">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-navy">Recommended Solutions</h3>
              <p className="text-xs text-slate-500">Highest deterministic feasibility scores</p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('feasibility')}
              className="text-xs font-medium text-primary hover:underline"
            >
              View Scoring Engine
            </button>
          </div>

          {topRecommended.length === 0 ? (
            <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-slate-200 bg-canvas/60 px-4 py-8 text-center">
              <CheckCircle2 className="h-7 w-7 text-slate-300" />
              <p className="mt-2 text-sm font-medium text-slate-700">No scored solutions yet</p>
              <p className="mt-1 max-w-sm text-xs text-slate-500">
                Upload papers and run gap detection & solution generation to see ranked student project recommendations.
              </p>
            </div>
          ) : (
            <ul className="divide-y divide-slate-100">
              {topRecommended.map((item) => (
                <li key={item.id} className="flex items-center justify-between py-3">
                  <div className="min-w-0 pr-3">
                    <p className="truncate text-sm font-medium text-navy">{item.title}</p>
                    <p className="truncate text-xs text-slate-500">Gap: {item.gap_title}</p>
                  </div>
                  <div className="shrink-0 text-right">
                    <span className="inline-flex rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-800">
                      {item.final_score.toFixed(1)} / 100
                    </span>
                    <p className="mt-0.5 text-[11px] text-slate-500">{item.category}</p>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="rounded-xl border border-slate-200/80 bg-surface p-5 shadow-subtle">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-navy">Recent Research Activity</h3>
              <p className="text-xs text-slate-500">Latest pipeline and workspace events</p>
            </div>
            <Activity className="h-4 w-4 text-slate-400" />
          </div>

          {recentActivity.length === 0 ? (
            <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-slate-200 bg-canvas/60 px-4 py-8 text-center">
              <Activity className="h-7 w-7 text-slate-300" />
              <p className="mt-2 text-sm font-medium text-slate-700">No recent activity</p>
              <p className="mt-1 max-w-sm text-xs text-slate-500">
                Activity events appear here whenever you upload papers, change LLM settings, or run AI analysis.
              </p>
            </div>
          ) : (
            <ul className="space-y-3">
              {recentActivity.map((act) => (
                <li
                  key={act.id}
                  className="flex items-start justify-between gap-3 rounded-lg border border-slate-100 bg-canvas/50 px-3 py-2.5"
                >
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-navy">{act.title}</p>
                    {act.description && (
                      <p className="mt-0.5 text-xs text-slate-500">{act.description}</p>
                    )}
                  </div>
                  <span className="shrink-0 text-[11px] text-slate-400">
                    {new Date(act.created_at).toLocaleTimeString([], {
                      hour: '2-digit',
                      minute: '2-digit',
                    })}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>
    </div>
  )
}
