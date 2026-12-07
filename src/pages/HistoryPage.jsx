import { useEffect, useState } from 'react';
import { api } from '../services/api';

const categoryOptions = [
  'Product Quality', 'Damaged Product', 'Delivery Delay', 'Packaging Issue', 'Payment Issue',
  'Refund Issue', 'Customer Service', 'Wrong Product', 'Return or Replacement Issue', 'Pricing Issue',
  'Abusive Language', 'Vulgar or Offensive Content', 'Insulting Comments', 'Harassment',
  'Cyberbullying', 'Hate Speech', 'Threats', 'Spam', 'Potentially Harmful Content',
];

function formatDate(value) {
  if (!value) return 'Date unavailable';
  const parsed = new Date(value.replace(' ', 'T'));
  return Number.isNaN(parsed.getTime()) ? value : new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' }).format(parsed);
}

function formatIssues(value) {
  if (Array.isArray(value)) return value.join(', ');
  try {
    const parsed = JSON.parse(value || '[]');
    return Array.isArray(parsed) ? parsed.join(', ') : String(value || '');
  } catch {
    return String(value || '');
  }
}

export default function HistoryPage() {
  const [rows, setRows] = useState([]);
  const [filters, setFilters] = useState({ sort: 'newest' });
  const [error, setError] = useState('');

  const updateFilter = (key, value) => {
    setFilters((current) => ({ ...current, [key]: value || undefined }));
  };

  useEffect(() => {
    let active = true;
    api.history(filters)
      .then((data) => {
        if (active) setRows(data);
        if (active) setError('');
      })
      .catch((err) => {
        if (active) setError(err.message || 'Could not load analysis history');
      });
    return () => { active = false; };
  }, [filters]);

  return (
    <div className="page-block">
      <h2>Analysis History</h2>
      {error && <div className="error-box">{error}</div>}

      <div className="filters-row">
        <label>Search comment<input type="search" placeholder="Search comment text" value={filters.search || ''} onChange={(e) => updateFilter('search', e.target.value)} /></label>
        <label>Domain<select value={filters.domain || ''} onChange={(e) => updateFilter('domain', e.target.value)}><option value="">All domains</option><option value="shopping">Shopping</option><option value="social">Social media</option></select></label>
        <label>Sentiment<select value={filters.sentiment || ''} onChange={(e) => updateFilter('sentiment', e.target.value)}><option value="">All sentiments</option><option value="Negative">Negative</option><option value="Non-Negative">Non-Negative</option></select></label>
        <label>Emotion<select value={filters.emotion || ''} onChange={(e) => updateFilter('emotion', e.target.value)}><option value="">All emotions</option>{['Anger', 'Disappointment', 'Sadness', 'Frustration', 'Fear', 'Not reliably detected', 'No negative emotion detected'].map((emotion) => <option key={emotion}>{emotion}</option>)}</select></label>
        <label>Severity<select value={filters.severity || ''} onChange={(e) => updateFilter('severity', e.target.value)}><option value="">All severities</option>{['Low', 'Medium', 'High', 'Critical'].map((severity) => <option key={severity}>{severity}</option>)}</select></label>
        <label>Issue category<select value={filters.category || ''} onChange={(e) => updateFilter('category', e.target.value)}><option value="">All categories</option>{categoryOptions.map((category) => <option key={category}>{category}</option>)}</select></label>
        <label>Date<input type="date" value={filters.date || ''} onChange={(e) => updateFilter('date', e.target.value)} /></label>
        <label>Sort<select value={filters.sort} onChange={(e) => updateFilter('sort', e.target.value)}><option value="newest">Newest first</option><option value="oldest">Oldest first</option></select></label>
      </div>

      <div className="table-wrap">
        <table className="data-table history-table">
          <thead>
            <tr>
              <th>Comment</th>
              <th>Domain</th>
              <th>Sentiment</th>
              <th>Emotion</th>
              <th>Intensity</th>
              <th>Category / Issues</th>
              <th>Severity</th>
              <th>Confidence</th>
              <th>Explanation</th>
              <th>Response</th>
              <th>Review status</th>
              <th>Date</th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 && <tr><td colSpan="12"><div className="table-empty-state"><strong>No matching analyses</strong><span>Try changing or clearing one or more filters.</span></div></td></tr>}
            {rows.map((item) => (
              <tr key={item.id}>
                <td>{item.comment}</td>
                <td>{item.domain === 'social' ? 'Social media' : 'Shopping'}</td>
                <td><span className={`table-badge ${item.sentiment === 'Negative' ? 'negative' : 'non-negative'}`}>{item.sentiment}</span></td>
                <td>{item.emotion}</td>
                <td>{item.intensity}</td>
                <td>{item.category || formatIssues(item.issues) || 'No Specific Issue Detected'}</td>
                <td>{item.severity}</td>
                <td>{Number(item.confidence).toFixed(2)}%</td>
                <td>{item.explanation}</td>
                <td>{item.response}</td>
                <td><span className={`status-badge status-${item.review_status}`}>{item.review_status?.replaceAll('_', ' ')}</span></td>
                <td><time dateTime={item.created_at?.replace(' ', 'T')}>{formatDate(item.created_at)}</time></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
