import { useState, useEffect } from 'react'
import { api } from '../lib/api'

export default function OwnerDashboard({ ownerId }) {
  const [properties, setProperties] = useState([])
  const [newProp, setNewProp] = useState({
    address: '',
    price: '',
    bedrooms: '',
    bathrooms: '',
    sqft: '',
    description: ''
  })

  useEffect(() => {
    api.get(`/owners/${ownerId}/properties`).then(setProperties)
  }, [ownerId])

  const addProperty = async () => {
  const payload = {
    address: newProp.address,
    price: newProp.price ? parseInt(newProp.price, 10) : null,
    bedrooms: newProp.bedrooms ? parseInt(newProp.bedrooms, 10) : null,
    bathrooms: newProp.bathrooms ? parseFloat(newProp.bathrooms) : null,
    sqft: newProp.sqft ? parseInt(newProp.sqft, 10) : null,
    description: newProp.description || null,
  };

  try {
    const res = await api.post(`/owners/${ownerId}/properties`, payload);
    setProperties([...properties, res]);
    setNewProp({ address: '', price: '', bedrooms: '', bathrooms: '', sqft: '', description: '' });
  } catch (error) {
    console.error('Failed to add property:', error);
    alert('Failed to add property. Check console.');
  }
};

  const updateStatus = async (propId, status) => {
    await api.patch(`/owners/properties/${propId}?status=${status}`)
    setProperties(properties.map(p => p.id === propId ? { ...p, status } : p))
  }

  return (
    <div style={{ padding: '32px 36px' }}>
      <h1 style={{ fontFamily: 'var(--font-display)', fontSize: '2rem', marginBottom: 24 }}>My Properties</h1>

      <div className="card" style={{ padding: 24, marginBottom: 32 }}>
        <h3 style={{ marginBottom: 16 }}>Add New Property</h3>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
          <input placeholder="Address *" value={newProp.address} onChange={e => setNewProp({...newProp, address: e.target.value})} />
          <input placeholder="Price ($)" value={newProp.price} onChange={e => setNewProp({...newProp, price: e.target.value})} />
          <input placeholder="Bedrooms" value={newProp.bedrooms} onChange={e => setNewProp({...newProp, bedrooms: e.target.value})} />
          <input placeholder="Bathrooms" value={newProp.bathrooms} onChange={e => setNewProp({...newProp, bathrooms: e.target.value})} />
          <input placeholder="Sq Ft" value={newProp.sqft} onChange={e => setNewProp({...newProp, sqft: e.target.value})} />
        </div>
        <textarea placeholder="Description" value={newProp.description} onChange={e => setNewProp({...newProp, description: e.target.value})} rows={3} style={{ marginTop: 16, width: '100%' }} />
        <button className="btn btn-primary" onClick={addProperty} style={{ marginTop: 16 }}>Add Property</button>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: 16 }}>
        {properties.map(p => (
          <div key={p.id} className="card" style={{ padding: 20 }}>
            <h3 style={{ fontSize: '1.1rem', marginBottom: 8 }}>{p.address}</h3>
            <p>💰 ${p.price?.toLocaleString()}</p>
            <p>🛏️ {p.bedrooms} BR | 🛁 {p.bathrooms} BA</p>
            <p>📐 {p.sqft} sqft</p>
            <p style={{ fontSize: '0.9rem', color: 'var(--text-2)' }}>{p.description}</p>
            <div style={{ marginTop: 12, display: 'flex', gap: 8 }}>
              <span className={`badge ${p.status === 'available' ? 'badge-booked' : 'badge-warm'}`}>{p.status}</span>
              {p.status === 'available' && (
                <button className="btn btn-ghost btn-sm" onClick={() => updateStatus(p.id, 'pending')}>Mark Pending</button>
              )}
              {p.status === 'pending' && (
                <button className="btn btn-ghost btn-sm" onClick={() => updateStatus(p.id, 'rented')}>Mark Rented</button>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}