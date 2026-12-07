import { lazy, Suspense } from 'react';
import { BrowserRouter, Link, Navigate, NavLink, Route, Routes, useNavigate } from 'react-router-dom';
import LandingPage from './pages/LandingPage';
import AnalysisPage from './pages/AnalysisPage';
import AdminLoginPage from './pages/AdminLoginPage';
const AdminDashboardPage = lazy(() => import('./pages/AdminDashboardPage'));
const FlaggedCommentsPage = lazy(() => import('./pages/FlaggedCommentsPage'));
const HistoryPage = lazy(() => import('./pages/HistoryPage'));
const ModelPerformancePage = lazy(() => import('./pages/ModelPerformancePage'));
const AboutPage = lazy(() => import('./pages/AboutPage'));
import './App.css';

function RequireAdmin({ children }) {
  return localStorage.getItem('admin_token') ? children : <Navigate to="/admin" replace />;
}

function AppLayout() {
  const navigate = useNavigate();
  const isAdmin = Boolean(localStorage.getItem('admin_token'));

  const logout = () => {
    localStorage.removeItem('admin_token');
    navigate('/');
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand-wrap">
          <Link to="/" className="brand">
            <span className="brand-mark">🔴</span>
            NEGATIVE COMMENTS DETECTION SYSTEM
          </Link>
        </div>
        <nav className="nav">
          <NavLink to="/shopping">Shopping</NavLink>
          <NavLink to="/social">Social</NavLink>
          <NavLink to="/history">History</NavLink>
          <NavLink to="/about">About</NavLink>
          <NavLink to="/admin">Admin</NavLink>
          {isAdmin && <NavLink to="/admin/dashboard">Dashboard</NavLink>}
          {isAdmin && <NavLink to="/admin/flagged">Flagged</NavLink>}
          {isAdmin && <NavLink to="/admin/model-performance">Metrics</NavLink>}
          {isAdmin && <button className="nav-logout" onClick={logout}>Log out</button>}
        </nav>
      </header>

      <main className="page-content">
        <Suspense fallback={<div className="empty-state">Loading view...</div>}>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/shopping" element={<AnalysisPage domain="shopping" />} />
          <Route path="/social" element={<AnalysisPage domain="social" />} />
          <Route path="/admin" element={<AdminLoginPage />} />
          <Route path="/admin/dashboard" element={<RequireAdmin><AdminDashboardPage /></RequireAdmin>} />
          <Route path="/admin/flagged" element={<RequireAdmin><FlaggedCommentsPage /></RequireAdmin>} />
          <Route path="/admin/history" element={<RequireAdmin><HistoryPage /></RequireAdmin>} />
          <Route path="/admin/model-performance" element={<RequireAdmin><ModelPerformancePage /></RequireAdmin>} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="/history" element={<HistoryPage />} />
        </Routes>
        </Suspense>
      </main>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppLayout />
    </BrowserRouter>
  );
}
