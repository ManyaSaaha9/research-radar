import { useCallback, useEffect, useState } from 'react'
import {
  AlertCircle,
  BookOpenCheck,
  Loader2,
  MessageSquarePlus,
  Send,
  Sparkles,
  Trash2,
  UploadCloud,
} from 'lucide-react'
import { api } from '../services/api'

const SUGGESTED_QUESTIONS = [
  'What is the main objective of these papers?',
  'Which methodologies are being used?',
  'What are the common limitations?',
  'Which papers use similar approaches?',
  'What datasets are used?',
  'What problems remain unresolved?',
  'What future research directions are mentioned?',
]

export function ResearchChatPage({ onNavigate, onActivityCreated }) {
  const [papers, setPapers] = useState([])
  const [selectedPaperIds, setSelectedPaperIds] = useState([])
  const [conversations, setConversations] = useState([])
  const [activeConvId, setActiveConvId] = useState(null)
  const [messages, setMessages] = useState([])
  const [question, setQuestion] = useState('')
  const [loadingInit, setLoadingInit] = useState(true)
  const [sending, setSending] = useState(false)
  const [error, setError] = useState(null)

  const loadInitial = useCallback(async () => {
    setLoadingInit(true)
    setError(null)
    try {
      const [paperList, convList] = await Promise.all([
        api.listPapers(),
        api.listConversations(),
      ])
      setPapers(paperList)
      setConversations(convList)
      if (convList.length > 0) {
        const detail = await api.getConversation(convList[0].id)
        setActiveConvId(detail.id)
        setMessages(detail.messages)
      }
    } catch (err) {
      setError(err.message || 'Failed to load research chat workspace.')
    } finally {
      setLoadingInit(false)
    }
  }, [])

  useEffect(() => {
    loadInitial()
  }, [loadInitial])

  async function selectConversation(convId) {
    setError(null)
    try {
      const detail = await api.getConversation(convId)
      setActiveConvId(detail.id)
      setMessages(detail.messages)
    } catch (err) {
      setError(err.message || 'Failed to load conversation history.')
    }
  }

  function startNewThread() {
    setActiveConvId(null)
    setMessages([])
    setError(null)
  }

  async function handleDeleteConversation(convId, e) {
    e.stopPropagation()
    try {
      await api.deleteConversation(convId)
      const remaining = conversations.filter((c) => c.id !== convId)
      setConversations(remaining)
      if (activeConvId === convId) {
        if (remaining.length > 0) {
          await selectConversation(remaining[0].id)
        } else {
          startNewThread()
        }
      }
    } catch (err) {
      setError(err.message || 'Could not delete conversation.')
    }
  }

  function togglePaperScope(paperId) {
    setSelectedPaperIds((prev) =>
      prev.includes(paperId) ? prev.filter((id) => id !== paperId) : [...prev, paperId]
    )
  }

  async function submitQuestion(textToAsk) {
    const trimmed = (textToAsk ?? question).trim()
    if (trimmed.length < 2 || sending) return

    setSending(true)
    setError(null)

    const optimisticUser = {
      id: `temp-${Date.now()}`,
      role: 'user',
      content: trimmed,
      citations: [],
    }
    setMessages((prev) => [...prev, optimisticUser])
    if (!textToAsk) setQuestion('')

    try {
      const res = await api.askResearchChat({
        question: trimmed,
        conversation_id: activeConvId,
        paper_ids: selectedPaperIds.length > 0 ? selectedPaperIds : null,
        top_k: 5,
      })

      setActiveConvId(res.conversation_id)
      setMessages((prev) => [
        ...prev.filter((m) => m.id !== optimisticUser.id),
        {
          id: `user-${Date.now()}`,
          role: 'user',
          content: trimmed,
          citations: [],
        },
        res.assistant_message,
      ])

      const updatedConvs = await api.listConversations()
      setConversations(updatedConvs)
      if (onActivityCreated) {
        await onActivityCreated()
      }
    } catch (err) {
      setMessages((prev) => prev.filter((m) => m.id !== optimisticUser.id))
      setError(err.message || 'Failed to generate answer.')
    } finally {
      setSending(false)
    }
  }

  if (loadingInit) {
    return (
      <div className="flex items-center justify-center rounded-xl border border-slate-200 bg-surface py-16 text-sm text-slate-600">
        <Loader2 className="mr-2 h-4 w-4 animate-spin text-primary" />
        <span>Loading Research Chat...</span>
      </div>
    )
  }

  const textPapers = papers.filter((p) => !p.is_scanned)

  if (textPapers.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 bg-surface p-8 text-center shadow-subtle">
        <BookOpenCheck className="mx-auto h-10 w-10 text-primary/70" />
        <h2 className="mt-3 text-base font-semibold text-navy">Upload papers to start Research Chat</h2>
        <p className="mx-auto mt-1 max-w-md text-sm text-slate-600">
          Research Chat answers strictly from your uploaded text-selectable research PDFs and cites exact paper titles and page numbers.
        </p>
        <button
          type="button"
          onClick={() => onNavigate('upload')}
          className="mt-5 inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-white transition hover:bg-indigo-600"
        >
          <UploadCloud className="h-4 w-4" />
          <span>Upload Research Papers</span>
        </button>
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      {/* Left: Conversations & Paper Scope */}
      <aside className="space-y-4 lg:col-span-4 xl:col-span-3">
        <div className="rounded-xl border border-slate-200 bg-surface p-4 shadow-subtle">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Conversations
            </h2>
            <button
              type="button"
              onClick={startNewThread}
              className="inline-flex items-center gap-1 rounded-md bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary hover:bg-primary/20"
            >
              <MessageSquarePlus className="h-3.5 w-3.5" />
              <span>New</span>
            </button>
          </div>

          {conversations.length === 0 ? (
            <p className="mt-3 text-xs text-slate-500">No saved threads yet. Ask a question to start.</p>
          ) : (
            <ul className="mt-3 max-h-56 space-y-1.5 overflow-y-auto">
              {conversations.map((conv) => (
                <li
                  key={conv.id}
                  onClick={() => selectConversation(conv.id)}
                  className={`flex cursor-pointer items-center justify-between rounded-lg px-3 py-2 text-xs transition ${
                    activeConvId === conv.id
                      ? 'bg-primary text-white'
                      : 'bg-canvas text-slate-700 hover:bg-slate-100'
                  }`}
                >
                  <span className="truncate pr-2 font-medium">{conv.title}</span>
                  <button
                    type="button"
                    onClick={(e) => handleDeleteConversation(conv.id, e)}
                    className={`rounded p-1 ${
                      activeConvId === conv.id
                        ? 'text-white/80 hover:bg-white/20'
                        : 'text-slate-400 hover:text-rose-600'
                    }`}
                    aria-label="Delete conversation"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-surface p-4 shadow-subtle">
          <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Scope to Specific Papers
          </h2>
          <p className="mt-1 text-[11px] text-slate-500">
            Leave all unchecked to search across all {textPapers.length} papers.
          </p>
          <ul className="mt-3 max-h-56 space-y-2 overflow-y-auto">
            {textPapers.map((p) => (
              <li key={p.id}>
                <label className="flex cursor-pointer items-start gap-2 text-xs text-slate-700">
                  <input
                    type="checkbox"
                    checked={selectedPaperIds.includes(p.id)}
                    onChange={() => togglePaperScope(p.id)}
                    className="mt-0.5 accent-primary"
                  />
                  <span className="line-clamp-2">{p.title || p.filename}</span>
                </label>
              </li>
            ))}
          </ul>
        </div>
      </aside>

      {/* Right: Chat Messages & Input */}
      <section className="flex min-h-[580px] flex-col rounded-xl border border-slate-200 bg-surface shadow-subtle lg:col-span-8 xl:col-span-9">
        <div className="border-b border-slate-100 px-5 py-3.5">
          <div className="flex items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold text-navy">Citation-Grounded Research Chat</h2>
              <p className="text-xs text-slate-500">
                Answers are strictly grounded in ChromaDB vector retrieval with paper &amp; page citations.
              </p>
            </div>
          </div>
        </div>

        <div className="flex-1 space-y-4 overflow-y-auto p-5">
          {messages.length === 0 ? (
            <div className="space-y-4 py-6">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-primary">
                <Sparkles className="h-4 w-4" />
                <span>Suggested Research Questions</span>
              </div>
              <div className="flex flex-wrap gap-2">
                {SUGGESTED_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => submitQuestion(q)}
                    className="rounded-lg border border-slate-200 bg-canvas px-3 py-2 text-left text-xs font-medium text-slate-700 transition hover:border-primary hover:bg-primary/5 hover:text-primary"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-3xl rounded-xl px-4 py-3 text-sm ${
                    msg.role === 'user'
                      ? 'bg-primary text-white'
                      : 'border border-slate-200 bg-canvas/70 text-ink'
                  }`}
                >
                  <p className="whitespace-pre-line leading-relaxed">{msg.content}</p>

                  {msg.role === 'assistant' && msg.citations?.length > 0 && (
                    <div className="mt-3 border-t border-slate-200/80 pt-2.5">
                      <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                        Retrieved Citations ({msg.citations.length})
                      </p>
                      <div className="mt-1.5 space-y-1.5">
                        {msg.citations.map((cit, idx) => (
                          <div
                            key={`${cit.paper_id}-${cit.page_number}-${idx}`}
                            className="rounded-md border border-slate-200 bg-surface p-2 text-xs"
                          >
                            <div className="flex items-center justify-between gap-2">
                              <span className="font-semibold text-navy">
                                {cit.paper_title} — Page {cit.page_number}
                              </span>
                              <span className="rounded bg-indigo-50 px-1.5 py-0.5 text-[10px] font-medium text-primary">
                                score {cit.score.toFixed(2)}
                              </span>
                            </div>
                            <p className="mt-1 text-[11px] text-slate-600">{cit.snippet}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            ))
          )}

          {sending && (
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <Loader2 className="h-4 w-4 animate-spin text-primary" />
              <span>Retrieving relevant chunks and generating cited answer...</span>
            </div>
          )}
        </div>

        {error && (
          <div className="mx-5 mb-2 flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form
          onSubmit={(e) => {
            e.preventDefault()
            submitQuestion()
          }}
          className="border-t border-slate-200 p-4"
        >
          <div className="flex items-center gap-2.5">
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask about objectives, methodologies, datasets, limitations, or future directions..."
              className="flex-1 rounded-lg border border-slate-200 bg-canvas px-4 py-2.5 text-sm text-navy outline-none focus:border-primary focus:ring-2 focus:ring-primary/20"
            />
            <button
              type="submit"
              disabled={sending || question.trim().length < 2}
              className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-white transition hover:bg-indigo-600 disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              <span>Ask</span>
            </button>
          </div>
        </form>
      </section>
    </div>
  )
}
