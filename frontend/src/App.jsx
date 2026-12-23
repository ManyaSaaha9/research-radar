import { useState } from 'react'
import { useDashboardData } from './hooks/useDashboardData'
import { DashboardLayout } from './layouts/DashboardLayout'
import { DashboardPage } from './pages/DashboardPage'
import { FeasibilityAnalysisPage } from './pages/FeasibilityAnalysisPage'
import { MyPapersPage } from './pages/MyPapersPage'
import { PaperAnalysisPage } from './pages/PaperAnalysisPage'
import { PaperComparisonPage } from './pages/PaperComparisonPage'
import { ProjectProposalsPage } from './pages/ProjectProposalsPage'
import { ResearchChatPage } from './pages/ResearchChatPage'
import { ResearchGapsPage } from './pages/ResearchGapsPage'
import { SettingsPage } from './pages/SettingsPage'
import { SolutionExplorerPage } from './pages/SolutionExplorerPage'
import { UploadPapersPage } from './pages/UploadPapersPage'

export default function App() {
  const [activePage, setActivePage] = useState('dashboard')
  const { summary, health, settingsStatus, setSettingsStatus, loading, error, refresh } =
    useDashboardData()

  function renderPage() {
    switch (activePage) {
      case 'dashboard':
        return (
          <DashboardPage
            summary={summary}
            health={health}
            loading={loading}
            error={error}
            onNavigate={setActivePage}
          />
        )
      case 'upload':
        return (
          <UploadPapersPage
            maxUploadSizeMb={settingsStatus?.max_upload_size_mb || 25}
            onUploadComplete={refresh}
            onNavigate={setActivePage}
          />
        )
      case 'papers':
        return <MyPapersPage onNavigate={setActivePage} onPapersChanged={refresh} />
      case 'analysis':
        return <PaperAnalysisPage onNavigate={setActivePage} onActivityCreated={refresh} />
      case 'chat':
        return <ResearchChatPage onNavigate={setActivePage} onActivityCreated={refresh} />
      case 'comparison':
        return <PaperComparisonPage onNavigate={setActivePage} onActivityCreated={refresh} />
      case 'gaps':
        return <ResearchGapsPage onNavigate={setActivePage} onActivityCreated={refresh} />
      case 'solutions':
        return <SolutionExplorerPage onNavigate={setActivePage} onActivityCreated={refresh} />
      case 'feasibility':
        return <FeasibilityAnalysisPage onNavigate={setActivePage} onActivityCreated={refresh} />
      case 'proposals':
        return <ProjectProposalsPage onNavigate={setActivePage} onActivityCreated={refresh} />
      case 'settings':
        return (
          <SettingsPage
            settingsStatus={settingsStatus}
            onSettingsUpdated={(updated) => {
              setSettingsStatus(updated)
              refresh()
            }}
          />
        )
      default:
        return (
          <DashboardPage
            summary={summary}
            health={health}
            loading={loading}
            error={error}
            onNavigate={setActivePage}
          />
        )
    }
  }

  return (
    <DashboardLayout
      activePage={activePage}
      onNavigate={setActivePage}
      health={health}
      loading={loading}
      onRefresh={refresh}
    >
      {renderPage()}
    </DashboardLayout>
  )
}
