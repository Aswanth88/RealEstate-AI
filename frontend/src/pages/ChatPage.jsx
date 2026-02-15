import { useState, useEffect, useRef, useCallback } from 'react'
import { Send, Mic, MicOff, Plus, ArrowLeft, CheckCircle, AlertCircle, Calendar, DollarSign, Home, MapPin, Clock, TrendingUp } from 'lucide-react'
import { api, createChatWS } from '../lib/api'
import ScoreRing from '../components/crm/ScoreRing'

const STAGE_COLORS = {
  INTAKE: '#4f8ef7',
  QUALIFY: '#f5883a',
  CONVERSATION: '#9f7aea',
  BOOKING: '#3ecf8e',
  NURTURE: '#c8a96e',
}

const formatCurrency = (value) => {
  if (!value) return null
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0
  }).format(value)
}

const createCalendarUrl = (appointment) => {
  const start = new Date(appointment.scheduled_at)
  const end = new Date(start.getTime() + (appointment.duration_minutes || 60) * 60000)
  const format = (d) => d.toISOString().replace(/[-:]/g, '').split('.')[0] + 'Z'
  const params = new URLSearchParams({
    action: 'TEMPLATE',
    text: appointment.title || 'Property Viewing',
    dates: `${format(start)}/${format(end)}`,
    details: appointment.notes || '',
    location: appointment.location || '',
  })
  return `https://calendar.google.com/calendar/render?${params.toString()}`
}

