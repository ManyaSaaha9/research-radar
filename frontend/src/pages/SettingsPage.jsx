import { useEffect, useState } from 'react'
import { CheckCircle2, Cpu, KeyRound, Save, Server } from 'lucide-react'
import { api } from '../services/api'

export function SettingsPage({ settingsStatus, onSettingsUpdated }) {
  const [provider, setProvider] = useState(settingsStatus?.llm_provider || 'gemini')
  const [displayName, setDisplayName] = useState('Local Researcher')
  const [saving, setSaving] = useState(false)
  const [feedback, setFeedback] = useState(null)

  useEffect(() => {
    if (settingsStatus?.llm_provider) {
      setProvider(settingsStatus.llm_provider)
    }
  }, [settingsStatus])

  async function handleSubmit(e) {
    e.preventDefault()
    setSaving(true)
    setFeedback(null)
    try {
      const updated = await api.updateProviderPreference({
        llm_provider: provider,
        display_name: displayName,
      })
      onSettingsUpdated(updated)
      setFeedback({ type: 'success', text: `Active provider preference saved (${updated.llm_provider.toUpperCase()}).` })
    } catch (err) {
      setFeedback({ type: 'error', text: err.message || 'Failed to save provider setting.' })
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="max-w-3xl space-y-6">
      <section className="rounded-xl border border-slate-200 bg-surface p-6 shadow-subtle">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="text-base font-semibold text-navy">LLM Provider Configuration</h2>
            <p className="mt-1 text-sm text-slate-600">
              API keys remain strictly in backend environment variables (`.env`) and are never exposed to the browser.
            </p>
          </div>
          <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700">
            Env: {settingsStatus?.app_env || 'development'}
          </span>
        </div>

        <form onSubmit={handleSubmit} className="mt-6 space-y-5">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500">
              Researcher Display Name
            </label>
            <input
              type="text"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-slate-200 bg-canvas px-3.5 py-2 text-sm text-navy outline-none focus:border-primary focus:ring-2 focus:ring-primary/20"
              placeholder="Local Researcher"
            />
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <label
              className={`cursor-pointer rounded-xl border p-4 transition ${
                provider === 'gemini'
                  ? 'border-primary bg-primary/5 ring-1 ring-primary'
                  : 'border-slate-200 hover:border-slate-300'
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <KeyRound className="h-4 w-4 text-primary" />
                  <span className="text-sm font-semibold text-navy">Gemini API</span>
                </div>
                <input
                  type="radio"
                  name="llm_provider"
                  value="gemini"
                  checked={provider === 'gemini'}
                  onChange={() => setProvider('gemini')}
                  className="accent-primary"
                />
              </div>
              <p className="mt-2 text-xs text-slate-600">
                Model: <span className="font-medium">{settingsStatus?.gemini_model || 'gemini-2.5-flash'}</span>
              </p>
              <p className="mt-1 text-xs">
                Key status:{' '}
                {settingsStatus?.gemini_api_key_configured ? (
                  <span className="font-medium text-emerald-700">Configured in .env</span>
                ) : (
                  <span className="font-medium text-amber-700">Not set (Demo fallback)</span>
                )}
              </p>
            </label>

            <label
              className={`cursor-pointer rounded-xl border p-4 transition ${
                provider === 'ollama'
                  ? 'border-primary bg-primary/5 ring-1 ring-primary'
                  : 'border-slate-200 hover:border-slate-300'
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Cpu className="h-4 w-4 text-primary" />
                  <span className="text-sm font-semibold text-navy">Local Ollama</span>
                </div>
                <input
                  type="radio"
                  name="llm_provider"
                  value="ollama"
                  checked={provider === 'ollama'}
                  onChange={() => setProvider('ollama')}
                  className="accent-primary"
                />
              </div>
              <p className="mt-2 text-xs text-slate-600">
                Model: <span className="font-medium">{settingsStatus?.ollama_model || 'llama3.2'}</span>
              </p>
              <p className="mt-1 truncate text-xs text-slate-500">
                Endpoint: {settingsStatus?.ollama_base_url || 'http://localhost:11434'}
              </p>
            </label>
          </div>

          {feedback && (
            <div
              className={`flex items-center gap-2 rounded-lg px-3.5 py-2.5 text-xs font-medium ${
                feedback.type === 'success'
                  ? 'bg-emerald-50 text-emerald-800 border border-emerald-200'
                  : 'bg-rose-50 text-rose-800 border border-rose-200'
              }`}
            >
              <CheckCircle2 className="h-4 w-4 shrink-0" />
              <span>{feedback.text}</span>
            </div>
          )}

          <div className="flex items-center justify-between border-t border-slate-100 pt-4">
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <Server className="h-4 w-4" />
              <span>Max PDF upload limit: {settingsStatus?.max_upload_size_mb || 25} MB</span>
            </div>
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-white transition hover:bg-indigo-600 disabled:opacity-60"
            >
              <Save className="h-4 w-4" />
              <span>{saving ? 'Saving...' : 'Save Provider Preference'}</span>
            </button>
          </div>
        </form>
      </section>
    </div>
  )
}
