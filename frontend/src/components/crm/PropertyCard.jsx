// components/PropertyCard.jsx
import { Home, MapPin, Maximize, DollarSign, Calendar } from 'lucide-react';

export default function PropertyCard({ property }) {
  const meta = property.metadata || {};
  const amenities = meta.amenities || [];
  const displayAmenities = amenities.slice(0, 3).join(' · ');
  
  return (
    <div className="card" style={{ padding: 16, width: 280, flexShrink: 0 }}>
      {meta.image_url && (
        <img 
          src={meta.image_url} 
          alt={meta.title || meta.address}
          style={{ width: '100%', height: 160, objectFit: 'cover', borderRadius: 8, marginBottom: 12 }}
        />
      )}
      <div style={{ marginBottom: 8 }}>
        <div style={{ fontWeight: 600, fontSize: '1rem', color: 'var(--text)' }}>
          {meta.title || meta.address || 'Property'}
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 4, color: 'var(--text-3)', fontSize: '0.8rem' }}>
          <MapPin size={12} /> {meta.address || meta.neighborhood || 'Location TBD'}
        </div>
      </div>
      
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px 12px', marginBottom: 12 }}>
        <div><DollarSign size={12} style={{ display: 'inline', marginRight: 4 }} />${meta.price?.toLocaleString()}</div>
        <div><Maximize size={12} /> {meta.sqft?.toLocaleString()} sqft</div>
        <div><Home size={12} /> {meta.bedrooms} BR / {meta.bathrooms} BA</div>
        <div><Calendar size={12} /> {meta.year_built || 'N/A'}</div>
      </div>
      
      {displayAmenities && (
        <div style={{ fontSize: '0.75rem', color: 'var(--text-2)', marginBottom: 8 }}>
          {displayAmenities}
        </div>
      )}
      
      <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
        <button className="btn btn-primary btn-sm" style={{ flex: 1 }}>View Details</button>
        <button className="btn btn-ghost btn-sm" style={{ flex: 1 }}>Schedule Tour</button>
      </div>
    </div>
  );
}