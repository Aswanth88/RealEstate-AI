import { useState, useEffect } from 'react'
import { api } from '../lib/api'
import { Calendar } from 'lucide-react'

export default function AppointmentsPage({ navigate }) {
  const [appts, setAppts] = useState([])
  const [loading, setLoading] = useState(true)

  const load = () =>
    api.getAppointments()
      .then(setAppts)
      .catch(console.error)
      .finally(() => setLoading(false))

  useEffect(() => { load() }, [])

  const statusColor = {
    CONFIRMED: 'var(--green)',
    PENDING: 'var(--orange)',
    RESCHEDULED: 'var(--blue)',
    CANCELLED: 'var(--red)',
  }

  const handleConfirm = (id) =>
    api.updateAppointment(id, { status: 'CONFIRMED' }).then(load)

  const handleCancel = (id) =>
    api.updateAppointment(id, { status: 'CANCELLED' }).then(load)

  return (
    <div style={{ padding: '32px 36px' }}>
      <h2 style={{
        marginBottom: 24,
        fontFamily: 'var(--font-display)',
        fontSize: '1.8rem',
        fontStyle: 'italic',
        color: 'var(--text)',
      }}>
        Appointments
      </h2>

      {loading ? (
        <div style={{ color: 'var(--text-3)', padding: 40, textAlign: 'center' }}>Loading…</div>
      ) : appts.length === 0 ? (
        <div style={{ textAlign: 'center', padding: 60, color: 'var(--text-3)' }}>
          <Calendar size={40} style={{ marginBottom: 12, opacity: 0.4 }} />
          <div>No appointments yet</div>
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: 16 }}>
          {appts.map(a => (
            <div
              key={a.id}
              className="card animate-fade"
              style={{ padding: 20, borderLeft: `3px solid ${statusColor[a.status] || 'var(--border)'}` }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 10 }}>
                <div style={{ fontWeight: 600, color: 'var(--text)', fontSize: '0.9rem' }}>{a.title}</div>
                {/* FIXED: template literal */}
                <span className={`badge ${a.status === 'CONFIRMED' ? 'badge-booked' : 'badge-warm'}`}>
                  {a.status}
                </span>
              </div>
              <div style={{ fontSize: '0.82rem', color: 'var(--text-2)', marginBottom: 4 }}>
                👤 {a.lead_name}
              </div>
              <div style={{ fontSize: '0.82rem', color: 'var(--text-2)', marginBottom: 4 }}>
                📅 {a.scheduled_at?.slice(0, 16).replace('T', ' ')}
              </div>
              <div style={{ fontSize: '0.82rem', color: 'var(--text-2)', marginBottom: 4 }}>
                📍 {a.location}
              </div>
              {a.property_address && (
                <div style={{ fontSize: '0.78rem', color: 'var(--text-3)' }}>
                  🏠 {a.property_address}
                </div>
              )}
              {a.notes && (
                <div style={{ fontSize: '0.75rem', color: 'var(--text-3)', marginTop: 6, fontStyle: 'italic' }}>
                  {a.notes}
                </div>
              )}
              <div style={{ display: 'flex', gap: 8, marginTop: 14 }}>
                {a.status !== 'CONFIRMED' && (
                  <button
                    className="btn btn-ghost btn-sm"
                    style={{ flex: 1 }}
                    onClick={() => handleConfirm(a.id)}
                  >
                    Confirm
                  </button>
                )}
                {a.status !== 'CANCELLED' && (
                  <button
                    className="btn btn-ghost btn-sm"
                    style={{ flex: 1, color: 'var(--red)' }}
                    onClick={() => handleCancel(a.id)}
                  >
                    Cancel
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}