import { useState, useEffect } from 'react'
import { LayoutDashboard, Users, MessageSquare, Calendar, Send, Activity, Home, Wifi, WifiOff, Search } from 'lucide-react'
import { useNavigate, useLocation } from 'react-router-dom'

const baseNavItems = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard, path: '/dashboard' },
  { id: 'leads', label: 'Leads', icon: Users, path: '/leads' },
  { id: 'chat', label: 'Live Chat', icon: MessageSquare, path: '/chat' },
  { id: 'appointments', label: 'Appointments', icon: Calendar, path: '/appointments' },
  { id: 'campaigns', label: 'Campaigns', icon: Send, path: '/campaigns' },
  { id: 'audit', label: 'Audit Log', icon: Activity, path: '/audit' },
]

export default function Sidebar({ page, navigate, ollamaOk, role }) {
  const location = useLocation()
  const routerNavigate = useNavigate()

  // Build nav items based on role
  const navItems = [...baseNavItems]
  if (role === 'owner') {
    navItems.push({ id: 'owner-properties', label: 'My Properties', icon: Home, path: '/owner/properties' })
  }
  if (role === 'renter') {
    navItems.push({ id: 'search', label: 'Search Properties', icon: Search, path: '/search' })
  }

  const [ollamaStatus, setOllamaStatus] = useState(ollamaOk)
  const [models, setModels] = useState([])

  const checkHealth = async () => {
    try {
      const r = await fetch('/health', { signal: AbortSignal.timeout(5000) })
      if (r.ok) {
        const data = await r.json()
        setOllamaStatus(data.ollama === true)
      } else {
        setOllamaStatus(false)
      }
    } catch (err) {
      setOllamaStatus(false)
    }
  }

  useEffect(() => {
    setOllamaStatus(ollamaOk)
    const interval = setInterval(checkHealth, 10000)
    return () => clearInterval(interval)
  }, [ollamaOk])

  const statusColor = ollamaStatus === null ? 'var(--text-3)' : ollamaStatus ? 'var(--green)' : 'var(--red)'
  const statusLabel = ollamaStatus === null ? 'Checking…' : ollamaStatus ? 'Ollama Online' : 'Ollama Offline'

  const handleNavigation = (path) => {
    routerNavigate(path)
  }

  return (
    <aside style={{
      width: 220, height: '100vh', background: 'var(--surface)',
      borderRight: '1px solid var(--border)', display: 'flex',
      flexDirection: 'column', flexShrink: 0,
    }}>
      {/* Logo */}
      <div style={{ padding: '24px 20px 20px', borderBottom: '1px solid var(--border)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <div style={{
            width: 34, height: 34, background: 'var(--accent)',
            borderRadius: 8, display: 'flex', alignItems: 'center', justifyContent: 'center',
          }}>
            <Home size={18} color="#0c0e13" />
          </div>
          <div>
            <div style={{ fontFamily: 'var(--font-display)', fontSize: '1.1rem', color: 'var(--text)', lineHeight: 1.1 }}>Premier AI</div>
            <div style={{ fontSize: '0.7rem', color: 'var(--text-3)', fontFamily: 'var(--font-mono)' }}>Real Estate CRM</div>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav style={{ flex: 1, padding: '12px 10px', display: 'flex', flexDirection: 'column', gap: 2 }}>
        {navItems.map(({ id, label, icon: Icon, path }) => {
          const active = location.pathname === path || (page === 'lead-detail' && id === 'leads')
          return (
            <button
              key={id}
              onClick={() => handleNavigation(path)}
              style={{
                display: 'flex', alignItems: 'center', gap: 10,
                padding: '9px 12px', borderRadius: 8, border: 'none',
                background: active ? 'var(--accent-dim)' : 'transparent',
                color: active ? 'var(--accent)' : 'var(--text-2)',
                fontFamily: 'var(--font-body)', fontSize: '0.875rem',
                fontWeight: active ? 600 : 400,
                cursor: 'pointer', width: '100%', textAlign: 'left',
                transition: 'all 0.15s',
                borderLeft: active ? '2px solid var(--accent)' : '2px solid transparent',
              }}
            >
              <Icon size={16} />
              {label}
            </button>
          )
        })}
      </nav>

      {/* Ollama status */}
      <div
        onClick={checkHealth}
        style={{
          padding: '14px 16px', borderTop: '1px solid var(--border)',
          display: 'flex', alignItems: 'center', gap: 8,
          cursor: 'pointer',
        }}
        title="Click to recheck"
      >
        {ollamaStatus
          ? <Wifi size={14} color="var(--green)" />
          : <WifiOff size={14} color={ollamaStatus === null ? 'var(--text-3)' : 'var(--red)'} />
        }
        <div>
          <div style={{
            fontSize: '0.78rem', fontWeight: 600, color: statusColor,
            display: 'flex', alignItems: 'center', gap: 6,
          }}>
            {ollamaStatus && (
              <span style={{
                width: 6, height: 6, borderRadius: '50%',
                background: 'var(--green)',
                display: 'inline-block',
                animation: 'pulse 2s infinite',
              }} />
            )}
            {statusLabel}
          </div>
          <div style={{ fontSize: '0.68rem', color: 'var(--text-3)', fontFamily: 'var(--font-mono)' }}>
            {ollamaStatus ? 'llama3 · phi3' : 'offline'}
          </div>
        </div>
      </div>
    </aside>
  )
}