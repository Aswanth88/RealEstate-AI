import { useState, useEffect } from 'react'
import { useLocation, useParams } from 'react-router-dom'
import { ArrowLeft, MessageSquare, Calendar, Send, Activity, RefreshCw, TrendingUp, Zap, FileAudio, Upload, X } from 'lucide-react'
import { api } from '../lib/api'
import ScoreRing from '../components/crm/ScoreRing'

const TABS = ['Overview', 'Conversations', 'Appointments', 'Campaigns', 'Audit']

export default function LeadDetailPage({ navigate }) {
  const location = useLocation()
  const { id } = useParams()
  const passedLead = location.state?.lead

  const [lead, setLead] = useState(passedLead || null)
  const [tab, setTab] = useState('Overview')
  const [convs, setConvs] = useState([])
  const [appts, setAppts] = useState([])
  const [audit, setAudit] = useState([])
  const [campaigns, setCampaigns] = useState([])
  const [loading, setLoading] = useState(false)
  const [marketUpdate, setMarketUpdate] = useState('')
  const [loadingMarket, setLoadingMarket] = useState(false)

  // Call analysis state
  const [showCallModal, setShowCallModal] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [callInsights, setCallInsights] = useState(null)
  const [selectedFile, setSelectedFile] = useState(null)

  // Fetch lead if not provided via state
  useEffect(() => {
    if (!lead && id) {
      api.getLead(id).then(setLead).catch(console.error)
    }
  }, [id, lead])

  const reload = async () => {
    if (!lead?.id) return
    setLoading(true)
    try {
      const [l, c, a, au] = await Promise.all([
        api.getLead(lead.id),
        api.getLeadConversations(lead.id),
        api.getLeadAppointments(lead.id),
        api.getLeadAudit(lead.id),
      ])
      setLead(l); setConvs(c); setAppts(a); setAudit(au)
    } catch (e) { console.error(e) }
    setLoading(false)
  }

  useEffect(() => { if (lead?.id) reload() }, [lead?.id])

  const loadMarket = async () => {
    setLoadingMarket(true)
    try { const r = await api.getMarketUpdate(lead.id); setMarketUpdate(r.content) } catch (e) {}
    setLoadingMarket(false)
  }

  const triggerNurture = async () => {
    await api.triggerNurture(lead.id)
    alert('Nurture sequence scheduled!')
  }

  // Handle call analysis
  const handleAnalyzeCall = async () => {
  if (!selectedFile) return
  setUploading(true)
  const formData = new FormData()
  formData.append('file', selectedFile)

  // Build URL with lead_id as query param
  const url = lead?.id ? `/api/call/analyze?lead_id=${lead.id}` : '/api/call/analyze'

  try {
    const res = await fetch(url, {
      method: 'POST',
      body: formData
    })
      const data = await res.json()
      setCallInsights(data)
      // Optionally refresh lead data to show updated notes
      if (lead?.id) api.getLead(lead.id).then(setLead)
    } catch (err) {
      console.error(err)
      alert('Analysis failed')
    } finally {
      setUploading(false)
    }
  }

  if (!lead) return <div style={{ padding: 40, color: 'var(--text-3)' }}>Loading lead...</div>

  const score = lead.lead_score || 0

  // Helper to safely render any value
  const renderValue = (value) => {
    if (value === null || value === undefined) return ''
    if (typeof value === 'object') return JSON.stringify(value)
    return value
  }

  return (
    <div style={{ padding: '28px 36px', maxWidth: 1100 }}>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 20, marginBottom: 28 }}>
        <button className="btn btn-ghost btn-sm" onClick={() => navigate('leads')}><ArrowLeft size={14} /></button>
        <div style={{ flex: 1 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 14, marginBottom: 8 }}>
            <div style={{ width: 52, height: 52, borderRadius: '50%', background: 'var(--accent-dim)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1.4rem', fontWeight: 700, color: 'var(--accent)' }}>
              {(lead.name || '?')[0].toUpperCase()}
            </div>
            <div>
              <h2 style={{ color: 'var(--text)', fontFamily: 'var(--font-display)', fontSize: '1.7rem', fontStyle: 'italic' }}>{lead.name}</h2>
              <div style={{ display: 'flex', gap: 8, marginTop: 4 }}>
                <span className={`badge ${score >= 70 ? 'badge-hot' : score >= 40 ? 'badge-warm' : 'badge-cold'}`}>{lead.status}</span>
                {lead.intent && <span className="badge badge-accent">{lead.intent}</span>}
                {lead.urgency && lead.urgency !== 'LOW' && <span className="badge" style={{ background: 'var(--orange-dim)', color: 'var(--orange)', border: '1px solid rgba(245,136,58,0.25)' }}>{lead.urgency}</span>}
              </div>
            </div>
          </div>
          <div style={{ display: 'flex', gap: 10 }}>
            <button className="btn btn-primary btn-sm" onClick={() => navigate('chat', lead)}><MessageSquare size={13} /> Live Chat</button>
            <button className="btn btn-ghost btn-sm" onClick={triggerNurture}><Send size={13} /> Nurture</button>
            <button className="btn btn-ghost btn-sm" onClick={reload}><RefreshCw size={13} /></button>
            {/* Call Analysis Button */}
            <button className="btn btn-ghost btn-sm" onClick={() => setShowCallModal(true)}>
              <FileAudio size={13} /> Analyze Call
            </button>
          </div>
        </div>
        <ScoreRing score={score} size={80} />
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: 2, borderBottom: '1px solid var(--border)', marginBottom: 24 }}>
        {TABS.map(t => (
          <button key={t} onClick={() => setTab(t)} style={{
            padding: '8px 18px', border: 'none', cursor: 'pointer', background: 'transparent',
            color: tab === t ? 'var(--accent)' : 'var(--text-3)',
            borderBottom: tab === t ? '2px solid var(--accent)' : '2px solid transparent',
            fontFamily: 'var(--font-body)', fontSize: '0.875rem', fontWeight: tab === t ? 600 : 400,
            transition: 'all 0.15s', marginBottom: -1,
          }}>{t}</button>
        ))}
      </div>

      {/* Tab: Overview */}
      {tab === 'Overview' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20 }}>
          {/* Profile */}
          <div className="card" style={{ padding: 22 }}>
            <div style={{ fontSize: '0.72rem', fontWeight: 700, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--text-3)', marginBottom: 16 }}>Lead Profile</div>
            {[
              ['Phone', lead.phone], ['Email', lead.email], ['Channel', lead.channel],
              ['Location', lead.location], ['Budget', lead.budget_max > 0 ? `$${lead.budget_min?.toLocaleString() || 0} – $${lead.budget_max?.toLocaleString()}` : null],
              ['Bedrooms', lead.bedrooms > 0 ? `${lead.bedrooms} BR` : null],
              ['Property Type', lead.property_type], ['Timeline', lead.timeline],
              ['Motivation', lead.motivation], ['Financing', lead.financing],
            ].filter(([, v]) => v).map(([k, v]) => (
              <div key={k} style={{ display: 'flex', gap: 12, paddingBottom: 10, marginBottom: 10, borderBottom: '1px solid var(--border)' }}>
                <span style={{ fontSize: '0.78rem', color: 'var(--text-3)', width: 90, flexShrink: 0, fontWeight: 500 }}>{k}</span>
                <span style={{ fontSize: '0.85rem', color: 'var(--text)', wordBreak: 'break-all' }}>{renderValue(v)}</span>
              </div>
            ))}
          </div>

          {/* Intelligence */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            {lead.next_action && (
              <div className="card" style={{ padding: 18, borderLeft: '3px solid var(--accent)' }}>
                <div style={{ fontSize: '0.68rem', fontWeight: 700, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--accent)', marginBottom: 8 }}>Next Best Action</div>
                <div style={{ fontSize: '0.88rem', color: 'var(--text)', lineHeight: 1.5 }}>{renderValue(lead.next_action)}</div>
              </div>
            )}

            {lead.objections?.length > 0 && (
              <div className="card" style={{ padding: 18 }}>
                <div style={{ fontSize: '0.68rem', fontWeight: 700, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--orange)', marginBottom: 10 }}>Objections Raised</div>
                {lead.objections.map((o, i) => (
                  <div key={i} style={{ fontSize: '0.82rem', color: 'var(--text-2)', marginBottom: 6, paddingLeft: 10, borderLeft: '2px solid var(--orange)' }}>{renderValue(o)}</div>
                ))}
              </div>
            )}

            {lead.risk_flags?.length > 0 && (
              <div className="card" style={{ padding: 18 }}>
                <div style={{ fontSize: '0.68rem', fontWeight: 700, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--red)', marginBottom: 10 }}>Risk Flags</div>
                {lead.risk_flags.map((r, i) => (
                  <div key={i} style={{ fontSize: '0.82rem', color: 'var(--text-2)', marginBottom: 6, paddingLeft: 10, borderLeft: '2px solid var(--red)' }}>{renderValue(r)}</div>
                ))}
              </div>
            )}

            {lead.competitor_mentions?.length > 0 && (
              <div className="card" style={{ padding: 18 }}>
                <div style={{ fontSize: '0.68rem', fontWeight: 700, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--purple)', marginBottom: 10 }}>Competitor Mentions</div>
                {lead.competitor_mentions.map((c, i) => (
                  <span key={i} className="tag" style={{ marginRight: 6, marginBottom: 6, display: 'inline-block' }}>{renderValue(c)}</span>
                ))}
              </div>
            )}

            <div className="card" style={{ padding: 18 }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 10 }}>
                <div style={{ fontSize: '0.68rem', fontWeight: 700, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--text-3)' }}>AI Market Update</div>
                <button className="btn btn-ghost btn-sm" onClick={loadMarket} disabled={loadingMarket}>
                  <Zap size={12} /> {loadingMarket ? 'Generating…' : 'Generate'}
                </button>
              </div>
              {marketUpdate ? (
                <div style={{ fontSize: '0.82rem', color: 'var(--text-2)', lineHeight: 1.7, whiteSpace: 'pre-wrap' }}>{marketUpdate}</div>
              ) : (
                <div style={{ fontSize: '0.82rem', color: 'var(--text-3)', fontStyle: 'italic' }}>Click Generate for a personalized market update for {lead.location || 'this lead'}</div>
              )}
            </div>
          </div>

          {/* Notes */}
          {lead.notes && (
            <div className="card" style={{ padding: 18, gridColumn: '1/-1' }}>
              <div style={{ fontSize: '0.68rem', fontWeight: 700, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--text-3)', marginBottom: 10 }}>Notes</div>
              <div style={{ fontSize: '0.85rem', color: 'var(--text-2)', whiteSpace: 'pre-wrap', lineHeight: 1.7 }}>{renderValue(lead.notes)}</div>
            </div>
          )}
        </div>
      )}

      {/* Tab: Conversations */}
      {tab === 'Conversations' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {convs.length === 0
            ? <div style={{ color: 'var(--text-3)', textAlign: 'center', padding: 40 }}>No conversations yet</div>
            : convs.map(c => (
              <div key={c.id} className="card" style={{ padding: 20 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 12 }}>
                  <div>
                    <span className="tag" style={{ marginRight: 8 }}>{c.channel}</span>
                    <span className="tag">{c.sentiment}</span>
                  </div>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-3)', fontFamily: 'var(--font-mono)' }}>{c.started_at?.slice(0, 19).replace('T', ' ')}</div>
                </div>
                {c.summary && <div style={{ fontSize: '0.85rem', color: 'var(--text-2)', marginBottom: 12, lineHeight: 1.6 }}>{c.summary}</div>}
                {c.action_items?.length > 0 && (
                  <div>
                    <div style={{ fontSize: '0.72rem', color: 'var(--text-3)', fontWeight: 600, marginBottom: 6, textTransform: 'uppercase', letterSpacing: '0.08em' }}>Action Items</div>
                    {c.action_items.map((a, i) => (
                      <div key={i} style={{ fontSize: '0.8rem', color: 'var(--accent)', marginBottom: 3 }}>→ {renderValue(a)}</div>
                    ))}
                  </div>
                )}
                <div style={{ marginTop: 12, fontSize: '0.72rem', color: 'var(--text-3)', fontFamily: 'var(--font-mono)' }}>
                  {Array.isArray(c.transcript) ? c.transcript.length : 0} turns
                </div>
              </div>
            ))}
        </div>
      )}

      {/* Tab: Appointments */}
      {tab === 'Appointments' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {appts.length === 0
            ? <div style={{ color: 'var(--text-3)', textAlign: 'center', padding: 40 }}>No appointments scheduled</div>
            : appts.map(a => (
              <div key={a.id} className="card" style={{ padding: 20, borderLeft: `3px solid ${a.status === 'CONFIRMED' ? 'var(--green)' : a.status === 'RESCHEDULED' ? 'var(--orange)' : 'var(--border)'}` }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
                  <div style={{ fontWeight: 600, color: 'var(--text)' }}>{a.title}</div>
                  <span className={`badge ${a.status === 'CONFIRMED' ? 'badge-booked' : 'badge-warm'}`}>{a.status}</span>
                </div>
                <div style={{ fontSize: '0.85rem', color: 'var(--text-2)' }}>📅 {a.scheduled_at?.slice(0, 16).replace('T', ' ')}</div>
                <div style={{ fontSize: '0.85rem', color: 'var(--text-2)' }}>📍 {a.location}</div>
                {a.property_address && <div style={{ fontSize: '0.85rem', color: 'var(--text-2)' }}>🏠 {a.property_address}</div>}
                {a.notes && <div style={{ fontSize: '0.78rem', color: 'var(--text-3)', marginTop: 8 }}>{a.notes}</div>}
              </div>
            ))}
        </div>
      )}

      {/* Tab: Audit */}
      {tab === 'Audit' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          {audit.length === 0
            ? <div style={{ color: 'var(--text-3)', textAlign: 'center', padding: 40 }}>No audit logs</div>
            : audit.map(a => (
              <div key={a.id} className="card" style={{ padding: 14 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                  <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                    <span className="tag">{a.action}</span>
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-3)' }}>{a.agent_name}</span>
                  </div>
                  <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
                    {a.confidence_score > 0 && (
                      <span style={{ fontSize: '0.72rem', fontFamily: 'var(--font-mono)', color: a.confidence_score >= 0.8 ? 'var(--green)' : 'var(--orange)' }}>
                        {(a.confidence_score * 100).toFixed(0)}%
                      </span>
                    )}
                    <span style={{ fontSize: '0.7rem', color: 'var(--text-3)', fontFamily: 'var(--font-mono)' }}>{a.timestamp?.slice(0, 19).replace('T', ' ')}</span>
                  </div>
                </div>
                {a.output_summary && <div style={{ fontSize: '0.78rem', color: 'var(--text-2)', lineHeight: 1.5 }}>{a.output_summary}</div>}
                {a.reasoning && <div style={{ fontSize: '0.75rem', color: 'var(--text-3)', marginTop: 4, fontStyle: 'italic' }}>{a.reasoning}</div>}
              </div>
            ))}
        </div>
      )}

      {tab === 'Campaigns' && (
        <div style={{ color: 'var(--text-3)', textAlign: 'center', padding: 40 }}>
          <div style={{ fontSize: '2rem', marginBottom: 10 }}>📧</div>
          <div>Campaigns are managed globally.</div>
          <button className="btn btn-ghost btn-sm" style={{ marginTop: 16 }} onClick={() => navigate('campaigns')}>Go to Campaigns</button>
        </div>
      )}

      {/* Call Analysis Modal */}
      {showCallModal && (
        <div style={{
          position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)', zIndex: 100,
          display: 'flex', alignItems: 'center', justifyContent: 'center'
        }} onClick={() => setShowCallModal(false)}>
          <div className="card" style={{ padding: 28, width: 500, maxWidth: '90%' }} onClick={e => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
              <h3 style={{ color: 'var(--text)' }}>Analyze Recorded Call</h3>
              <button className="btn btn-ghost btn-sm" onClick={() => setShowCallModal(false)}><X size={16} /></button>
            </div>

            {!callInsights ? (
              <>
                <p style={{ color: 'var(--text-2)', marginBottom: 16 }}>
                  Upload an audio file (WAV, MP3) of a sales call. The AI will transcribe it and extract insights.
                </p>
                <div style={{
                  border: '2px dashed var(--border)', borderRadius: 8, padding: 20,
                  textAlign: 'center', marginBottom: 16
                }}>
                  <input
                    type="file"
                    accept="audio/*"
                    onChange={(e) => setSelectedFile(e.target.files[0])}
                    style={{ display: 'none' }}
                    id="call-upload"
                  />
                  <label htmlFor="call-upload" style={{ cursor: 'pointer' }}>
                    <Upload size={32} color="var(--accent)" />
                    <div style={{ marginTop: 8, color: 'var(--text-2)' }}>
                      {selectedFile ? selectedFile.name : 'Click to select audio file'}
                    </div>
                  </label>
                </div>
                <div style={{ display: 'flex', gap: 10, justifyContent: 'flex-end' }}>
                  <button className="btn btn-ghost" onClick={() => setShowCallModal(false)}>Cancel</button>
                  <button
                    className="btn btn-primary"
                    disabled={!selectedFile || uploading}
                    onClick={handleAnalyzeCall}
                  >
                    {uploading ? 'Processing...' : 'Analyze'}
                  </button>
                </div>
              </>
            ) : (
              <div>
                <h4 style={{ marginBottom: 12 }}>Call Insights</h4>
                <div style={{ marginBottom: 16 }}>
                  <strong>Summary:</strong>
                  <p style={{ color: 'var(--text-2)', marginTop: 4 }}>{callInsights.summary}</p>
                </div>
                <div style={{ marginBottom: 12 }}>
                  <strong>Sentiment:</strong> <span className="tag">{callInsights.sentiment}</span>
                </div>
                {callInsights.objections?.length > 0 && (
                  <div style={{ marginBottom: 12 }}>
                    <strong>Objections:</strong>
                    <ul style={{ marginTop: 4, paddingLeft: 20 }}>
                      {callInsights.objections.map((o, i) => <li key={i} style={{ color: 'var(--orange)' }}>{o}</li>)}
                    </ul>
                  </div>
                )}
                {callInsights.competitor_mentions?.length > 0 && (
                  <div style={{ marginBottom: 12 }}>
                    <strong>Competitor Mentions:</strong>
                    <div>{callInsights.competitor_mentions.join(', ')}</div>
                  </div>
                )}
                {callInsights.risk_flags?.length > 0 && (
                  <div style={{ marginBottom: 12 }}>
                    <strong>Risk Flags:</strong>
                    <ul style={{ marginTop: 4, paddingLeft: 20 }}>
                      {callInsights.risk_flags.map((r, i) => <li key={i} style={{ color: 'var(--red)' }}>{r}</li>)}
                    </ul>
                  </div>
                )}
                {callInsights.action_items?.length > 0 && (
                  <div style={{ marginBottom: 12 }}>
                    <strong>Action Items:</strong>
                    <ul style={{ marginTop: 4, paddingLeft: 20 }}>
                      {callInsights.action_items.map((a, i) => <li key={i} style={{ color: 'var(--accent)' }}>→ {a}</li>)}
                    </ul>
                  </div>
                )}
                <div style={{ marginTop: 20, textAlign: 'right' }}>
                  <button className="btn btn-primary" onClick={() => {
                    setShowCallModal(false)
                    setCallInsights(null)
                    setSelectedFile(null)
                    // Optionally refresh lead data
                    if (lead?.id) api.getLead(lead.id).then(setLead)
                  }}>Done</button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}