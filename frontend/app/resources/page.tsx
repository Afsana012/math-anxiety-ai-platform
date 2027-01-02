export const metadata = {
  title: "Resources — Math Anxiety Platform",
  description: "Learning resources and personalised practice recommendations.",
};

const resources = [
  {
    icon: "📚",
    title: "Revision resources",
    description: "Practice materials matched to weak and needs-practice concepts.",
  },
  {
    icon: "🎥",
    title: "Videos and guided lessons",
    description: "Review concepts with supportive explanations and examples.",
  },
  {
    icon: "✍️",
    title: "Practice activities",
    description: "Work through targeted exercises at your own pace before retaking an assessment.",
  },
  {
    icon: "🧭",
    title: "Prerequisite support",
    description: "Start with earlier foundations when a concept depends on missing background knowledge.",
  },
];

export default function ResourcesPage() {
  return (
    <div className="features-page">
      <section className="features-hero">
        <span className="section-kicker">Learning resources</span>
        <h1>Support for the next step</h1>
        <p>
          Explore resources that can help turn assessment insights into
          calm, focused practice.
        </p>
      </section>

      <section className="features-grid" aria-label="Learning resources">
        {resources.map((resource) => (
          <article className="feature" key={resource.title}>
            <div className="icon" aria-hidden="true">{resource.icon}</div>
            <h2>{resource.title}</h2>
            <p>{resource.description}</p>
          </article>
        ))}
      </section>

      <section className="features-cta">
        <h2>Get a personalised resource list</h2>
        <p>Sign in after completing an assessment to see recommendations based on your knowledge gaps.</p>
        <div className="hero-cta">
          <a className="btn" href="/login">Sign in</a>
          <a className="btn-outline" href="/register">Create account</a>
        </div>
      </section>
    </div>
  );
}