export default function ChatPage({ lead: initialLead, navigate }) {
  const [lead, setLead] = useState(initialLead)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [ws, setWs] = useState(null)
  const [convId, setConvId] = useState(null)
  const [connected, setConnected] = useState(false)
  const [recording, setRecording] = useState(false)
  const [stage, setStage] = useState('INTAKE')
  const [confidence, setConfidence] = useState(null)
  const [appointment, setAppointment] = useState(null)
  const [leadScore, setLeadScore] = useState(initialLead?.lead_score || 0)
  const [leadStatus, setLeadStatus] = useState(initialLead?.status || 'NEW')
  const [nextAction, setNextAction] = useState('')
  const [createNew, setCreateNew] = useState(!initialLead)
  const [newName, setNewName] = useState('')
  const [leadId, setLeadId] = useState(initialLead?.id || null)
  const [availableSlots, setAvailableSlots] = useState([])

  const bottomRef = useRef(null)
  const mediaRef = useRef(null)
  const chunksRef = useRef([])
  const connectingRef = useRef(false)

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages])

  const addMessage = useCallback((role, content, agentStage, conf) => {
    setMessages(prev => [...prev, {
      id: Date.now() + Math.random(),
      role, content, agentStage, confidence: conf,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    }])
  }, [])

  const refreshLead = useCallback(async (lid) => {
    try { const l = await api.getLead(lid); setLead(l) } catch (e) {}
  }, [])

  const handleWsMessage = useCallback((data) => {
    console.log('WebSocket message received:', data)
    if (data.type === 'session_started') {
      setConvId(data.conv_id)
      addMessage('agent', `Hi! I'm Alex from Premier Realty Group. I'm here to help you find your perfect property. To get started, could you tell me what brings you here today — are you looking to buy, sell, or rent?`, null, null)
    } else if (data.type === 'agent_response') {
      addMessage('agent', data.content, data.agent_stage, data.confidence)
      if (data.lead_score !== undefined) setLeadScore(data.lead_score)
      if (data.lead_status) setLeadStatus(data.lead_status)
      if (data.next_action) setNextAction(data.next_action)
      if (data.agent_stage) setStage(data.agent_stage)
      if (data.confidence) setConfidence(data.confidence)
      if (data.appointment) {
        setAppointment(data.appointment)
        setAvailableSlots([])
      }
      if (data.booking_slots && data.booking_slots.length > 0) {
        setAvailableSlots(data.booking_slots)
      }
      if (data.crm_updated && leadId) refreshLead(leadId)
    }
    setSending(false)
  }, [leadId, addMessage, refreshLead])

  const connect = useCallback((lid, name) => {
    if (connectingRef.current) {
      console.log('Already connecting, skipping duplicate')
      return null
    }
    connectingRef.current = true

    console.log('Connecting WebSocket for lead:', lid, 'name:', name)
    const socket = createChatWS(lid, handleWsMessage)

    if (!socket) {
      console.error('❌ Failed to create WebSocket')
      connectingRef.current = false
      return null
    }

    socket.onopen = () => {
      console.log('✅ WebSocket opened, sending start_session')
      setConnected(true)
      socket.send(JSON.stringify({ type: 'start_session', channel: 'chat', name }))
      connectingRef.current = false
    }

    socket.onclose = (e) => {
      console.log('🔴 WebSocket closed:', e.code, e.reason)
      setConnected(false)
      setSending(false)
      connectingRef.current = false
    }

    socket.onerror = (e) => {
      console.error('❌ WebSocket error in ChatPage:', e)
      setConnected(false)
      setSending(false)
      connectingRef.current = false
    }

    setWs(socket)
    return socket
  }, [handleWsMessage])

  useEffect(() => {
  if (!leadId) return;
  let isMounted = true;
  const connectWithRetry = () => {
    if (!isMounted || connectingRef.current) return;
    connect(leadId, lead?.name || 'Prospect');
  };
  connectWithRetry();
  return () => {
    isMounted = false;
    // Give time for any pending operations before closing
    setTimeout(() => {
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.close();
      }
      connectingRef.current = false;
    }, 100);
  };
}, [leadId]); // only depend on leadId

  const send = () => {
    if (!input.trim() || !ws || !connected || sending) return
    setSending(true)
    addMessage('user', input)
    ws.send(JSON.stringify({ type: 'message', content: input, channel: 'chat' }))
    setInput('')
  }

  const handleSlotSelect = (slot) => {
    if (!ws || !connected) return
    ws.send(JSON.stringify({ type: 'book', slot: slot.datetime }))
    setAvailableSlots([])
    addMessage('user', `I'd like to book the ${slot.display} slot.`)
  }

  const handleKey = (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() } }

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const mr = new MediaRecorder(stream)
      chunksRef.current = []
      mr.ondataavailable = e => chunksRef.current.push(e.data)
      mr.onstop = async () => {
        const blob = new Blob(chunksRef.current, { type: 'audio/wav' })
        stream.getTracks().forEach(t => t.stop())
        try {
          const { transcript } = await api.transcribeAudio(blob)
          if (transcript) { setInput(transcript) }
        } catch (e) { console.error('Transcription failed', e) }
      }
      mr.start()
      mediaRef.current = mr
      setRecording(true)
    } catch (e) { console.error('Mic error', e) }
  }

  const stopRecording = () => {
    mediaRef.current?.stop()
    setRecording(false)
  }

  const handleCreateAndConnect = async () => {
    if (!newName.trim()) return
    try {
      const res = await api.createLead({ name: newName, channel: 'chat' })
      setLeadId(res.id)
      setLead(res.lead)
      setCreateNew(false)
    } catch (e) {
      console.error('Failed to create lead:', e)
    }
  }

  if (createNew) return (
    <div style={{ height: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', flexDirection: 'column', gap: 20 }}>
      <div className="card animate-fade" style={{ padding: 36, width: 380, textAlign: 'center' }}>
        <div style={{ fontSize: '2.5rem', marginBottom: 12 }}>🏠</div>
        <h2 style={{ marginBottom: 8, color: 'var(--text)' }}>Start a New Conversation</h2>
        <p style={{ color: 'var(--text-3)', fontSize: '0.85rem', marginBottom: 24 }}>Enter the lead's name to begin</p>
        <input placeholder="Prospect's name *" value={newName} onChange={e => setNewName(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && handleCreateAndConnect()} style={{ marginBottom: 14 }} autoFocus />
        <div style={{ display: 'flex', gap: 10 }}>
          <button className="btn btn-ghost" style={{ flex: 1 }} onClick={() => navigate('leads')}>Cancel</button>
          <button className="btn btn-primary" style={{ flex: 1 }} onClick={handleCreateAndConnect} disabled={!newName.trim()}>
            <Plus size={14} /> Start Chat
          </button>
        </div>
      </div>
    </div>
  )

  return (
    <div style={{ height: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Top bar */}
      <div style={{ padding: '14px 24px', background: 'var(--surface)', borderBottom: '1px solid var(--border)', display: 'flex', alignItems: 'center', gap: 16, flexShrink: 0 }}>
        <button className="btn btn-ghost btn-sm" onClick={() => navigate('leads')}><ArrowLeft size={14} /></button>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <div style={{ width: 36, height: 36, borderRadius: '50%', background: 'var(--accent-dim)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1rem', fontWeight: 700, color: 'var(--accent)' }}>
            {(lead?.name || '?')[0].toUpperCase()}
          </div>
          <div>
            <div style={{ fontWeight: 600, color: 'var(--text)' }}>{lead?.name || 'Prospect'}</div>
            <div style={{ fontSize: '0.72rem', color: 'var(--text-3)', fontFamily: 'var(--font-mono)' }}>
              {lead?.channel || 'chat'} · {lead?.location || 'location TBD'}
            </div>
          </div>
        </div>
        <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 16 }}>
          {stage && (
            <span style={{ fontSize: '0.72rem', padding: '3px 10px', borderRadius: 99, background: `${STAGE_COLORS[stage]}22`, color: STAGE_COLORS[stage], border: `1px solid ${STAGE_COLORS[stage]}44`, fontWeight: 600, letterSpacing: '0.05em' }}>
              {stage}
            </span>
          )}
          <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: '0.78rem', color: connected ? 'var(--green)' : 'var(--red)' }}>
            <span className="dot" style={{ background: connected ? 'var(--green)' : 'var(--red)', animation: connected ? 'pulse 2s infinite' : 'none' }} />
            {connected ? 'Connected' : (
              <button className="btn btn-ghost btn-sm" onClick={() => connect(leadId, lead?.name || 'Prospect')} style={{ padding: '2px 6px', fontSize: '0.7rem' }}>
                Reconnect
              </button>
            )}
          </div>
        </div>
      </div>

      <div style={{ flex: 1, display: 'flex', minHeight: 0 }}>
        {/* Chat area */}
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minHeight: 0 }}>
          <div style={{ flex: 1, overflowY: 'auto', padding: '24px 32px', display: 'flex', flexDirection: 'column', gap: 18 }}>
            {messages.length === 0 && (
              <div style={{ textAlign: 'center', color: 'var(--text-3)', marginTop: 60, fontSize: '0.875rem' }}>
                <div style={{ fontSize: '3rem', marginBottom: 12 }}>💬</div>
                Connecting to AI agent…
              </div>
            )}
            {messages.map(msg => (
              <div key={msg.id} className="animate-fade" style={{
                display: 'flex', flexDirection: msg.role === 'user' ? 'row-reverse' : 'row',
                alignItems: 'flex-end', gap: 10, maxWidth: '75%',
                alignSelf: msg.role === 'user' ? 'flex-end' : 'flex-start',
              }}>
                {msg.role === 'agent' && (
                  <div style={{ width: 32, height: 32, borderRadius: '50%', background: 'var(--accent)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '0.8rem', fontWeight: 700, color: '#0c0e13', flexShrink: 0 }}>
                    A
                  </div>
                )}
                <div>
                  <div style={{
                    padding: '12px 16px', borderRadius: msg.role === 'user' ? '18px 18px 4px 18px' : '18px 18px 18px 4px',
                    background: msg.role === 'user' ? 'var(--accent)' : 'var(--card)',
                    color: msg.role === 'user' ? '#0c0e13' : 'var(--text)',
                    border: msg.role === 'agent' ? '1px solid var(--border)' : 'none',
                    fontSize: '0.9rem', lineHeight: 1.55, whiteSpace: 'pre-wrap',
                    fontWeight: msg.role === 'user' ? 500 : 400,
                  }}>
                    {msg.content}
                  </div>
                  <div style={{ display: 'flex', gap: 8, marginTop: 4, alignItems: 'center', justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start' }}>
                    <span style={{ fontSize: '0.68rem', color: 'var(--text-3)' }}>{msg.timestamp}</span>
                    {msg.agentStage && <span style={{ fontSize: '0.65rem', color: STAGE_COLORS[msg.agentStage] || 'var(--text-3)', fontFamily: 'var(--font-mono)' }}>{msg.agentStage}</span>}
                    {msg.confidence != null && (
                      <span style={{ fontSize: '0.65rem', color: msg.confidence >= 0.8 ? 'var(--green)' : 'var(--orange)', fontFamily: 'var(--font-mono)' }}>
                        {(msg.confidence * 100).toFixed(0)}%
                      </span>
                    )}
                  </div>
                </div>
              </div>
            ))}
            {sending && (
              <div style={{ display: 'flex', gap: 10, alignItems: 'flex-end', maxWidth: '60%' }}>
                <div style={{ width: 32, height: 32, borderRadius: '50%', background: 'var(--accent)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '0.8rem', fontWeight: 700, color: '#0c0e13', flexShrink: 0 }}>A</div>
                <div style={{ padding: '12px 20px', background: 'var(--card)', border: '1px solid var(--border)', borderRadius: '18px 18px 18px 4px' }}>
                  <div style={{ display: 'flex', gap: 5, alignItems: 'center' }}>
                    {[0, 1, 2].map(i => (
                      <div key={i} style={{ width: 7, height: 7, borderRadius: '50%', background: 'var(--text-3)', animation: `pulse 1.2s ${i * 0.2}s infinite` }} />
                    ))}
                  </div>
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {/* Available slots */}
          {availableSlots.length > 0 && (
            <div className="animate-fade" style={{ margin: '0 24px 12px', padding: 12, background: 'var(--surface)', borderRadius: 8, border: '1px solid var(--border)' }}>
              <p style={{ marginBottom: 8, fontWeight: 600, fontSize: '0.85rem' }}>Choose a time that works for you:</p>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                {availableSlots.map(slot => (
                  <button
                    key={slot.datetime}
                    className="btn btn-ghost btn-sm"
                    onClick={() => handleSlotSelect(slot)}
                    style={{ marginBottom: 4 }}
                  >
                    {slot.display}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Appointment banner */}
          {appointment && (
            <div
              className="animate-fade"
              style={{
                margin: '0 24px 12px', padding: '12px 18px',
                background: 'var(--green-dim)', border: '1px solid rgba(62,207,142,0.25)',
                borderRadius: 10, display: 'flex', alignItems: 'center', gap: 10,
                cursor: 'pointer', transition: 'background 0.2s',
              }}
              onClick={() => window.open(createCalendarUrl(appointment), '_blank')}
              onMouseEnter={e => e.currentTarget.style.background = 'var(--green-dim)'}
              title="Click to add to Google Calendar"
            >
              <CheckCircle size={16} color="var(--green)" />
              <div>
                <div style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--green)' }}>
                  Appointment Booked – Click to add to calendar
                </div>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-2)' }}>
                  {appointment.display || appointment.scheduled_at?.slice(0,16)} · {appointment.location}
                </div>
              </div>
              <Calendar size={16} color="var(--green)" style={{ marginLeft: 'auto' }} />
            </div>
          )}

          {/* Input bar */}
          <div style={{ padding: '16px 24px', borderTop: '1px solid var(--border)', background: 'var(--surface)', display: 'flex', gap: 10, flexShrink: 0 }}>
            <button
              onClick={recording ? stopRecording : startRecording}
              style={{
                width: 42, height: 42, borderRadius: '50%', border: 'none', cursor: 'pointer',
                background: recording ? 'rgba(240,72,72,0.15)' : 'var(--card)',
                color: recording ? 'var(--red)' : 'var(--text-3)',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                animation: recording ? 'pulse 1s infinite' : 'none',
                flexShrink: 0,
              }}
            >
              {recording ? <MicOff size={17} /> : <Mic size={17} />}
            </button>
            <textarea
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={handleKey}
              placeholder="Type a message or use the mic…"
              rows={1}
              style={{ resize: 'none', flex: 1, borderRadius: 10, padding: '10px 14px', lineHeight: 1.5, maxHeight: 120, overflow: 'auto' }}
            />
            <button
              onClick={send}
              disabled={!input.trim() || !connected || sending}
              className="btn btn-primary"
              style={{ height: 42, width: 42, padding: 0, borderRadius: '50%', flexShrink: 0, display: 'flex', alignItems: 'center', justifyContent: 'center' }}
            >
              <Send size={15} />
            </button>
          </div>
        </div>

        {/* Live CRM panel */}
        <div style={{ width: 280, background: 'var(--surface)', borderLeft: '1px solid var(--border)', overflowY: 'auto', flexShrink: 0 }}>
          <div style={{ padding: '20px 18px' }}>
            <div style={{ fontSize: '0.72rem', fontWeight: 700, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--text-3)', marginBottom: 16 }}>Live CRM</div>

            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 20 }}>
              <div>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-3)', marginBottom: 4 }}>Lead Score</div>
                <div style={{ fontSize: '0.85rem', fontWeight: 600, color: leadStatus === 'HOT' ? 'var(--red)' : leadStatus === 'WARM' ? 'var(--orange)' : 'var(--blue)' }}>{leadStatus}</div>
              </div>
              <ScoreRing score={leadScore} size={64} />
            </div>

            <div className="divider" style={{ marginBottom: 16 }} />

            {[
              { icon: <TrendingUp size={14} />, label: 'Intent', value: lead?.intent },
              { icon: <MapPin size={14} />, label: 'Location', value: lead?.location },
              { icon: <DollarSign size={14} />, label: 'Budget', value: lead?.budget_max > 0 ? `${formatCurrency(lead.budget_min)} – ${formatCurrency(lead.budget_max)}` : null, progress: lead?.budget_max ? 80 : 0 },
              { icon: <Home size={14} />, label: 'Bedrooms', value: lead?.bedrooms > 0 ? `${lead.bedrooms} BR` : null, progress: lead?.bedrooms ? 60 : 0 },
              { icon: <Clock size={14} />, label: 'Timeline', value: lead?.timeline },
              { icon: <DollarSign size={14} />, label: 'Financing', value: lead?.financing },
              { icon: <AlertCircle size={14} />, label: 'Urgency', value: lead?.urgency, progress: lead?.urgency === 'HIGH' ? 100 : lead?.urgency === 'MEDIUM' ? 60 : 30 },
            ].map(({ icon, label, value, progress }) => value ? (
              <div key={label} style={{ marginBottom: 12 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 3 }}>
                  {icon}
                  <div style={{ fontSize: '0.68rem', color: 'var(--text-3)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.08em' }}>
                    {label}
                  </div>
                </div>
                <div style={{ fontSize: '0.82rem', color: 'var(--text)', fontWeight: 500, marginLeft: 20 }}>{value}</div>
                {progress !== undefined && (
                  <div style={{ marginTop: 4, height: 4, background: 'var(--border)', borderRadius: 2, marginLeft: 20 }}>
                    <div style={{ width: `${progress}%`, height: '100%', background: 'var(--accent)', borderRadius: 2 }} />
                  </div>
                )}
              </div>
            ) : null)}

            {nextAction && (
              <>
                <div className="divider" style={{ marginBottom: 14 }} />
                <div style={{ marginBottom: 4, fontSize: '0.68rem', color: 'var(--text-3)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.08em' }}>Next Action</div>
                <div style={{ fontSize: '0.8rem', color: 'var(--accent)', lineHeight: 1.5 }}>{nextAction}</div>
              </>
            )}

            {lead?.objections?.length > 0 && (
              <>
                <div className="divider" style={{ margin: '14px 0' }} />
                <div style={{ marginBottom: 8, fontSize: '0.68rem', color: 'var(--text-3)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.08em' }}>Objections</div>
                {lead.objections.map((o, i) => (
                  <div key={i} style={{ fontSize: '0.78rem', color: 'var(--orange)', marginBottom: 4, display: 'flex', gap: 6 }}>
                    <AlertCircle size={12} style={{ flexShrink: 0, marginTop: 2 }} /> {o}
                  </div>
                ))}
              </>
            )}

            {confidence != null && (
              <>
                <div className="divider" style={{ margin: '14px 0' }} />
                <div style={{ fontSize: '0.68rem', color: 'var(--text-3)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: 6 }}>AI Confidence</div>
                <div style={{ height: 6, background: 'var(--border)', borderRadius: 99 }}>
                  <div style={{ height: '100%', width: `${confidence * 100}%`, background: confidence >= 0.8 ? 'var(--green)' : 'var(--orange)', borderRadius: 99, transition: 'width 0.4s ease' }} />
                </div>
                <div style={{ fontSize: '0.72rem', color: 'var(--text-3)', marginTop: 4, fontFamily: 'var(--font-mono)' }}>{(confidence * 100).toFixed(1)}%</div>
              </>
            )}

            <div className="divider" style={{ margin: '14px 0' }} />
            <button className="btn btn-ghost btn-sm" style={{ width: '100%' }} onClick={() => navigate('lead-detail', lead)}>
              View Full Profile
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}