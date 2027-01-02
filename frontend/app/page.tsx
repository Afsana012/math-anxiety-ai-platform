export default function Home() {
  return (
    <div className="home-page">
      <section className="hero">
        <div className="hero-content">
          <div className="hero-copy">
            <span className="pill">For Class 8–12 students · Bangladesh curriculum</span>
            <h1>
              Make peace with math. <span className="grad">Build confidence.</span>
            </h1>
            <p>
              Find the concepts that need a little more practice, understand
              how math feels for you, and follow a learning plan made to help
              you move forward — one step at a time.
            </p>
            <div className="hero-cta">
              <a className="btn" href="/register">Start your assessment <span aria-hidden="true">→</span></a>
              <a className="btn-outline" href="/login">I already have an account</a>
            </div>
            <div className="hero-note">
              <span className="hero-note-icon" aria-hidden="true">✓</span>
              A supportive space to learn at your own pace
            </div>
          </div>
          <div className="hero-visual" aria-label="Illustration of a personalised learning plan">
            <div className="visual-orbit orbit-one" />
            <div className="visual-orbit orbit-two" />
            <div className="learning-card">
              <div className="learning-card-top">
                <span className="learning-card-icon" aria-hidden="true">✳</span>
                <span className="learning-label">YOUR LEARNING JOURNEY</span>
                <span className="learning-menu" aria-hidden="true">···</span>
              </div>
              <h2>Small steps add up.</h2>
              <p className="learning-card-copy">A clearer path starts with understanding where you are.</p>
              <div className="journey-track" aria-hidden="true">
                <div className="journey-line"><span /></div>
                <div className="journey-points">
                  <span className="journey-point complete"><span>✓</span>Understand</span>
                  <span className="journey-point active"><span>2</span>Practise</span>
                  <span className="journey-point"><span>3</span>Grow</span>
                </div>
              </div>
              <div className="focus-card">
                <div className="focus-icon" aria-hidden="true">∑</div>
                <div>
                  <span className="focus-eyebrow">YOUR NEXT FOCUS</span>
                  <strong>Build strong foundations</strong>
                </div>
                <span className="focus-arrow" aria-hidden="true">↗</span>
              </div>
              <div className="learning-card-footer">
                <span className="sparkle" aria-hidden="true">✦</span>
                Progress at your own pace
              </div>
            </div>
            <div className="floating-note note-top"><span aria-hidden="true">🌱</span> Every learner grows differently</div>
            <div className="floating-note note-bottom"><span aria-hidden="true">♡</span> Encouragement, not pressure</div>
          </div>
        </div>
      </section>

      <div className="container">
        <section className="section" id="how">
          <div className="section-heading">
            <span className="section-kicker">A path that makes sense</span>
            <h2>How it works</h2>
            <p className="sub">A simple cycle: understand, practise, and see how far you’ve come.</p>
          </div>
          <div className="steps">
            <div className="step">
              <div className="step-num">1</div>
              <h3>Anxiety questionnaire</h3>
              <p>Answer a short questionnaire about how you feel about learning and being tested in mathematics.</p>
            </div>
            <div className="step">
              <div className="step-num">2</div>
              <h3>Diagnostic test</h3>
              <p>Take timed and untimed tests for your class, plus a short working-memory task — kept as a separate result.</p>
            </div>
            <div className="step">
              <div className="step-num">3</div>
              <h3>Gap map &amp; screening</h3>
              <p>See every concept as Strong, Moderate, Needs Practice or Weak — and your educational anxiety screening level.</p>
            </div>
            <div className="step">
              <div className="step-num">4</div>
              <h3>Learn &amp; re-test</h3>
              <p>Follow personalised recommendations, practise the weak concepts first, then re-test and watch your progress.</p>
            </div>
          </div>
        </section>

        <section className="section" id="features">
          <div className="section-heading">
            <span className="section-kicker">Designed around you</span>
            <h2>More than just a math test</h2>
            <p className="sub">Understand your learning with thoughtful insights and a plan that meets you where you are.</p>
          </div>
          <div className="grid">
            <div className="feature" id="concept-gaps">
              <div className="icon">🎯</div>
              <h3>Concept-level gap detection</h3>
              <p>Weakness is found per concept, never judged from a single wrong answer — a concept needs real evidence before it is labelled.</p>
            </div>
            <div className="feature" id="progress">
              <div className="icon">🧭</div>
              <h3>Prerequisite tracing</h3>
              <p>Concepts are linked to their prerequisites, so the platform can point to the earlier-class foundation that needs work first.</p>
            </div>
            <div className="feature" id="support">
              <div className="icon">⏱️</div>
              <h3>Timed vs untimed insight</h3>
              <p>Doing well untimed but struggling timed points to anxiety or speed — not missing knowledge. The platform separates the two.</p>
            </div>
            <div className="feature">
              <div className="icon">🧠</div>
              <h3>Working memory, kept separate</h3>
              <p>A digit-span result is reported on its own. It never decides your anxiety level by itself.</p>
            </div>
            <div className="feature">
              <div className="icon">📈</div>
              <h3>Progress you can see</h3>
              <p>Every reassessment is saved, so you and your teacher can compare your first and latest results side by side.</p>
            </div>
            <div className="feature">
              <div className="icon">🤝</div>
              <h3>Supportive, not scary</h3>
              <p>Results use encouraging language — “needs extra practice”, never labels that shame. Screening is educational, not a clinical diagnosis.</p>
            </div>
          </div>
        </section>

        <section className="section">
          <div className="section-heading">
            <span className="section-kicker">Made for your journey</span>
            <h2>Built for your class</h2>
            <p className="sub">Build strong foundations now, one class at a time.</p>
          </div>
          <div className="classes">
            <div className="class-chip">Class 8<span>Foundation</span></div>
            <div className="class-chip">Class 9<span>SSC track</span></div>
            <div className="class-chip">Class 10<span>SSC track</span></div>
            <div className="class-chip">Class 11<span>HSC track</span></div>
            <div className="class-chip">Class 12<span>HSC track</span></div>
          </div>
        </section>

        <section className="closing-cta">
          <span className="section-kicker">Your next step starts here</span>
          <h2>Ready to feel more confident with math?</h2>
          <p>Your first assessment takes about 20–30 minutes.</p>
          <a className="btn" href="/register">Create your free account <span aria-hidden="true">→</span></a>
        </section>
      </div>
    </div>
  );
}
