const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1'

async function request(path, options = {}) {
  const isFormData = options.body instanceof FormData
  const headers = isFormData
    ? { ...(options.headers || {}) }
    : { 'Content-Type': 'application/json', ...(options.headers || {}) }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  })

  if (!response.ok) {
    let message = `Request failed (${response.status})`
    try {
      const errorBody = await response.json()
      if (errorBody?.detail) {
        message = errorBody.detail
      }
    } catch {
      // keep fallback message
    }
    throw new Error(message)
  }

  return response.json()
}

export const api = {
  getHealth: () => request('/health'),
  getDashboardSummary: () => request('/dashboard/summary'),
  getSettingsStatus: () => request('/settings/status'),
  updateProviderPreference: (payload) =>
    request('/settings/provider', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),

  // Papers
  uploadPapers: (files) => {
    const formData = new FormData()
    files.forEach((file) => formData.append('files', file))
    return request('/papers/upload', {
      method: 'POST',
      body: formData,
    })
  },
  listPapers: () => request('/papers'),
  getPaperDetail: (paperId) => request(`/papers/${paperId}`),
  deletePaper: (paperId) =>
    request(`/papers/${paperId}`, {
      method: 'DELETE',
    }),

  // Chat & RAG
  askResearchChat: (payload) =>
    request('/chat/ask', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  listConversations: () => request('/chat/conversations'),
  getConversation: (conversationId) => request(`/chat/conversations/${conversationId}`),
  deleteConversation: (conversationId) =>
    request(`/chat/conversations/${conversationId}`, {
      method: 'DELETE',
    }),
  reindexPapers: () =>
    request('/chat/index', {
      method: 'POST',
    }),

  // Paper Analysis
  listAnalyses: () => request('/analysis'),
  analyzePaper: (paperId, forceRefresh = false) =>
    request(`/analysis/paper/${paperId}?force_refresh=${forceRefresh}`, {
      method: 'POST',
    }),
  analyzeAllPapers: (forceRefresh = false) =>
    request(`/analysis/all?force_refresh=${forceRefresh}`, {
      method: 'POST',
    }),

  // Cross-Paper Comparison
  comparePapers: (paperIds = null) =>
    request('/comparison/compare', {
      method: 'POST',
      body: JSON.stringify({ paper_ids: paperIds }),
    }),

  // Research Gaps
  listGaps: () => request('/gaps'),
  detectGaps: (payload = { run_full_pipeline: true }) =>
    request('/gaps/detect', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  // Solutions
  listSolutions: () => request('/solutions'),
  generateSolutionsForGap: (gapId) =>
    request(`/solutions/generate/${gapId}`, {
      method: 'POST',
    }),
  generateAllSolutions: () =>
    request('/solutions/generate-all', {
      method: 'POST',
    }),

  // Feasibility Scoring & Ranking
  getRankedSolutions: () => request('/feasibility/ranked'),
  evaluateAllSolutions: () =>
    request('/feasibility/evaluate-all', {
      method: 'POST',
    }),
  updateFeasibilityRatings: (solutionId, payload) =>
    request(`/feasibility/${solutionId}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),

  // Project Proposals
  listProposals: () => request('/proposals'),
  generateProposal: (payload) =>
    request('/proposals/generate', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getProposalPdfUrl: (proposalId) => `${API_BASE}/proposals/${proposalId}/pdf`,
}
