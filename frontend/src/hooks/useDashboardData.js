import { useCallback, useEffect, useState } from 'react'
import { api } from '../services/api'

export function useDashboardData() {
  const [summary, setSummary] = useState(null)
  const [health, setHealth] = useState(null)
  const [settingsStatus, setSettingsStatus] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const refresh = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [healthRes, summaryRes, settingsRes] = await Promise.all([
        api.getHealth(),
        api.getDashboardSummary(),
        api.getSettingsStatus(),
      ])
      setHealth(healthRes)
      setSummary(summaryRes)
      setSettingsStatus(settingsRes)
    } catch (err) {
      setError(err.message || 'Unable to connect to Research Radar backend.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refresh()
  }, [refresh])

  return {
    summary,
    health,
    settingsStatus,
    setSettingsStatus,
    loading,
    error,
    refresh,
  }
}
