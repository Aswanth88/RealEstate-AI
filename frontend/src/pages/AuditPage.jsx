import { useState, useEffect } from 'react'
import { api } from '../lib/api'

export default function AuditPage() {
  const [logs, setLogs] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.getAuditLog().then(setLogs).catch(console.error).finally(() => setLoading(false))
  }, [])

  return (
    <div style={{ padding: '32px 36px' }}>
      <h2 style={{ marginBottom: 24, fontFamily: 'var(--font-display)', fontSize: '1.8rem', fontStyle: 'italic', color: 'var(--text)' }}>Audit Trail</h2>
      <p style={{ color: 'var(--text-3)', fontSize: '0.85rem', marginBottom: 20 }}>Full decision log — every AI action, model, confidence score, and reasoning</p>
      {loading ? <div style={{ color: 'var(--text-3)', padding: 40, textAlign: 'center' }}>Loading…</div>
        : logs.length === 0 ? <div style={{ color: 'var(--text-3)', padding: 40, textAlign: 'center' }}>No audit logs yet</div>
        : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {logs.map(log => (
              <div key={log.id} className="card animate-fade" style={{ padding: 16 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12 }}>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginBottom: 6 }}>
                      <span className="tag">{log.action}</span>
                      <span style={{ fontSize: '0.75rem', color: 'var(--text-3)' }}>{log.agent_name}</span>
                      <span className="tag" style={{ fontFamily: 'var(--font-mono)', fontSize: '0.7rem' }}>{log.model_used}</span>
                    </div>
                    {log.output_summary && <div style={{ fontSize: '0.82rem', color: 'var(--text-2)', lineHeight: 1.5, marginBottom: 4 }}>{log.output_summary}</div>}
                    {log.reasoning && <div style={{ fontSize: '0.75rem', color: 'var(--text-3)', fontStyle: 'italic' }}>{log.reasoning}</div>}
                  </div>
                  <div style={{ textAlign: 'right', flexShrink: 0 }}>
                    {log.confidence_score > 0 && (
                      <div style={{
                        fontSize: '0.82rem', fontFamily: 'var(--font-mono)', fontWeight: 700,
                        color: log.confidence_score >= 0.8 ? 'var(--green)' : 'var(--orange)',
                        marginBottom: 4,
                      }}>{(log.confidence_score * 100).toFixed(0)}%</div>
                    )}
                    <div style={{ fontSize: '0.68rem', color: 'var(--text-3)', fontFamily: 'var(--font-mono)' }}>{log.timestamp?.slice(0, 19).replace('T', ' ')}</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
    </div>
  )
}
