import { useEffect, useState } from 'react';
import { BarChart, Bar, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../services/api';

export default function AdminDashboardPage() {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const data = await api.dashboardStats(localStorage.getItem('admin_token'));
        if (active) setStats(data);
        if (active) setError('');
      } catch (err) {
        if (active) setError(err.message || 'Dashboard data unavailable');
      }
    };
    load();
    const interval = window.setInterval(() => load(true), 15000);
    const refreshOnFocus = () => { if (document.visibilityState === 'visible') load(); };
    document.addEventListener('visibilitychange', refreshOnFocus);
    return () => {
      active = false;
      window.clearInterval(interval);
      document.removeEventListener('visibilitychange', refreshOnFocus);
    };
  }, []);

  if (!stats) {
    return <div className="empty-state">{error ? <div className="error-box">{error}</div> : 'Loading dashboard...'}</div>;
  }

  const chart = (title, data, key, fill, options = {}) => (
    <section className="chart-card" aria-label={title}>
      <h3>{title}</h3>
      {data?.length ? (
        <ResponsiveContainer width="100%" height={options.height || 240}>
          <BarChart data={data} margin={{ top: 8, right: 12, bottom: options.rotate ? 42 : 4, left: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e7ece8" />
            <XAxis dataKey={key} interval={0} angle={options.rotate ? -25 : 0} textAnchor={options.rotate ? 'end' : 'middle'} height={options.rotate ? 70 : 32} tick={{ fontSize: 11 }} />
            <YAxis allowDecimals={false} width={36} tick={{ fontSize: 11 }} />
            <Tooltip />
            <Bar dataKey="count" fill={fill} radius={[3, 3, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      ) : <p className="chart-empty">No data recorded yet.</p>}
    </section>
  );

  return (
    <div className="admin-page">
      <h2>Admin Dashboard</h2>
      {error && <div className="error-box">{error}</div>}

      <div className="stats-grid">
        <div className="stat-card"><span>Total Comments Analyzed</span><strong>{stats.counts.total_comments}</strong></div>
        <div className="stat-card"><span>Negative Comments</span><strong>{stats.counts.negative_comments}</strong></div>
        <div className="stat-card"><span>Non-Negative Comments</span><strong>{stats.counts.non_negative_comments}</strong></div>
        <div className="stat-card"><span>Comments Requiring Review</span><strong>{stats.counts.pending_review}</strong></div>
        <div className="stat-card"><span>Resolved</span><strong>{stats.counts.resolved}</strong></div>
        <div className="stat-card"><span>Analyzed Today</span><strong>{stats.counts.today_comments}</strong></div>
      </div>

      {stats.counts.total_comments === 0 ? <div className="dashboard-empty">No comments have been analyzed yet. New analyses will appear here.</div> : (
        <div className="charts-grid">
          {chart('Sentiment distribution', stats.sentiment_distribution, 'sentiment', '#bd5145')}
          {chart('Emotion distribution', stats.emotion_distribution, 'emotion', '#34795a', { rotate: true })}
          {chart('Severity distribution', stats.severity_distribution, 'severity', '#c18827')}
          {chart('Shopping and social', stats.domain_distribution.map((item) => ({ ...item, domain: item.domain === 'social' ? 'Social media' : 'Shopping' })), 'domain', '#4d7563')}
          {chart('Issue category distribution', stats.category_distribution, 'category', '#477c8b', { rotate: true, height: 290 })}
          {chart('Review status distribution', stats.review_status_distribution, 'review_status', '#927347')}
          {chart('Daily analysis trend', stats.daily_trend, 'date', '#bd7655')}
        </div>
      )}
    </div>
  );
}
