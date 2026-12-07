const platforms = [
  {
    name: 'Amazon',
    group: 'Online shopping',
    mark: 'a',
    style: 'amazon',
    description: 'Review product feedback for quality, delivery, payment, refund, and customer-service concerns.',
    issues: ['Product quality', 'Delivery delay', 'Payment and refunds', 'Returns'],
  },
  {
    name: 'Flipkart',
    group: 'Online shopping',
    mark: 'F',
    style: 'flipkart',
    description: 'Check pasted reviews for damaged items, wrong products, delivery delays, and replacement concerns.',
    issues: ['Damaged product', 'Wrong product', 'Packaging', 'Replacement'],
  },
  {
    name: 'Instagram',
    group: 'Social media',
    mark: 'instagram',
    style: 'instagram',
    description: 'Review pasted comments for negative sentiment, insults, harassment, and offensive language.',
    issues: ['Insults', 'Harassment', 'Offensive content', 'Spam'],
  },
  {
    name: 'YouTube',
    group: 'Social media',
    mark: 'youtube',
    style: 'youtube',
    description: 'Assess video comments for negative feedback, bullying, threats, and potentially harmful content.',
    issues: ['Cyberbullying', 'Threats', 'Hate speech', 'Harmful content'],
  },
];

function PlatformMark({ platform }) {
  if (platform.mark === 'instagram') {
    return <svg viewBox="0 0 32 32" aria-hidden="true"><rect x="4" y="4" width="24" height="24" rx="7" /><circle cx="16" cy="16" r="5.5" /><circle className="mark-dot" cx="23" cy="9" r="1.5" /></svg>;
  }
  if (platform.mark === 'youtube') {
    return <svg viewBox="0 0 32 32" aria-hidden="true"><rect x="3" y="7" width="26" height="18" rx="6" /><path className="mark-play" d="M14 12.2v7.6l7-3.8z" /></svg>;
  }
  return <span aria-hidden="true">{platform.mark}</span>;
}

export default function AboutPage() {
  return (
    <div className="page-block about-page">
      <header className="about-heading">
        <p className="eyebrow">How this system helps</p>
        <h2>Feedback, understood in context.</h2>
        <p>Analyze a comment you provide. The system does not connect to platform accounts or retrieve live content.</p>
      </header>

      {['Online shopping', 'Social media'].map((group) => (
        <section className="platform-section" key={group} aria-labelledby={`${group.replaceAll(' ', '-')}-heading`}>
          <div className="section-heading">
            <h3 id={`${group.replaceAll(' ', '-')}-heading`}>{group}</h3>
            <span>{group === 'Online shopping' ? 'Customer reviews' : 'Public comments'}</span>
          </div>
          <div className="platform-grid">
            {platforms.filter((platform) => platform.group === group).map((platform) => (
              <article className="platform-card" key={platform.name}>
                <div className={`platform-mark ${platform.style}`}><PlatformMark platform={platform} /></div>
                <div className="platform-title">
                  <span>{platform.group}</span>
                  <h4>{platform.name}</h4>
                </div>
                <p>{platform.description}</p>
                <ul className="platform-tags">
                  {platform.issues.map((issue) => <li key={issue}>{issue}</li>)}
                </ul>
              </article>
            ))}
          </div>
        </section>
      ))}

      <section className="how-it-works" aria-labelledby="how-heading">
        <div className="section-heading">
          <h3 id="how-heading">How it works</h3>
          <span>Five steps</span>
        </div>
        <ol>
          <li><span>01</span><p>Select Shopping or Social.</p></li>
          <li><span>02</span><p>Enter a review or comment.</p></li>
          <li><span>03</span><p>The NLP model analyzes the text.</p></li>
          <li><span>04</span><p>Review sentiment, emotion, intensity, severity, issues, confidence, and explanation.</p></li>
          <li><span>05</span><p>Send uncertain or flagged results for human review.</p></li>
        </ol>
      </section>
      <p className="about-disclaimer">Automated predictions may be incorrect. Use the result as decision support, not as a substitute for human judgment.</p>
    </div>
  );
}
