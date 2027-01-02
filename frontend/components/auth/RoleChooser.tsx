import type { AuthMode, AuthRole } from "./AuthForm";

const ROLE_OPTIONS: Array<{
  role: AuthRole;
  title: string;
  description: string;
  icon: string;
}> = [
  { role: "student", title: "Student", description: "Take assessments and build confidence in math.", icon: "✳" },
  { role: "teacher", title: "Teacher", description: "Support students and follow their learning progress.", icon: "▤" },
  { role: "admin", title: "Admin", description: "Manage platform content and accounts.", icon: "⚙" },
];

export default function RoleChooser({ mode }: { mode: AuthMode }) {
  const roles = mode === "login"
    ? ROLE_OPTIONS
    : ROLE_OPTIONS.filter(({ role }) => role !== "admin");

  return (
    <section className="role-chooser">
      <p className="auth-card-kicker">{mode === "login" ? "CHOOSE YOUR PORTAL" : "CREATE AN ACCOUNT"}</p>
      <h1>{mode === "login" ? "How would you like to sign in?" : "Who are you joining as?"}</h1>
      <p className="role-chooser-copy">
        {mode === "login"
          ? "Each account type has its own secure sign-in page."
          : "Student and teacher accounts can register here. Admin accounts are provisioned separately."}
      </p>
      <div className="role-options">
        {roles.map(({ role, title, description, icon }) => (
          <a className={`role-option role-option-${role}`} href={`/${role}/${mode}`} key={role}>
            <span className="role-option-icon" aria-hidden="true">{icon}</span>
            <span className="role-option-content">
              <strong>{title}</strong>
              <span>{description}</span>
            </span>
            <span className="role-option-arrow" aria-hidden="true">→</span>
          </a>
        ))}
      </div>
      <p className="auth-switch">
        {mode === "login" ? "New here?" : "Already have an account?"}{" "}
        <a href={mode === "login" ? "/register" : "/login"}>
          {mode === "login" ? "Create an account" : "Choose your login"}
        </a>
      </p>
    </section>
  );
}
