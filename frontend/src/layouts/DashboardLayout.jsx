import { useState } from 'react'
import { TopBar } from '../components/TopBar'
import { NAV_ITEMS, Sidebar } from '../components/Sidebar'

export function DashboardLayout({ activePage, onNavigate, health, loading, onRefresh, children }) {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const activeItem = NAV_ITEMS.find((item) => item.id === activePage) || NAV_ITEMS[0]

  return (
    <div className="flex min-h-screen bg-canvas text-ink">
      <Sidebar
        activePage={activePage}
        onNavigate={onNavigate}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar
          title={activeItem.label}
          health={health}
          loading={loading}
          onRefresh={onRefresh}
          onOpenMenu={() => setSidebarOpen(true)}
        />

        <main className="radar-grid-bg flex-1 p-4 sm:p-6">
          <div className="mx-auto max-w-7xl">{children}</div>
        </main>
      </div>
    </div>
  )
}
