const API_BASE = 'http://127.0.0.1:8000';

async function request(path, options = {}) {
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || 'Request failed');
  }
  return data;
}

export const api = {
  health: () => request('/api/health'),
  analyzeShopping: (comment) => request('/api/analyze/shopping', { method: 'POST', body: JSON.stringify({ comment }) }),
  analyzeSocial: (comment) => request('/api/analyze/social', { method: 'POST', body: JSON.stringify({ comment }) }),
  adminLogin: (username, password) => request('/api/admin/login', { method: 'POST', body: JSON.stringify({ username, password }) }),
  dashboardStats: (token) => request('/api/dashboard/stats', { headers: { Authorization: `Bearer ${token}` } }),
  flaggedComments: (token, filters = {}) => {
    const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value != null && value !== ''));
    return request(`/api/flagged-comments?${query.toString()}`, { headers: { Authorization: `Bearer ${token}` } });
  },
  history: (filters = {}) => {
    const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value != null && value !== ''));
    return request(`/api/history?${query.toString()}`);
  },
  modelMetrics: (token) => request('/api/model/metrics', { headers: { Authorization: `Bearer ${token}` } }),
  submitReview: (payload, token) => request('/api/review', {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}` },
    body: JSON.stringify(payload),
  }),
};
