import { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../services/api';

export default function ModelPerformancePage() {
  const [metrics, setMetrics] = useState(null);

  useEffect(() => {
    const load = async () => {
      try {
        const data = await api.modelMetrics(localStorage.getItem('admin_token'));
        setMetrics(data);
      } catch (err) {
        console.error(err);
      }
    };
    load();
  }, []);

  if (!metrics) return <div className="empty-state">Loading model performance...</div>;
  const percent = (value) => value == null ? 'Calculation error' : `${(Number(value) * 100).toFixed(2)}%`;
  const comparisonResults = (metrics.comparison?.results || []).map((result) => ({
    ...result,
    precision: result.precision ?? result.negative_precision,
    recall: result.recall ?? result.negative_recall,
    f1_score: result.f1_score ?? result.negative_f1,
  }));
  const bestResult = comparisonResults.reduce(
    (best, result) => result.f1_score > best.f1_score ? result : best,
    comparisonResults[0],
  );
  const bestMetrics = bestResult ? {
    accuracy: bestResult.accuracy,
    precision: bestResult.precision,
    recall: bestResult.recall,
    f1_score: bestResult.f1_score,
  } : null;

  return (
    <div className="page-block">
      <h2>Model Performance</h2>
      <p className="metrics-context">Sentiment metrics come from a separate held-out test dataset ({metrics.sentiment?.test_size ?? 'unknown'} examples). These are model evaluation results, not live application statistics.</p>
      <div className="stats-grid compact">
        <div className="stat-card"><span>Accuracy</span><strong>{percent(metrics.sentiment?.accuracy)}</strong></div>
        <div className="stat-card"><span>Weighted precision</span><strong>{percent(metrics.sentiment?.precision)}</strong></div>
        <div className="stat-card"><span>Weighted recall</span><strong>{percent(metrics.sentiment?.recall)}</strong></div>
        <div className="stat-card"><span>Weighted F1-score</span><strong>{percent(metrics.sentiment?.f1)}</strong></div>
      </div>

      <section className="comparison-section">
        <div className="comparison-heading">
          <div>
            <h3>Model Comparison Metrics</h3>
            <p>{metrics.comparison ? `${metrics.comparison.dataset_size.toLocaleString()} Kaggle reviews; ${metrics.comparison.test_size.toLocaleString()} held out for evaluation.` : 'No Kaggle comparison has been run yet.'}</p>
          </div>
          {metrics.comparison && <span>{metrics.comparison.rating_mapping}</span>}
        </div>
        {comparisonResults.length ? (
          <>
            <div className="model-recommendation">
              <strong>Best Performing Model: {bestResult.model}</strong>
              <span>{metrics.comparison.recommendation_reason}</span>
            </div>
            <div className="stats-grid compact">
              <div className="stat-card"><span>Accuracy</span><strong>{percent(bestMetrics.accuracy)}</strong></div>
              <div className="stat-card"><span>Precision</span><strong>{percent(bestMetrics.precision)}</strong></div>
              <div className="stat-card"><span>Recall</span><strong>{percent(bestMetrics.recall)}</strong></div>
              <div className="stat-card"><span>F1-score</span><strong>{percent(bestMetrics.f1_score)}</strong></div>
            </div>
            <div className="comparison-chart">
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={comparisonResults} margin={{ top: 12, right: 12, left: 4, bottom: 8 }}>
                  <CartesianGrid stroke="#e4e9e5" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="model" label={{ value: 'ML Models', position: 'insideBottom', offset: -2 }} tick={{ fill: '#435149', fontSize: 13 }} />
                  <YAxis domain={[0, 1]} label={{ value: 'Score (%)', angle: -90, position: 'insideLeft' }} tickFormatter={(value) => `${Math.round(value * 100)}%`} tick={{ fill: '#657168', fontSize: 12 }} />
                  <Tooltip formatter={(value) => `${(Number(value) * 100).toFixed(1)}%`} />
                  <Legend />
                  <Bar dataKey="accuracy" name="Accuracy" fill="#278c68" radius={[3, 3, 0, 0]} />
                  <Bar dataKey="precision" name="Precision" fill="#5287a5" radius={[3, 3, 0, 0]} />
                  <Bar dataKey="recall" name="Recall" fill="#d5a23d" radius={[3, 3, 0, 0]} />
                  <Bar dataKey="f1_score" name="F1-Score" fill="#dc704f" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <h3>Model comparison metrics</h3>
            <div className="table-wrap">
              <table className="confusion-table">
                <thead><tr><th>Model</th><th>Accuracy</th><th>Precision</th><th>Recall</th><th>F1-score</th></tr></thead>
                <tbody>{comparisonResults.map((result) => (
                  <tr key={result.model}><th>{result.model}</th><td>{percent(result.accuracy)}</td><td>{percent(result.precision)}</td><td>{percent(result.recall)}</td><td>{percent(result.f1_score)}</td></tr>
                ))}</tbody>
              </table>
            </div>
            <h3>Model confusion matrices</h3>
            {comparisonResults.every((result) => result.confusion_matrix) ? (
              <div className="metrics-lower-grid">
                {comparisonResults.map((result) => (
                  <div className="matrix-box" key={result.model}>
                    <h3>{result.model}</h3>
                    <div className="table-wrap">
                      <table className="confusion-table">
                        <thead><tr><th>Actual / predicted</th><th>Non-Negative</th><th>Negative</th></tr></thead>
                        <tbody>
                          <tr><th>Non-Negative</th><td>True Negative: {result.confusion_matrix[0][0]}</td><td>False Positive: {result.confusion_matrix[0][1]}</td></tr>
                          <tr><th>Negative</th><td>False Negative: {result.confusion_matrix[1][0]}</td><td>True Positive: {result.confusion_matrix[1][1]}</td></tr>
                        </tbody>
                      </table>
                    </div>
                  </div>
                ))}
              </div>
            ) : <p className="comparison-empty">Confusion matrix calculation failed. Check backend model-comparison output for details.</p>}
            <p className="comparison-caption">{metrics.comparison.evaluation} Source: {metrics.comparison.source}</p>
          </>
        ) : (
          <div className="comparison-empty">Run the Kaggle comparison from the backend to populate this chart.</div>
        )}
      </section>

      <h3>Negative-class detection</h3>
      <div className="stats-grid compact">
        <div className="stat-card"><span>Precision</span><strong>{percent(metrics.sentiment?.negative_class?.precision)}</strong><small>Among predicted Negative comments</small></div>
        <div className="stat-card"><span>Recall</span><strong>{percent(metrics.sentiment?.negative_class?.recall)}</strong><small>Negative examples correctly found</small></div>
        <div className="stat-card"><span>F1-score</span><strong>{percent(metrics.sentiment?.negative_class?.f1)}</strong><small>{metrics.sentiment?.negative_class?.support ?? 0} Negative test examples</small></div>
      </div>

      <div className="metrics-lower-grid">
        <div className="matrix-box">
          <h3>Sentiment confusion matrix</h3>
          <p className="matrix-caption">Rows are actual labels; columns are predicted labels.</p>
          <div className="table-wrap">
            <table className="confusion-table"><thead><tr><th>Actual / predicted</th>{metrics.sentiment?.labels?.map((label) => <th key={label}>{label}</th>)}</tr></thead>
              <tbody>{metrics.sentiment?.labels?.map((label, row) => <tr key={label}><th>{label}</th>{metrics.sentiment?.confusion_matrix?.[row]?.map((value, column) => <td key={`${row}-${column}`}>{value}</td>)}</tr>)}</tbody>
            </table>
          </div>
        </div>
        <div className="emotion-evaluation">
          <h3>Emotion classifier</h3>
          <p>{metrics.emotion?.note || 'Emotion predictions are shown in the analysis results.'}</p>
        </div>
      </div>
      <p className="metrics-note">{metrics.note}</p>
    </div>
  );
}
