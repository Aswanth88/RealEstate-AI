import { Phone, Mail, MapPin, MessageSquare, Calendar } from 'lucide-react'
import ScoreRing from './ScoreRing'

const STATUS_MAP = {
  HOT: 'badge-hot', 
  WARM: 'badge-warm', 
  COLD: 'badge-cold',
  NEW: 'badge-new', 
  CONTACTED: 'badge-new', 
  APPOINTMENT_SET: 'badge-booked',
}

const formatStatus = (status) => {
  if (!status) return 'New'
  return status
    .replace(/_/g, ' ')
    .toLowerCase()
    .replace(/\b\w/g, c => c.toUpperCase())
}

export default function LeadCard({ lead, navigate }) {
  const normalizedStatus = (lead.status || 'NEW').toUpperCase()
  const badgeClass = STATUS_MAP[normalizedStatus] || 'badge-new'
  
  return (
    <div
      className="card animate-fade"
      onClick={() => navigate('lead-detail', lead)}
      style={{ padding: 18, cursor: 'pointer', transition: 'all 0.18s' }}
      onMouseEnter={e => e.currentTarget.style.borderColor = 'var(--border-light)'}
      onMouseLeave={e => e.currentTarget.style.borderColor = 'var(--border)'}
    >
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 12 }}>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6 }}>
            <div style={{ width: 34, height: 34, borderRadius: '50%', background: 'var(--accent-dim)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '0.95rem', fontWeight: 700, color: 'var(--accent)', flexShrink: 0 }}>
              {(lead.name || '?')[0].toUpperCase()}
            </div>
            <div style={{ minWidth: 0 }}>
              <div style={{ fontWeight: 600, fontSize: '0.9rem', color: 'var(--text)' }} className="truncate">
                {lead.name || 'Unknown'}
              </div>
              <div style={{ display: 'flex', gap: 6, marginTop: 2 }}>
                <span className={`badge ${badgeClass}`}> 
                  {formatStatus(lead.status)}
                </span>
                {lead.intent && <span className="badge badge-accent">{lead.intent}</span>}
              </div>
            </div>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
            {lead.location && (
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, color: 'var(--text-3)', fontSize: '0.78rem' }}>
                <MapPin size={11} /> {lead.location}
              </div>
            )}
            {lead.budget_max > 0 && (
              <div style={{ fontSize: '0.78rem', color: 'var(--text-2)', fontFamily: 'var(--font-mono)' }}>
                Budget: ${lead.budget_min > 0 ? `${lead.budget_min.toLocaleString()} – ` : ''}{lead.budget_max.toLocaleString()}
              </div>
            )}
            {lead.next_action && (
              <div style={{ fontSize: '0.75rem', color: 'var(--accent)', marginTop: 2 }} className="truncate">
                → {lead.next_action}
              </div>
            )}
          </div>
        </div>
        <ScoreRing score={lead.lead_score || 0} size={52} />
      </div>
      <div style={{ display: 'flex', gap: 8, marginTop: 14, paddingTop: 12, borderTop: '1px solid var(--border)' }}>
        <button className="btn btn-ghost btn-sm" style={{ flex: 1 }}
          onClick={e => { e.stopPropagation(); navigate('chat', lead) }}>
          <MessageSquare size={12} /> Chat
        </button>
        <button className="btn btn-ghost btn-sm" style={{ flex: 1 }}
          onClick={e => { e.stopPropagation(); navigate('lead-detail', lead) }}>
          View
        </button>
      </div>
    </div>
  )
}