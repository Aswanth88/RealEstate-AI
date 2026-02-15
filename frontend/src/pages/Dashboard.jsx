import { useState, useEffect } from 'react'
import { Users, Calendar, Send, TrendingUp, Activity, ArrowUpRight } from 'lucide-react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts'
import { api } from '../lib/api'
import LeadCard from '../components/crm/LeadCard'
import ScoreRing from '../components/crm/ScoreRing'

const formatStatus = (status) => {
  return status
    .toLowerCase()
    .replace(/_/g, ' ')
    .replace(/\b\w/g, c => c.toUpperCase())
}

export default function Dashboard({ navigate }) {
  const [data, setData] = useState(null)
  const [leads, setLeads] = useState([])
  const [loading, setLoading] = useState(true)

  const load = async () => {
    try {
      const [d, l] = await Promise.all([api.getDashboard(), api.getLeads()])
      setData(d); setLeads(l.slice(0, 8))
    } catch (e) { console.error(e) }
    finally { setLoading(false) }
  }

  useEffect(() => { load(); const t = setInterval(load, 15000); return () => clearInterval(t) }, [])

  if (loading) return <div className="flex items-center justify-center" style={{ height: '100vh', color: 'var(--text-3)' }}>Loading dashboard…</div>

  const stats = data?.stats || {}
  const PIE_COLORS = { HOT: '#f04848', WARM: '#f5883a', NEW: '#4f8ef7', CONTACTED: '#9f7aea', APPOINTMENT_SET: '#3ecf8e', COLD: '#5c6580' }
  const pieData = Object.entries(stats.by_status || {}).map(([k, v]) => ({ name: k, value: v, color: PIE_COLORS[k] || '#5c6580' }))
  const intentData = Object.entries(stats.intent_distribution || {}).map(([k, v]) => ({ name: k, count: v }))

  const statCards = [
    { label: 'Total Leads', value: stats.total_leads || 0, icon: Users, color: 'var(--blue)', sub: `${stats.hot_leads || 0} hot` },
    { label: 'Avg Lead Score', value: `${stats.avg_lead_score || 0}`, icon: TrendingUp, color: 'var(--accent)', sub: 'out of 100' },
    { label: 'Appointments', value: stats.appointments_confirmed || 0, icon: Calendar, color: 'var(--green)', sub: 'confirmed' },
    { label: 'Campaigns', value: stats.campaigns_sent || 0, icon: Send, color: 'var(--purple)', sub: 'sent' },
    { label: 'Conversations', value: stats.total_conversations || 0, icon: Activity, color: 'var(--orange)', sub: 'total' },
  ]

  return (
    <div style={{ padding: '32px 36px', maxWidth: 1400 }}>
      <div style={{ marginBottom: 32 }}>
        <h1 style={{ fontFamily: 'var(--font-display)', fontSize: '2rem', color: 'var(--text)', fontStyle: 'italic' }}>
          Intelligence Dashboard
        </h1>
        <p style={{ color: 'var(--text-3)', marginTop: 4, fontSize: '0.875rem' }}>
          Real-time lead pipeline & AI agent performance
        </p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: 16, marginBottom: 28 }}>
        {statCards.map(({ label, value, icon: Icon, color, sub }) => (
          <div key={label} className="card animate-fade" style={{ padding: 20 }}>
            <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between' }}>
              <div>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-3)', fontWeight: 500, marginBottom: 8, textTransform: 'uppercase', letterSpacing: '0.06em' }}>{label}</div>
                <div style={{ fontSize: '2rem', fontWeight: 700, color: 'var(--text)', lineHeight: 1 }}>{value}</div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-3)', marginTop: 4 }}>{sub}</div>
              </div>
              <div style={{ width: 38, height: 38, borderRadius: 10, background: `${color}18`, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <Icon size={18} color={color} />
              </div>
            </div>
          </div>
        ))}
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 20, marginBottom: 28 }}>
        <div className="card" style={{ padding: 22 }}>
          <div style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-2)', marginBottom: 16 }}>Lead Status</div>
          {pieData.length > 0 ? (
            <>
              <ResponsiveContainer width="100%" height={140}>
                <PieChart>
                  <Pie data={pieData} cx="50%" cy="50%" innerRadius={38} outerRadius={60} dataKey="value" paddingAngle={3}>
                    {pieData.map((d, i) => <Cell key={i} fill={d.color} stroke="none" />)}
                  </Pie>
                  <Tooltip contentStyle={{ background: 'var(--card)', border: '1px solid var(--border)', borderRadius: 8, fontSize: 12 }} />
                </PieChart>
              </ResponsiveContainer>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px 14px', marginTop: 8 }}>
                {pieData.map(d => (
                  <div key={d.name} style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
                    <span style={{ width: 8, height: 8, borderRadius: 2, background: d.color, display: 'inline-block' }} />
                    <span style={{ fontSize: '0.72rem', color: 'var(--text-2)' }}>
                      {formatStatus(d.name)} ({d.value})
                    </span>
                  </div>
                ))}
              </div>
            </>
          ) : <div style={{ height: 140, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-3)', fontSize: '0.85rem' }}>No data yet</div>}
        </div>

        <div className="card" style={{ padding: 22 }}>
          <div style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-2)', marginBottom: 16 }}>Intent Distribution</div>
          {intentData.length > 0 ? (
            <ResponsiveContainer width="100%" height={160}>
              <BarChart data={intentData} barSize={28}>
                <XAxis dataKey="name" tick={{ fill: 'var(--text-3)', fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fill: 'var(--text-3)', fontSize: 11 }} axisLine={false} tickLine={false} width={24} />
                <Tooltip contentStyle={{ background: 'var(--card)', border: '1px solid var(--border)', borderRadius: 8, fontSize: 12 }} cursor={{ fill: 'var(--card-hover)' }} />
                <Bar dataKey="count" fill="var(--accent)" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : <div style={{ height: 160, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-3)', fontSize: '0.85rem' }}>No intents recorded yet</div>}
        </div>

        <div className="card" style={{ padding: 22 }}>
          <div style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-2)', marginBottom: 14 }}>Lead Temperature</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {[
              { label: '🔥 Hot', count: stats.hot_leads || 0, color: '#f04848', max: Math.max(1, stats.total_leads) },
              { label: '☀️ Warm', count: stats.warm_leads || 0, color: 'var(--orange)', max: Math.max(1, stats.total_leads) },
              { label: '🧊 Cold', count: stats.cold_leads || 0, color: 'var(--blue)', max: Math.max(1, stats.total_leads) },
            ].map(({ label, count, color, max }) => (
              <div key={label}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 5 }}>
                  <span style={{ fontSize: '0.8rem', color: 'var(--text-2)' }}>{label}</span>
                  <span style={{ fontSize: '0.8rem', fontWeight: 600, color }}>{count}</span>
                </div>
                <div style={{ height: 6, background: 'var(--surface)', borderRadius: 99 }}>
                  <div style={{ height: '100%', width: `${(count / max) * 100}%`, background: color, borderRadius: 99, transition: 'width 0.6s ease' }} />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
          <h3 style={{ color: 'var(--text-2)', fontWeight: 600 }}>Recent Leads</h3>
          <button className="btn btn-ghost btn-sm" onClick={() => navigate('leads')}>
            View all <ArrowUpRight size={13} />
          </button>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(340px, 1fr))', gap: 14 }}>
          {leads.length === 0
            ? <div style={{ color: 'var(--text-3)', fontSize: '0.875rem', gridColumn: '1/-1', padding: '32px', textAlign: 'center' }}>
              No leads yet. Start a live chat to create your first lead.
            </div>
            : leads.map(lead => <LeadCard key={lead.id} lead={lead} navigate={navigate} />)}
        </div>
      </div>
    </div>
  )
}