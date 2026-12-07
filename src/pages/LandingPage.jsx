import { Link } from 'react-router-dom';

export default function LandingPage() {
  return (
    <div className="landing-shell">
      <div className="hero-panel">
        <div className="badge">AI NLP PROJECT</div>
        <h1>NEGATIVE COMMENTS DETECTION SYSTEM</h1>
        <p className="subtitle">Detect. Understand. Respond.</p>
        <p className="lede">
          Analyze negative comments using machine learning and explainable NLP for shopping and social media monitoring.
        </p>

        <div className="domain-grid">
          <Link className="domain-card shopping" to="/shopping">
            <span className="emoji">🛒</span>
            <h2>SHOPPING</h2>
            <p>Product reviews, complaints, delivery issues, and service quality analysis.</p>
          </Link>

          <Link className="domain-card social" to="/social">
            <span className="emoji">📱</span>
            <h2>SOCIAL MEDIA</h2>
            <p>Comment moderation, toxicity checks, severity alerts, and admin review.</p>
          </Link>
        </div>

        <div className="quick-links">
          <Link to="/about">About the project</Link>
          <Link to="/admin">Admin login</Link>
        </div>
      </div>
    </div>
  );
}
