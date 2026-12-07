import { useMemo, useState } from 'react';
import { api } from '../services/api';

const domainMeta = {
  shopping: {
    title: 'Shopping Analysis',
    placeholder: 'Enter your product review or complaint...',
    accent: 'shopping',
  },
  social: {
    title: 'Social Media Analysis',
    placeholder: 'Paste a comment or post for moderation analysis...',
    accent: 'social',
  },
};

export default function AnalysisPage({ domain }) {
  const [comment, setComment] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const meta = useMemo(() => domainMeta[domain] || domainMeta.shopping, [domain]);

  const submitAnalysis = async (event) => {
    event.preventDefault();
    if (loading) return;
    if (!comment.trim()) {
      setError('Please enter a comment before analyzing.');
      return;
    }

    setLoading(true);
    setError('');
    try {
      const data = domain === 'shopping' ? await api.analyzeShopping(comment) : await api.analyzeSocial(comment);
      setResult(data);
    } catch (err) {
      setError(err.message || 'The analysis request failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="analysis-page">
      <div className="panel">
        <h2>{meta.title}</h2>
        <p className="analysis-intro">Paste one comment for sentiment and issue analysis.</p>
        <form onSubmit={submitAnalysis}>
          <label className="field-label" htmlFor={`${domain}-comment`}>Comment or review</label>
          <textarea
            id={`${domain}-comment`}
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            placeholder={meta.placeholder}
            rows={9}
            maxLength={5000}
            aria-describedby={`${domain}-character-count`}
            required
          />
          <div className="input-footer">
            <span id={`${domain}-character-count`}>{comment.length} / 5000</span>
            <button type="submit" disabled={loading || !comment.trim()}>
              {loading ? <><span className="button-spinner" aria-hidden="true" />Analyzing...</> : 'Analyze comment'}
            </button>
          </div>
        </form>
        {error && <div className="error-box">{error}</div>}
      </div>

      {result && (
        <div className={`result-card ${meta.accent} ${result.sentiment === 'Negative' ? 'is-negative' : 'is-positive'}`} aria-live="polite">
          <div className="result-header">
            <span className={`sentiment-badge ${result.sentiment === 'Negative' ? 'negative' : 'non-negative'}`}>
              {result.sentiment === 'Negative' ? 'Negative' : 'Non-Negative'}
            </span>
            <span className={`severity-badge severity-${result.severity?.toLowerCase()}`}>Severity: {result.severity}</span>
          </div>

          <h3>{result.sentiment === 'Negative' ? 'Negative comment' : 'Non-Negative comment'}</h3>
          <blockquote>{result.comment}</blockquote>
          {result.uncertain && <p className="uncertain-notice" role="status">Uncertain prediction. Manual review recommended.</p>}

          <div className="result-grid">
            <div><strong>Emotion:</strong> {result.emotion}</div>
            <div><strong>Intensity:</strong> {result.intensity}</div>
            <div><strong>Model confidence:</strong> {Number(result.confidence).toFixed(2)}%</div>
            <div><strong>Emotion confidence:</strong> {result.emotion_confidence == null ? 'Not applicable' : `${Number(result.emotion_confidence).toFixed(2)}%`}</div>
            <div><strong>Severity:</strong> {result.severity}</div>
            <div><strong>Review status:</strong> {result.review_status}</div>
          </div>

          <div className="detail-block">
            <h4>{domain === 'social' ? 'Content issues' : 'Shopping issues'}</h4>
            {result.issues?.length > 0
              ? <ul className="issue-list">{result.issues.map((issue) => <li key={issue}>{issue}</li>)}</ul>
              : <p>No Specific Issue Detected</p>}
          </div>

          {result.important_phrases?.length > 0 && (
            <div className="detail-block">
              <h4>Important Phrases</h4>
              <ul>
                {result.important_phrases.map((phrase, index) => <li key={`${phrase}-${index}`}><mark>"{phrase}"</mark></li>)}
              </ul>
            </div>
          )}

          <div className="detail-block">
            <h4>Explanation</h4>
            <p>{result.explanation}</p>
          </div>

          <div className={`detail-block response-box ${domain === 'social' && result.issues?.length ? 'moderation-notice' : ''}`}>
            <h4>{domain === 'social' ? 'Moderation recommendation' : 'Suggested response'}</h4>
            <p>{result.response}</p>
          </div>
          <p className="result-disclaimer">Automated predictions can be incorrect. Review the original context before acting.</p>
        </div>
      )}
    </div>
  );
}
