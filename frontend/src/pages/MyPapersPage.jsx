import { useCallback, useEffect, useState } from 'react'
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  FileText,
  Loader2,
  Search,
  Trash2,
  UploadCloud,
} from 'lucide-react'
import { api } from '../services/api'

const SECTION_LABELS = [
  { key: 'introduction', label: 'Introduction' },
  { key: 'methodology', label: 'Methodology' },
  { key: 'results', label: 'Results' },
  { key: 'limitations', label: 'Limitations' },
  { key: 'conclusion', label: 'Conclusion' },
  { key: 'future_work', label: 'Future Work' },
]

function formatBytes(bytes) {
  if (!bytes) return '0 B'
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export function MyPapersPage({ onNavigate, onPapersChanged }) {
  const [papers, setPapers] = useState([])
  const [selectedId, setSelectedId] = useState(null)
  const [paperDetail, setPaperDetail] = useState(null)
  const [loadingList, setLoadingList] = useState(true)
  const [loadingDetail, setLoadingDetail] = useState(false)
  const [deletingId, setDeletingId] = useState(null)
  const [query, setQuery] = useState('')
  const [activeTab, setActiveTab] = useState('sections')
  const [error, setError] = useState(null)

  const loadPapers = useCallback(async () => {
    setLoadingList(true)
    setError(null)
    try {
      const list = await api.listPapers()
      setPapers(list)
      if (list.length > 0 && !selectedId) {
        setSelectedId(list[0].id)
      } else if (list.length === 0) {
        setSelectedId(null)
        setPaperDetail(null)
      }
    } catch (err) {
      setError(err.message || 'Failed to load uploaded papers.')
    } finally {
      setLoadingList(false)
    }
  }, [selectedId])

  useEffect(() => {
    loadPapers()
  }, [loadPapers])

  useEffect(() => {
    if (!selectedId) {
      setPaperDetail(null)
      return
    }
    let cancelled = false
    async function fetchDetail() {
      setLoadingDetail(true)
      try {
        const detail = await api.getPaperDetail(selectedId)
        if (!cancelled) setPaperDetail(detail)
      } catch (err) {
        if (!cancelled) setError(err.message || 'Failed to load paper details.')
      } finally {
        if (!cancelled) setLoadingDetail(false)
      }
    }
    fetchDetail()
    return () => {
      cancelled = true
    }
  }, [selectedId])

  async function handleDelete(paperId, e) {
    e.stopPropagation()
    setDeletingId(paperId)
    setError(null)
    try {
      await api.deletePaper(paperId)
      const remaining = papers.filter((p) => p.id !== paperId)
      setPapers(remaining)
      if (selectedId === paperId) {
        setSelectedId(remaining.length > 0 ? remaining[0].id : null)
      }
      if (onPapersChanged) {
        await onPapersChanged()
      }
    } catch (err) {
      setError(err.message || 'Failed to delete paper.')
    } finally {
      setDeletingId(null)
    }
  }

  const filtered = papers.filter((p) => {
    const q = query.trim().toLowerCase()
    if (!q) return true
    return (
      p.filename.toLowerCase().includes(q) ||
      (p.title || '').toLowerCase().includes(q) ||
      (p.authors || []).some((a) => a.toLowerCase().includes(q))
    )
  })

  if (loadingList) {
    return (
      <div className="flex items-center justify-center rounded-xl border border-slate-200 bg-surface py-16 text-sm text-slate-600">
        <Loader2 className="mr-2 h-4 w-4 animate-spin text-primary" />
        <span>Loading your research papers...</span>
      </div>
    )
  }

  if (papers.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 bg-surface p-8 text-center shadow-subtle">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-primary/10 text-primary">
          <FileText className="h-6 w-6" />
        </div>
        <h2 className="mt-3 text-base font-semibold text-navy">No papers in your library</h2>
        <p className="mx-auto mt-1 max-w-md text-sm text-slate-600">
          Upload one or more research PDFs to extract metadata, sections, and page-level text.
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

  return (
    <div className="space-y-4">
      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left List */}
        <section className="space-y-3 lg:col-span-5">
          <div className="flex items-center gap-2">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Filter by title, author, or filename..."
                className="w-full rounded-lg border border-slate-200 bg-surface py-2 pl-9 pr-3 text-sm text-navy outline-none focus:border-primary focus:ring-2 focus:ring-primary/20"
              />
            </div>
            <button
              type="button"
              onClick={() => onNavigate('upload')}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-primary px-3 py-2 text-xs font-medium text-white transition hover:bg-indigo-600"
            >
              <UploadCloud className="h-3.5 w-3.5" />
              <span>Upload</span>
            </button>
          </div>

          <div className="space-y-2.5">
            {filtered.map((paper) => {
              const selected = paper.id === selectedId
              return (
                <div
                  key={paper.id}
                  onClick={() => setSelectedId(paper.id)}
                  className={`cursor-pointer rounded-xl border p-4 transition ${
                    selected
                      ? 'border-primary bg-primary/5 ring-1 ring-primary'
                      : 'border-slate-200 bg-surface hover:border-slate-300'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <p className="truncate text-sm font-semibold text-navy">
                        {paper.title || paper.filename}
                      </p>
                      <p className="mt-0.5 truncate text-xs text-slate-500">{paper.filename}</p>
                    </div>
                    <button
                      type="button"
                      onClick={(e) => handleDelete(paper.id, e)}
                      disabled={deletingId === paper.id}
                      className="rounded-md p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600 disabled:opacity-50"
                      aria-label={`Delete ${paper.filename}`}
                    >
                      {deletingId === paper.id ? (
                        <Loader2 className="h-4 w-4 animate-spin" />
                      ) : (
                        <Trash2 className="h-4 w-4" />
                      )}
                    </button>
                  </div>

                  <div className="mt-3 flex flex-wrap items-center gap-2 text-[11px]">
                    <span className="rounded-full bg-slate-100 px-2 py-0.5 font-medium text-slate-700">
                      {paper.page_count} pages · {formatBytes(paper.file_size_bytes)}
                    </span>
                    <span className="rounded-full bg-indigo-50 px-2 py-0.5 font-medium text-indigo-700">
                      {paper.upload_status}
                    </span>
                    {paper.is_scanned ? (
                      <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 font-medium text-amber-800">
                        <AlertTriangle className="h-3 w-3" />
                        Scanned (No OCR)
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 font-medium text-emerald-800">
                        <CheckCircle2 className="h-3 w-3" />
                        {paper.processing_status}
                      </span>
                    )}
                  </div>
                </div>
              )
            })}
          </div>
        </section>

        {/* Right Detail Inspector */}
        <section className="rounded-xl border border-slate-200 bg-surface p-5 shadow-subtle lg:col-span-7">
          {loadingDetail ? (
            <div className="flex items-center justify-center py-16 text-sm text-slate-500">
              <Loader2 className="mr-2 h-4 w-4 animate-spin text-primary" />
              <span>Loading extracted content...</span>
            </div>
          ) : !paperDetail ? (
            <div className="flex flex-col items-center justify-center py-16 text-center text-sm text-slate-500">
              <BookOpen className="h-8 w-8 text-slate-300" />
              <p className="mt-2">Select a paper on the left to inspect extracted metadata and sections.</p>
            </div>
          ) : (
            <div className="space-y-5">
              <div>
                <h2 className="text-lg font-semibold text-navy">
                  {paperDetail.title || paperDetail.filename}
                </h2>
                <p className="mt-1 text-xs text-slate-500">
                  Source file: <span className="font-medium">{paperDetail.filename}</span> ·{' '}
                  {paperDetail.page_count} pages
                </p>

                {paperDetail.authors?.length > 0 && (
                  <p className="mt-2 text-xs text-slate-700">
                    <span className="font-semibold text-slate-500">Authors:</span>{' '}
                    {paperDetail.authors.join(', ')}
                  </p>
                )}

                {paperDetail.keywords?.length > 0 && (
                  <div className="mt-2.5 flex flex-wrap gap-1.5">
                    {paperDetail.keywords.map((kw) => (
                      <span
                        key={kw}
                        className="rounded-md bg-primary/10 px-2 py-0.5 text-[11px] font-medium text-primary"
                      >
                        {kw}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              {paperDetail.is_scanned && (
                <div className="flex items-start gap-2.5 rounded-lg border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-900">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                  <div>
                    <p className="font-semibold">Scanned PDF Detected</p>
                    <p className="mt-0.5">{paperDetail.status_message}</p>
                  </div>
                </div>
              )}

              {paperDetail.abstract && (
                <div className="rounded-lg border border-slate-100 bg-canvas/70 p-4">
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Abstract
                  </p>
                  <p className="mt-1.5 whitespace-pre-line text-xs leading-relaxed text-slate-700">
                    {paperDetail.abstract}
                  </p>
                </div>
              )}

              <div className="flex items-center gap-2 border-b border-slate-200 pb-2">
                <button
                  type="button"
                  onClick={() => setActiveTab('sections')}
                  className={`rounded-md px-3 py-1.5 text-xs font-medium transition ${
                    activeTab === 'sections'
                      ? 'bg-primary text-white'
                      : 'text-slate-600 hover:bg-slate-100'
                  }`}
                >
                  Extracted Sections
                </button>
                <button
                  type="button"
                  onClick={() => setActiveTab('pages')}
                  className={`rounded-md px-3 py-1.5 text-xs font-medium transition ${
                    activeTab === 'pages'
                      ? 'bg-primary text-white'
                      : 'text-slate-600 hover:bg-slate-100'
                  }`}
                >
                  Page-by-Page Text ({paperDetail.raw_page_texts?.length || 0})
                </button>
              </div>

              {activeTab === 'sections' ? (
                <div className="space-y-3">
                  {SECTION_LABELS.map(({ key, label }) => {
                    const content = paperDetail.sections?.[key]
                    const pagesRef = paperDetail.section_pages?.[key] || []
                    return (
                      <div key={key} className="rounded-lg border border-slate-200/80 p-3.5">
                        <div className="flex items-center justify-between gap-2">
                          <h3 className="text-xs font-semibold uppercase tracking-wide text-navy">
                            {label}
                          </h3>
                          {pagesRef.length > 0 && (
                            <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600">
                              Pages: {pagesRef.join(', ')}
                            </span>
                          )}
                        </div>
                        {content ? (
                          <p className="mt-2 max-h-48 overflow-y-auto whitespace-pre-line text-xs leading-relaxed text-slate-700">
                            {content}
                          </p>
                        ) : (
                          <p className="mt-1.5 text-xs italic text-slate-400">
                            Not explicitly detected as a standalone heading in this PDF.
                          </p>
                        )}
                      </div>
                    )
                  })}
                </div>
              ) : (
                <div className="max-h-[460px] space-y-3 overflow-y-auto pr-1">
                  {(paperDetail.raw_page_texts || []).map((page) => (
                    <div key={page.page_number} className="rounded-lg border border-slate-200/80 p-3.5">
                      <p className="text-xs font-semibold text-primary">Page {page.page_number}</p>
                      <p className="mt-1.5 whitespace-pre-line text-xs leading-relaxed text-slate-700">
                        {page.text || '(No selectable text on this page)'}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </section>
      </div>
    </div>
  )
}
