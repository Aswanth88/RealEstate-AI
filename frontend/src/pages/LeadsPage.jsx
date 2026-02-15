import { useState, useEffect } from 'react'
import { Search, Plus, Filter, RefreshCw } from 'lucide-react'
import { api } from '../lib/api'
import LeadCard from '../components/crm/LeadCard'

const STATUSES = ['ALL', 'HOT', 'WARM', 'NEW', 'CONTACTED', 'APPOINTMENT_SET', 'COLD']

export default function LeadsPage({ navigate }) {
  const [leads, setLeads] = useState([])
  const [filtered, setFiltered] = useState([])
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('ALL')
  const [loading, setLoading] = useState(true)
  const [creating, setCreating] = useState(false)
  const [newLead, setNewLead] = useState({ name: '', phone: '', email: '', channel: 'chat' })

  const load = async () => {
    setLoading(true)
    try { const l = await api.getLeads(); setLeads(l) } catch (e) { console.error(e) }
    setLoading(false)
  }

  useEffect(() => { load() }, [])

  useEffect(() => {
    let f = leads
    if (statusFilter !== 'ALL') f = f.filter(l => l.status === statusFilter)
    if (search) {
      const q = search.toLowerCase()
      f = f.filter(l => (l.name + l.location + l.email + l.phone + l.intent).toLowerCase().includes(q))
    }
    setFiltered(f)
  }, [leads, search, statusFilter])

  const handleCreate = async () => {
    if (!newLead.name.trim()) return
    try {
      const res = await api.createLead(newLead)
      setCreating(false)
      setNewLead({ name: '', phone: '', email: '', channel: 'chat' })
      navigate('chat', res.lead)
    } catch (e) { console.error(e) }
  }

  return (
    <div style={{ padding: '32px 36px' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 28 }}>
        <div>
          <h2 style={{ color: 'var(--text)', fontFamily: 'var(--font-display)', fontSize: '1.8rem', fontStyle: 'italic' }}>Lead Pipeline</h2>
          <p style={{ color: 'var(--text-3)', fontSize: '0.85rem', marginTop: 3 }}>{leads.length} total leads</p>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <button className="btn btn-ghost btn-sm" onClick={load}><RefreshCw size={13} /></button>
          <button className="btn btn-primary btn-sm" onClick={() => setCreating(true)}><Plus size={14} /> New Lead</button>
        </div>
      </div>

      {creating && (
        <div style={{
          position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)', zIndex: 50,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
        }} onClick={() => setCreating(false)}>
          <div className="card animate-fade" style={{ padding: 28, width: 400, background: 'var(--card)' }} onClick={e => e.stopPropagation()}>
            <h3 style={{ marginBottom: 20, color: 'var(--text)' }}>Create New Lead</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <input placeholder="Full name *" value={newLead.name} onChange={e => setNewLead(p => ({ ...p, name: e.target.value }))} />
              <input placeholder="Phone number" value={newLead.phone} onChange={e => setNewLead(p => ({ ...p, phone: e.target.value }))} />
              <input placeholder="Email address" value={newLead.email} onChange={e => setNewLead(p => ({ ...p, email: e.target.value }))} />
              <select value={newLead.channel} onChange={e => setNewLead(p => ({ ...p, channel: e.target.value }))}>
                <option value="chat">Web Chat</option>
                <option value="voice">Voice</option>
                <option value="sms">SMS</option>
                <option value="email">Email</option>
              </select>
            </div>
            <div style={{ display: 'flex', gap: 10, marginTop: 20 }}>
              <button className="btn btn-ghost" style={{ flex: 1 }} onClick={() => setCreating(false)}>Cancel</button>
              <button className="btn btn-primary" style={{ flex: 1 }} onClick={handleCreate}>Create & Chat</button>
            </div>
          </div>
        </div>
      )}

      <div style={{ display: 'flex', gap: 12, marginBottom: 24 }}>
        <div style={{ position: 'relative', flex: 1 }}>
          <Search size={14} style={{ position: 'absolute', left: 12, top: '50%', transform: 'translateY(-50%)', color: 'var(--text-3)' }} />
          <input placeholder="Search leads…" value={search} onChange={e => setSearch(e.target.value)} style={{ paddingLeft: 34 }} />
        </div>
        <div style={{ display: 'flex', gap: 6 }}>
          {STATUSES.map(s => (
            <button key={s} onClick={() => setStatusFilter(s)} style={{
              padding: '6px 12px', borderRadius: 6, fontSize: '0.78rem', fontWeight: 600,
              border: '1px solid', cursor: 'pointer',
              background: statusFilter === s ? 'var(--accent-dim)' : 'transparent',
              borderColor: statusFilter === s ? 'var(--accent-border)' : 'var(--border)',
              color: statusFilter === s ? 'var(--accent)' : 'var(--text-3)',
            }}>{s}</button>
          ))}
        </div>
      </div>

      {loading ? (
        <div style={{ color: 'var(--text-3)', textAlign: 'center', padding: '60px', fontSize: '0.875rem' }}>Loading leads…</div>
      ) : filtered.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '60px', color: 'var(--text-3)' }}>
          <div style={{ fontSize: '2.5rem', marginBottom: 12 }}>🏠</div>
          <div style={{ fontWeight: 600, marginBottom: 6 }}>No leads found</div>
          <div style={{ fontSize: '0.85rem' }}>Create a new lead or adjust your filters</div>
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: 16 }}>
          {filtered.map(lead => <LeadCard key={lead.id} lead={lead} navigate={navigate} />)}
        </div>
      )}
    </div>
  )
}