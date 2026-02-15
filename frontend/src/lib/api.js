const BASE = 'http://localhost:8000/api'

async function req(method, path, body) {
  const r = await fetch(`${BASE}${path}`, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!r.ok) throw new Error(`${method} ${path} → ${r.status}`)
  return r.json()
}

export const api = {
  get: (path) => req('GET', path),
  post: (path, data) => req('POST', path, data),
  patch: (path, data) => req('PATCH', path, data),
  delete: (path) => req('DELETE', path),
  getLeads: () => req('GET', '/leads/'),
  getLead: (id) => req('GET', `/leads/${id}`),
  createLead: (data) => req('POST', '/leads/', data),
  updateLead: (id, data) => req('PATCH', `/leads/${id}`, data),
  deleteLead: (id) => req('DELETE', `/leads/${id}`),
  getLeadConversations: (id) => req('GET', `/leads/${id}/conversations`),
  getLeadAppointments: (id) => req('GET', `/leads/${id}/appointments`),
  getLeadAudit: (id) => req('GET', `/leads/${id}/audit`),
  triggerNurture: (id) => req('POST', `/leads/${id}/nurture`),
  triggerReengagement: (id) => req('POST', `/leads/${id}/reengagement`),
  getMarketUpdate: (id) => req('GET', `/leads/${id}/market-update`),
  getAppointments: () => req('GET', '/appointments/'),
  updateAppointment: (id, data) => req('PATCH', `/appointments/${id}`, data),
  getCampaigns: () => req('GET', '/campaigns/'),
  markCampaignSent: (id) => req('PATCH', `/campaigns/${id}/send`),
  getDashboard: () => req('GET', '/analytics/dashboard'),
  getStats: () => req('GET', '/analytics/stats'),
  getAuditLog: () => req('GET', '/analytics/audit'),
  health: () => fetch('/health').then(r => r.json()),
  transcribeAudio: async (blob) => {
    const fd = new FormData()
    fd.append('file', blob, 'audio.wav')
    const r = await fetch('/api/transcribe', { method: 'POST', body: fd })
    if (!r.ok) throw new Error('Transcription failed')
    return r.json()
  },
  addProperty: (data) => req('POST', '/properties/', data),
  searchProperties: (query, filters) => req('POST', '/properties/search', { query, ...filters }),
}

export function createChatWS(leadId, onMessage) {
  console.log('Creating WebSocket for lead:', leadId)
  
  if (!leadId) {
    console.error('❌ No leadId provided')
    return null
  }
  
  const ws = new WebSocket(`ws://localhost:8000/ws/chat/${leadId}`)
  
  ws.onopen = () => {
    console.log('✅ WebSocket connected for lead:', leadId)
  }
  
  ws.onmessage = (e) => {
    console.log('WS message received:', e.data)
    try {
      onMessage(JSON.parse(e.data))
    } catch (err) {
      console.error('Failed to parse WS message:', err)
    }
  }
  
  ws.onerror = (e) => {
    console.error('❌ WS error for lead:', leadId, e)
  }
  
  ws.onclose = (e) => {
    console.log('WS closed:', e.code, e.reason)
  }
  
  return ws
}