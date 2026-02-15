import { useState, useEffect } from 'react'
import { BrowserRouter, Routes, Route, Navigate, useNavigate } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import LeadsPage from './pages/LeadsPage'
import LeadDetailPage from './pages/LeadDetailPage'
import ChatPage from './pages/ChatPage'
import AppointmentsPage from './pages/AppointmentsPage'
import CampaignsPage from './pages/CampaignsPage'
import AuditPage from './pages/AuditPage'
import OwnerDashboard from './pages/OwnerDashboard'
import RenterSearch from './pages/RenterSearch'
import Sidebar from './components/Sidebar'
import { api } from './lib/api'

function AppContent() {
  const [role, setRole] = useState('renter')
  const [userId] = useState('83270f7d-6a18-4983-956a-61d7203afd3a')
  const [ollamaOk, setOllamaOk] = useState(null)

  const routerNavigate = useNavigate()

  // Wrapper to handle old page‑based navigation
  const navigate = (page, lead = null) => {
    if (page === 'lead-detail' && lead) {
      routerNavigate(`/lead/${lead.id}`, { state: { lead } })
    } else if (page === 'chat' && lead) {
      routerNavigate('/chat', { state: { lead } })
    } else if (page === 'leads') {
      routerNavigate('/leads')
    } else if (page === 'dashboard') {
      routerNavigate('/dashboard')
    } else if (page === 'appointments') {
      routerNavigate('/appointments')
    } else if (page === 'campaigns') {
      routerNavigate('/campaigns')
    } else if (page === 'audit') {
      routerNavigate('/audit')
    } else {
      routerNavigate(`/${page}`)
    }
  }

  useEffect(() => {
    api.health().then(h => setOllamaOk(h.ollama)).catch(() => setOllamaOk(false))
  }, [])

  return (
    <div style={{ display: 'flex', height: '100vh' }}>
      <Sidebar page={window.location.pathname} ollamaOk={ollamaOk} role={role} />
      <div style={{ flex: 1, overflow: 'auto', background: 'var(--bg)' }}>
        <div style={{ padding: '12px 24px', background: 'var(--surface)', borderBottom: '1px solid var(--border)', display: 'flex', alignItems: 'center', gap: 20 }}>
          <div>
            <label style={{ marginRight: 8 }}>Demo Role:</label>
            <select value={role} onChange={e => setRole(e.target.value)}>
              <option value="renter">Renter</option>
              <option value="owner">Owner</option>
              <option value="agent">Agent</option>
            </select>
          </div>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-3)' }}>
            {role === 'owner' && `Logged in as owner: ${userId}`}
            {role === 'renter' && 'Searching as renter'}
          </div>
        </div>

        <Routes>
          <Route path="/" element={<Navigate to="/dashboard" />} />
          <Route path="/dashboard" element={<Dashboard navigate={navigate} />} />
          <Route path="/leads" element={<LeadsPage navigate={navigate} />} />
          <Route path="/lead/:id" element={<LeadDetailPage navigate={navigate} />} />
          <Route path="/chat" element={<ChatPage navigate={navigate} />} />
          <Route path="/appointments" element={<AppointmentsPage navigate={navigate} />} />
          <Route path="/campaigns" element={<CampaignsPage navigate={navigate} />} />
          <Route path="/audit" element={<AuditPage navigate={navigate} />} />
          {role === 'owner' && (
            <Route path="/owner/properties" element={<OwnerDashboard ownerId={userId} />} />
          )}
          {role === 'renter' && (
            <Route path="/search" element={<RenterSearch />} />
          )}
        </Routes>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <AppContent />
    </BrowserRouter>
  )
}