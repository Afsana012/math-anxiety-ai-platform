export const metadata = {
  title: "Progress — Math Anxiety Platform",
  description: "Track reassessment scores and learning progress over time.",
};

const progressItems = [
  ["Before the assessment", "Start with your current class-level diagnostic, questionnaire and working-memory results."],
  ["After completing a session", "View educational screening level, concept scores and personalised recommendations."],
  ["At reassessment", "Compare first and latest diagnostic scores, anxiety levels and knowledge-gap changes."],
];

export default function ProgressPage() {
  return (
    <div className="features-page">
      <section className="features-hero">
        <span className="section-kicker">Progress tracking</span>
        <h1>See improvement over time</h1>
        <p>
          Every reassessment adds a snapshot, making progress visible for students,
          teachers and support staff.
        </p>
      </section>

      <section className="features-grid" aria-label="Progress features">
        {progressItems.map(([title, description], index) => (
          <article className="feature" key={title}>
            <div className="icon" aria-hidden="true">{index + 1}</div>
            <h2>{title}</h2>
            <p>{description}</p>
          </article>
        ))}
      </section>

      <section className="features-cta">
        <h2>Continue your learning journey</h2>
        <p>Sign in to view saved assessment snapshots and recent results.</p>
        <div className="hero-cta">
          <a className="btn" href="/login">Sign in</a>
          <a className="btn-outline" href="/register">Create account</a>
        </div>
      </section>
    </div>
  );
}
