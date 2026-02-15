import { useState } from 'react'
import { api } from '../lib/api'
import { useNavigate } from 'react-router-dom'

export default function RenterSearch() {
  const [query, setQuery] = useState('')
  const [filters, setFilters] = useState({ max_price: '', min_bedrooms: '' })
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  const search = async () => {
    setLoading(true)
    try {
      const res = await api.post('/properties/search', {
        query,
        max_price: filters.max_price ? parseInt(filters.max_price) : undefined,
        min_bedrooms: filters.min_bedrooms ? parseInt(filters.min_bedrooms) : undefined
      })
      setResults(res)
    } catch (e) {
      console.error('Search failed', e)
    } finally {
      setLoading(false)
    }
  }

  const startChat = (property) => {
    navigate('/chat', { state: { propertyId: property.metadata.id, propertyAddress: property.metadata.address } })
  }

  return (
    <div style={{ padding: '32px 36px' }}>
      <h1 style={{ fontFamily: 'var(--font-display)', fontSize: '2rem', marginBottom: 24 }}>Find Your Dream Home</h1>

      <div className="card" style={{ padding: 24, marginBottom: 32 }}>
        <div style={{ display: 'flex', gap: 12, alignItems: 'flex-end', flexWrap: 'wrap' }}>
          <div style={{ flex: 2 }}>
            <label style={{ fontSize: '0.8rem', color: 'var(--text-3)', display: 'block', marginBottom: 4 }}>Search (e.g. "3BR in Austin under $500k")</label>
            <input value={query} onChange={e => setQuery(e.target.value)} placeholder="e.g. 3BR in Austin under $500k" />
          </div>
          <div style={{ width: 150 }}>
            <label style={{ fontSize: '0.8rem', color: 'var(--text-3)', display: 'block', marginBottom: 4 }}>Max Price ($)</label>
            <input value={filters.max_price} onChange={e => setFilters({...filters, max_price: e.target.value})} placeholder="500000" />
          </div>
          <div style={{ width: 120 }}>
            <label style={{ fontSize: '0.8rem', color: 'var(--text-3)', display: 'block', marginBottom: 4 }}>Min Bedrooms</label>
            <input value={filters.min_bedrooms} onChange={e => setFilters({...filters, min_bedrooms: e.target.value})} placeholder="2" />
          </div>
          <button className="btn btn-primary" onClick={search} disabled={loading}>Search</button>
        </div>
      </div>

      {loading && <div style={{ textAlign: 'center', padding: 40 }}>Searching...</div>}

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(350px, 1fr))', gap: 16 }}>
        {results.map((r, idx) => (
          <div key={idx} className="card animate-fade" style={{ padding: 20 }}>
            <h3 style={{ fontSize: '1.1rem', marginBottom: 8 }}>{r.metadata.address}</h3>
            <p>💰 ${r.metadata.price?.toLocaleString()}</p>
            <p>🛏️ {r.metadata.bedrooms} BR | 🛁 {r.metadata.bathrooms} BA</p>
            <p>📐 {r.metadata.sqft} sqft</p>
            <p style={{ fontSize: '0.9rem', color: 'var(--text-2)', marginBottom: 12 }}>{r.document.substring(0, 120)}...</p>
            <button className="btn btn-primary btn-sm" onClick={() => startChat(r)}>Ask AI about this property</button>
          </div>
        ))}
      </div>
    </div>
  )
}