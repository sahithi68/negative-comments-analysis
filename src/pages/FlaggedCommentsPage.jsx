import { useEffect, useState } from 'react';
import { api } from '../services/api';

const categories = [
  'Product Quality', 'Damaged Product', 'Delivery Delay', 'Packaging Issue', 'Payment Issue', 'Refund Issue',
  'Customer Service', 'Wrong Product', 'Return or Replacement Issue', 'Pricing Issue', 'Abusive Language',
  'Vulgar or Offensive Content', 'Insulting Comments', 'Harassment', 'Cyberbullying', 'Hate Speech', 'Threats', 'Spam',
];

const statusLabel = (status) => status === 'under_review' || status === 'reviewed' ? 'Reviewed' : status?.replaceAll('_', ' ');

function formatIssues(value) {
  if (Array.isArray(value)) return value.join(', ');
  try {
    const parsed = JSON.parse(value || '[]');
    return Array.isArray(parsed) ? parsed.join(', ') : String(value || '');
  } catch {
    return String(value || '');
  }
}

function formatDate(value) {
  if (!value) return 'Date unavailable';
  const parsed = new Date(value.replace(' ', 'T'));
  return Number.isNaN(parsed.getTime()) ? value : new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' }).format(parsed);
}

export default function FlaggedCommentsPage() {
  const [items, setItems] = useState([]);
  const [error, setError] = useState('');
  const [filters, setFilters] = useState({});
  const [corrections, setCorrections] = useState({});
  const [busyId, setBusyId] = useState(null);
  const token = localStorage.getItem('admin_token') || '';

  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const data = await api.flaggedComments(token, filters);
        if (active) setItems(data);
        if (active) setError('');
      } catch (err) {
        if (active) setError(err.message || 'Could not load flagged comments');
      }
    };
    load();
    return () => { active = false; };
  }, [token, filters]);

  const act = async (item, correct, action, status) => {
    if (!token) {
      setError('Please sign in as an administrator to save review feedback.');
      return;
    }
    if (busyId != null) return;
    setBusyId(item.id);
    setError('');
    const correction = corrections[item.id] || {};
    try {
      await api.submitReview({
        analysis_id: item.id,
        correct,
        admin_action: action,
        review_status: status,
        corrected_sentiment: action === 'Mark Incorrect' ? correction.sentiment || (item.sentiment === 'Negative' ? 'Non-Negative' : 'Negative') : null,
        corrected_category: action === 'Mark Incorrect' ? correction.category || null : null,
      }, token);
      setItems((current) => current.map((row) => row.id === item.id ? {
        ...row,
        review_status: status,
        review_correct: correct == null ? row.review_correct : Number(correct),
        last_admin_action: action,
        corrected_sentiment: action === 'Mark Incorrect' ? correction.sentiment || (item.sentiment === 'Negative' ? 'Non-Negative' : 'Negative') : row.corrected_sentiment,
        corrected_category: action === 'Mark Incorrect' ? correction.category || null : row.corrected_category,
      } : row));
    } catch (err) {
      setError(err.message || 'Could not save review feedback');
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="page-block">
      <h2>Flagged Comments</h2>
      <p className="page-lede">Negative predictions and comments that need a human decision. Corrections are stored for future dataset review; they do not trigger automatic retraining.</p>
      {error && <div className="error-box">{error}</div>}
      <div className="filters-row">
        <label>Domain<select value={filters.domain || ''} onChange={(e) => setFilters((current) => ({ ...current, domain: e.target.value || undefined }))}><option value="">All domains</option><option value="shopping">Shopping</option><option value="social">Social media</option></select></label>
        <label>Severity<select value={filters.severity || ''} onChange={(e) => setFilters((current) => ({ ...current, severity: e.target.value || undefined }))}><option value="">All severities</option>{['Low', 'Medium', 'High', 'Critical'].map((value) => <option key={value}>{value}</option>)}</select></label>
        <label>Category<select value={filters.category || ''} onChange={(e) => setFilters((current) => ({ ...current, category: e.target.value || undefined }))}><option value="">All categories</option>{categories.map((value) => <option key={value}>{value}</option>)}</select></label>
        <label>Review status<select value={filters.review_status || ''} onChange={(e) => setFilters((current) => ({ ...current, review_status: e.target.value || undefined }))}><option value="">All statuses</option>{['pending', 'reviewed', 'correct', 'incorrect', 'resolved'].map((value) => <option key={value} value={value}>{statusLabel(value)}</option>)}</select></label>
      </div>
      <div className="table-wrap">
        <table className="data-table flagged-table">
          <thead>
            <tr>
              <th>Comment</th>
              <th>Domain</th>
              <th>Sentiment</th>
              <th>Emotion</th>
              <th>Intensity</th>
              <th>Category</th>
              <th>Severity</th>
              <th>Confidence</th>
              <th>Explanation</th>
              <th>Review status</th>
              <th>Date</th>
              <th>Correction</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {items.length === 0 && (
              <tr><td colSpan="13"><div className="table-empty-state"><strong>No matching comments</strong><span>No negative or review-required records match these filters.</span></div></td></tr>
            )}
            {items.map((item) => (
              <tr key={item.id}>
                <td className="comment-cell">{item.comment}</td>
                <td>{item.domain === 'social' ? 'Social media' : 'Shopping'}</td>
                <td><span className={`table-badge ${item.sentiment === 'Negative' ? 'negative' : 'non-negative'}`}>{item.sentiment}</span></td>
                <td>{item.emotion}</td>
                <td>{item.intensity}</td>
                <td>{item.category || formatIssues(item.issues) || 'No Specific Issue Detected'}</td>
                <td>{item.severity}</td>
                <td>{Number(item.confidence).toFixed(2)}%</td>
                <td>{item.explanation}</td>
                <td><span className={`status-badge status-${item.review_status}`}>{statusLabel(item.review_status)}</span>
                  {item.last_admin_action && <small className="review-detail">{item.last_admin_action}{item.corrected_sentiment ? ` → ${item.corrected_sentiment}` : ''}</small>}
                </td>
                <td><time dateTime={item.created_at?.replace(' ', 'T')}>{formatDate(item.created_at)}</time></td>
                <td className="correction-cell">
                  <select aria-label={`Corrected sentiment for comment ${item.id}`} value={corrections[item.id]?.sentiment || (item.sentiment === 'Negative' ? 'Non-Negative' : 'Negative')} onChange={(e) => setCorrections((current) => ({ ...current, [item.id]: { ...current[item.id], sentiment: e.target.value } }))}>
                    <option>Negative</option><option>Non-Negative</option>
                  </select>
                  <input aria-label={`Corrected category for comment ${item.id}`} placeholder="Optional corrected category" value={corrections[item.id]?.category || ''} onChange={(e) => setCorrections((current) => ({ ...current, [item.id]: { ...current[item.id], category: e.target.value } }))} />
                </td>
                <td>
                  <div className="inline-actions">
                    <button disabled={busyId != null} onClick={() => act(item, null, 'Review', 'reviewed')}>Review</button>
                    <button disabled={busyId != null} onClick={() => act(item, true, 'Mark Correct', 'correct')}>Mark Correct</button>
                    <button disabled={busyId != null} onClick={() => act(item, false, 'Mark Incorrect', 'incorrect')}>Mark Incorrect</button>
                    <button disabled={busyId != null} onClick={() => act(item, null, 'Resolve', 'resolved')}>Resolve</button>
                    <button disabled={busyId != null} onClick={() => act(item, null, 'Keep Pending', 'pending')}>Keep Pending</button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
