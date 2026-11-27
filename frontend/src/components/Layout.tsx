import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { useAuthStore } from '../stores/authStore'
import { useTargetNames } from '../hooks/useTargetNames'
import ThemeToggle from './ThemeToggle'
import { navPages } from '../lib/navPages'
import { startNavReads } from '../lib/navData'
import {
  LayoutDashboard,
  Code2,
  ClipboardCheck,
  BarChart3,
  Settings,
  LogOut,
  User,
  ChevronDown,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  X,
  Target,
  Sun,
  ShieldCheck,
} from 'lucide-react'
import { useState } from 'react'

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Prep Program', href: '/program', icon: Target },
  { name: 'Practice', href: '/practice', icon: Code2 },
  { name: 'Mock Exams', href: '/exams', icon: ClipboardCheck },
  { name: 'Progress', href: '/progress', icon: BarChart3 },
  { name: 'Settings', href: '/settings', icon: Settings },
] as const

function warmPage(href: keyof typeof navPages) {
  void navPages[href]().catch(() => { /* Navigation will retry the import. */ })
}

export default function Layout() {
  const { user, profile, logout } = useAuthStore()
  const { companyName, roleName } = useTargetNames()
  const navigate = useNavigate()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [collapsed, setCollapsed] = useState(() => {
    try { return localStorage.getItem('placeprep.sidebar-collapsed') === 'true' } catch { return false }
  })
  const [userMenuOpen, setUserMenuOpen] = useState(false)

  const toggleSidebar = () => {
    setCollapsed(!collapsed)
    try { localStorage.setItem('placeprep.sidebar-collapsed', String(!collapsed)) } catch { /* optional preference */ }
  }

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  const targetLabel = companyName
    ? roleName
      ? `${companyName} · ${roleName}`
      : companyName
    : null

  return (
    <div className="min-h-screen bg-surface relative">
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 lg:hidden animate-fade-in"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside
        id="app-sidebar"
        className={`fixed inset-y-0 left-0 z-50 w-64 ${collapsed ? 'lg:w-16' : ''} bg-elevated border-r border-line transform transition-[width,transform] duration-200 lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex flex-col h-full">
          <div className="flex items-center justify-between h-16 px-4 border-b border-line">
            <NavLink to="/" aria-label="PlacePrep home" className="flex items-center gap-2.5 group">
              <div className="logo-mark group-hover:scale-105 transition-transform">
                <img src="/logo.png" alt="Logo" className="w-5 h-5" />
              </div>
              <span className={`font-extrabold text-xl tracking-tight ${collapsed ? 'lg:hidden' : ''}`}>
                Place<span className="text-grad">Prep</span>
              </span>
            </NavLink>
            <button
              className="lg:hidden p-2 rounded-xl hover:bg-soft transition-colors"
              onClick={() => setSidebarOpen(false)}
              aria-label="Close menu"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
            {(profile?.is_admin ? [...navigation, { name: 'Admin', href: '/admin', icon: ShieldCheck } as const] : navigation).map((item) => (
              <NavLink
                key={item.name}
                to={item.href}
                aria-label={item.name}
                title={collapsed ? item.name : undefined}
                onPointerEnter={() => warmPage(item.href)}
                onFocus={() => warmPage(item.href)}
                onPointerDown={() => warmPage(item.href)}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-semibold transition-all duration-200 ${collapsed ? 'lg:justify-center lg:px-0' : ''} ${
                    isActive
                      ? 'bg-primary-100 text-primary-700 shadow-soft'
                      : 'text-muted hover:bg-soft hover:text-ink hover:translate-x-0.5'
                  }`
                }
                onClick={event => {
                  if (!event.ctrlKey && !event.metaKey && !event.altKey && !event.shiftKey && event.button === 0 &&
                      event.currentTarget.pathname !== window.location.pathname) {
                    void startNavReads(item.href).catch(() => { /* The destination handles load errors. */ })
                  }
                  setSidebarOpen(false)
                }}
              >
                <item.icon className="w-5 h-5" />
                <span className={collapsed ? 'lg:hidden' : ''}>{item.name}</span>
              </NavLink>
            ))}
          </nav>

          <div className={`relative p-4 border-t border-line ${collapsed ? 'lg:px-2' : ''}`}>
            <button type="button" onClick={() => setUserMenuOpen(!userMenuOpen)} aria-label="Open account menu" aria-expanded={userMenuOpen}
              className={`w-full text-left flex items-center gap-3 px-2 py-2 rounded-xl hover:bg-soft transition-colors ${collapsed ? 'lg:justify-center' : ''}`}>
              <div className="w-9 h-9 rounded-xl bg-primary-100 flex items-center justify-center flex-shrink-0 overflow-hidden">
                {profile?.avatar_url ? (
                  <img src={profile.avatar_url} alt="" className="w-9 h-9 object-cover" />
                ) : (
                  <User className="w-5 h-5 text-primary-700" />
                )}
              </div>
              <div className={`flex-1 min-w-0 ${collapsed ? 'lg:hidden' : ''}`}>
                <p className="text-sm font-semibold truncate">
                  {profile?.full_name || user?.email?.split('@')[0] || 'User'}
                </p>
                <p className="text-xs text-faint truncate">
                  {profile?.email || user?.email || ''}
                </p>
              </div>
              <ChevronDown className={`w-4 h-4 text-faint transition-transform ${collapsed ? 'lg:hidden' : ''} ${userMenuOpen ? 'rotate-180' : ''}`} />
            </button>

            {userMenuOpen && (
              <div className="absolute bottom-full left-4 w-56 mb-2 z-50 bg-elevated rounded-xl shadow-lift border border-line py-1 animate-fade-up">
                <div className="px-4 py-2 border-b border-line flex items-center justify-between gap-2">
                  <span className="text-xs font-bold uppercase tracking-wider text-faint">Theme</span>
                  <ThemeToggle />
                </div>
                <NavLink
                  to="/settings"
                  className="flex items-center gap-2 px-4 py-2.5 text-sm font-medium text-muted hover:bg-soft hover:text-ink"
                  onClick={() => setUserMenuOpen(false)}
                >
                  <Settings className="w-4 h-4" />
                  Settings
                </NavLink>
                <button
                  onClick={handleLogout}
                  className="flex items-center gap-2 w-full px-4 py-2.5 text-sm font-medium text-danger hover:bg-soft"
                >
                  <LogOut className="w-4 h-4" />
                  Sign out
                </button>
              </div>
            )}
          </div>
        </div>
      </aside>

      <div className={`transition-[padding] duration-200 ${collapsed ? 'lg:pl-16' : 'lg:pl-64'}`}>
        <header className="nav">
          <div className="flex items-center justify-between h-16 px-4 sm:px-6 lg:px-8">
            <button
              className="lg:hidden p-2 rounded-xl hover:bg-soft transition-colors"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open menu"
            >
              <Menu className="w-6 h-6" />
            </button>
            <button type="button" onClick={toggleSidebar} aria-controls="app-sidebar" aria-expanded={!collapsed}
              aria-label={collapsed ? 'Expand sidebar' : 'Minimize sidebar'} title={collapsed ? 'Expand sidebar' : 'Minimize sidebar'}
              className="hidden lg:inline-flex p-2 rounded-xl text-muted hover:text-ink hover:bg-soft">
              {collapsed ? <PanelLeftOpen className="w-5 h-5" /> : <PanelLeftClose className="w-5 h-5" />}
            </button>
            <div className="flex-1 lg:flex-none" />

            <div className="flex items-center gap-3">
              <ThemeToggle />
              <div className="hidden lg:flex items-center gap-3 px-3 py-2 rounded-xl">
                <div className="text-right">
                  <p className="text-sm font-semibold">
                    {profile?.full_name || user?.email?.split('@')[0] || 'User'}
                  </p>
                  <p className="text-xs text-faint flex items-center justify-end gap-1">
                    {targetLabel ? (
                      <>
                        <Sun className="w-3 h-3 text-primary-500" />
                        Target: {targetLabel}
                      </>
                    ) : (
                      'No target set'
                    )}
                  </p>
                </div>
                <div className="w-9 h-9 rounded-xl bg-primary-100 flex items-center justify-center overflow-hidden">
                  {profile?.avatar_url ? (
                    <img src={profile.avatar_url} alt="" className="w-9 h-9 object-cover" />
                  ) : (
                    <User className="w-5 h-5 text-primary-700" />
                  )}
                </div>
              </div>
            </div>
          </div>
        </header>

        <main className="p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
