import { useState, useEffect } from 'react'
import { api } from '../lib/api'
import { Send, Mail, MessageCircle } from 'lucide-react'

export default function CampaignsPage() {
  const [campaigns, setCampaigns] = useState([])
  const [loading, setLoading] = useState(true)

  const load = () =>
    api.getCampaigns()
      .then(setCampaigns)
      .catch(console.error)
      .finally(() => setLoading(false))

  useEffect(() => { load() }, [])

  const markSent = async (id) => {
    await api.markCampaignSent(id)
    load()
  }

  const typeColor = {
    nurture: 'var(--blue)',
    reengagement: 'var(--orange)',
    objection_followup: 'var(--red)',
    appointment_reminder: 'var(--green)',
  }

  const getBadgeClass = (status) => {
    if (status === 'SENT') return 'badge-booked'
    if (status === 'PENDING') return 'badge-warm'
    return 'badge-new'
  }

  return (
    <div style={{ padding: '32px 36px' }}>
      <h2 style={{
        marginBottom: 24,
        fontFamily: 'var(--font-display)',
        fontSize: '1.8rem',
        fontStyle: 'italic',
        color: 'var(--text)',
      }}>
        Outbound Campaigns
      </h2>

      {loading ? (
        <div style={{ color: 'var(--text-3)', padding: 40, textAlign: 'center' }}>Loading…</div>
      ) : campaigns.length === 0 ? (
        <div style={{ textAlign: 'center', padding: 60, color: 'var(--text-3)' }}>
          <Send size={40} style={{ marginBottom: 12, opacity: 0.4 }} />
          <div>No campaigns yet. Start nurture from a lead's profile.</div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {campaigns.map(c => {
            const tColor = typeColor[c.campaign_type] || 'var(--blue)'
            return (
              <div
                key={c.id}
                className="card animate-fade"
                style={{ padding: 18, display: 'flex', gap: 16, alignItems: 'flex-start' }}
              >
                <div style={{
                  width: 36, height: 36, borderRadius: 8,
                  background: `${tColor}15`,
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  flexShrink: 0,
                }}>
                  {c.channel === 'email'
                    ? <Mail size={16} color={tColor} />
                    : <MessageCircle size={16} color={tColor} />}
                </div>

                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                    <div>
                      <span className="tag" style={{ marginRight: 6 }}>{c.campaign_type}</span>
                      <span className="tag" style={{ marginRight: 6 }}>{c.channel}</span>
                      <span style={{ fontSize: '0.78rem', color: 'var(--text-2)', marginLeft: 4 }}>
                        → {c.lead_name}
                      </span>
                    </div>
                    {/* FIXED: template literal */}
                    <span className={`badge ${getBadgeClass(c.status)}`}>{c.status}</span>
                  </div>
                  {c.subject && (
                    <div style={{ fontWeight: 600, fontSize: '0.88rem', color: 'var(--text)', marginBottom: 4 }}>
                      {c.subject}
                    </div>
                  )}
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-3)', lineHeight: 1.55 }} className="truncate">
                    {c.message_content}
                  </div>
                  <div style={{ fontSize: '0.72rem', color: 'var(--text-3)', marginTop: 6, fontFamily: 'var(--font-mono)' }}>
                    Scheduled: {c.scheduled_at?.slice(0, 16).replace('T', ' ')}
                    {c.sent_at && ` · Sent: ${c.sent_at.slice(0, 16).replace('T', ' ')}`}
                  </div>
                </div>

                {c.status === 'PENDING' && (
                  <button className="btn btn-primary btn-sm" onClick={() => markSent(c.id)}>
                    <Send size={12} /> Send
                  </button>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}