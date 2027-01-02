export const metadata = {
  title: "Features — Math Anxiety Platform",
  description: "Useful features for mathematics assessment, learning support and progress tracking.",
};

const features = [
  {
    icon: "🎯",
    title: "Concept-level gap detection",
    description: "Identify weak concepts from enough assessment evidence, rather than judging a student from a single wrong answer.",
  },
  {
    icon: "🧭",
    title: "Prerequisite tracing",
    description: "Find earlier concepts that may need review first, then follow a clearer and more foundational learning path.",
  },
  {
    icon: "⏱️",
    title: "Timed vs untimed insight",
    description: "Compare performance across timed and untimed modes to understand whether difficulty comes from knowledge or anxiety.",
  },
  {
    icon: "🧠",
    title: "Separate working-memory result",
    description: "View working-memory span independently so it never decides the screening level by itself.",
  },
  {
    icon: "📈",
    title: "Progress tracking",
    description: "Compare earlier and latest assessment scores to see improvement over time.",
  },
  {
    icon: "📚",
    title: "Personalised recommendations",
    description: "Receive learning resources and practice suggestions based on each student's knowledge-gap profile.",
  },
  {
    icon: "🤝",
    title: "Teacher feedback",
    description: "Let assigned teachers review student reports and add supportive human feedback.",
  },
  {
    icon: "🛡️",
    title: "Educational, supportive screening",
    description: "Use clear, non-stigmatising language while keeping every result separate from a clinical diagnosis.",
  },
];

export default function FeaturesPage() {
  return (
    <div className="features-page">
      <section className="features-hero">
        <span className="section-kicker">Platform features</span>
        <h1>Useful support for every learner</h1>
        <p>
          Understand math anxiety, identify knowledge gaps and turn assessment
          results into a practical learning journey.
        </p>
      </section>

      <section className="features-grid" aria-label="Math Anxiety Platform features">
        {features.map((feature) => (
          <article className="feature" key={feature.title}>
            <div className="icon" aria-hidden="true">{feature.icon}</div>
            <h2>{feature.title}</h2>
            <p>{feature.description}</p>
          </article>
        ))}
      </section>

      <section className="features-cta">
        <h2>Start your learning journey</h2>
        <p>Create an account or sign in to access assessments and progress tracking.</p>
        <div className="hero-cta">
          <a className="btn" href="/register">Get started</a>
          <a className="btn-outline" href="/login">Sign in</a>
        </div>
      </section>
    </div>
  );
}
