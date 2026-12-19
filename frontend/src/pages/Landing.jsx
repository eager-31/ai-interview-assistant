import { useEffect, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { describeError, wakeBackend } from "../api/client";
import Alert from "../components/Alert";
import { Logo } from "../components/Icons";
import { useAuth } from "../context/AuthContext";

// Decorative only: a fixed pseudo-random envelope, animated per bar in CSS.
const BARS = Array.from({ length: 76 }, (_, i) => ({
  height: 0.22 + 0.78 * Math.abs(Math.sin(i * 0.31) * Math.cos(i * 0.113 + 1)),
  delay: `${-((i * 7) % 11) * 0.3}s`,
  duration: `${2.4 + (i % 5) * 0.35}s`,
}));

function HeroBackdrop() {
  return (
    <div className="hero-backdrop" aria-hidden="true">
      <div className="hero-mesh" />
      <div className="hero-bars">
        {BARS.map((bar, i) => (
          <span key={i} style={{ "--h": bar.height, "--delay": bar.delay, "--duration": bar.duration }} />
        ))}
      </div>
      <div className="hero-veil" />
    </div>
  );
}

function AuthCard() {
  const { signIn, signUp, expired } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [profile, setProfile] = useState({ firstName: "", lastName: "", confirm: "", targetRole: "", experience: "" });
  const change = (field) => (e) => setProfile((current) => ({ ...current, [field]: e.target.value }));
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const creating = mode === "signup";
  const [slow, setSlow] = useState(false);

  // The free backend sleeps when idle. Waking it as the page opens hides most of that wait.
  useEffect(wakeBackend, []);

  useEffect(() => {
    if (!loading) return undefined;
    const timer = setTimeout(() => setSlow(true), 5000);
    return () => {
      clearTimeout(timer);
      setSlow(false);
    };
  }, [loading]);

  async function submit(event) {
    event.preventDefault();
    setError(null);
    if (creating && password.length < 8) {
      setError("Use at least 8 characters for your password.");
      return;
    }
    if (creating && password !== profile.confirm) {
      setError("The two passwords don't match.");
      return;
    }
    setLoading(true);
    try {
      if (creating) {
        await signUp({
          email: email.trim(),
          password,
          first_name: profile.firstName.trim(),
          last_name: profile.lastName.trim(),
          target_role: profile.targetRole.trim() || null,
          experience_level: profile.experience || null,
        });
      } else {
        await signIn(email.trim(), password);
      }
      navigate("/setup", { replace: true });
    } catch (err) {
      setError(describeError(err).message);
      setLoading(false);
    }
  }

  return (
    <div className="card auth-card">
      <div className="tabs" role="tablist" aria-label="Sign in or create an account">
        {[
          ["signin", "Sign in"],
          ["signup", "Create account"],
        ].map(([value, label]) => (
          <button
            key={value}
            type="button"
            role="tab"
            aria-selected={mode === value}
            className="tab"
            onClick={() => {
              setMode(value);
              setError(null);
            }}
          >
            {label}
          </button>
        ))}
      </div>

      <form className="stack" onSubmit={submit} noValidate>
        {expired && !error && <Alert kind="info" title="You were signed out">Your session ended. Sign in to continue.</Alert>}
        {error && <Alert title={creating ? "Couldn't create the account" : "Couldn't sign in"}>{error}</Alert>}

        {creating && (
          <div className="name-row">
            <div className="field">
              <label className="field-label" htmlFor="first-name">First name</label>
              <input id="first-name" className="input" autoComplete="given-name" maxLength={50} required value={profile.firstName} onChange={change("firstName")} />
            </div>
            <div className="field">
              <label className="field-label" htmlFor="last-name">Last name</label>
              <input id="last-name" className="input" autoComplete="family-name" maxLength={50} required value={profile.lastName} onChange={change("lastName")} />
            </div>
          </div>
        )}
        <div className="field">
          <label className="field-label" htmlFor="email">Email</label>
          <input id="email" className="input" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div className="field">
          <label className="field-label" htmlFor="password">Password</label>
          <input
            id="password"
            className="input"
            type="password"
            autoComplete={creating ? "new-password" : "current-password"}
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          {creating && <span className="field-hint">At least 8 characters.</span>}
        </div>
        {creating && (
          <>
            <div className="field">
              <label className="field-label" htmlFor="confirm-password">Confirm password</label>
              <input id="confirm-password" className="input" type="password" autoComplete="new-password" required value={profile.confirm} onChange={change("confirm")} />
            </div>
            <div className="field">
              <label className="field-label" htmlFor="target-role">Target job role <span className="text-muted">(optional)</span></label>
              <input id="target-role" className="input" maxLength={100} placeholder="For example: Backend Developer" value={profile.targetRole} onChange={change("targetRole")} />
            </div>
            <div className="field">
              <label className="field-label" htmlFor="experience">Experience <span className="text-muted">(optional)</span></label>
              <select id="experience" className="select" value={profile.experience} onChange={change("experience")}>
                <option value="">Choose one</option>
                <option value="student">Student</option>
                <option value="fresher">Fresher</option>
                <option value="experienced">Experienced</option>
              </select>
              <span className="field-hint">Your first name, role and experience are shared with the AI interviewer.</span>
            </div>
          </>
        )}
        <button type="submit" className="btn btn-primary btn-lg" disabled={loading || !email || !password || (creating && (!profile.firstName.trim() || !profile.lastName.trim() || !profile.confirm))} aria-busy={loading}>
          {loading ? (creating ? "Creating account" : "Signing in") : creating ? "Create account" : "Sign in"}
        </button>
        {slow && <span className="text-small" role="status">The server is waking up. This can take about a minute.</span>}
        {!creating && <Link to="/forgot-password" className="text-small">Forgot password?</Link>}
      </form>
    </div>
  );
}

export default function Landing() {
  const { isSignedIn } = useAuth();
  if (isSignedIn) return <Navigate to="/setup" replace />;

  return (
    <div className="hero">
      <HeroBackdrop />
      <div className="container hero-inner">
        <div className="hero-copy">
          <div className="hero-brand"><Logo size={32} /><span>Interview Assistant</span></div>
          <p className="text-eyebrow">Voice interview practice</p>
          <h1 className="text-display">Practice the interview out loud.</h1>
          <p className="text-lead">
            Answer spoken questions, see a transcript of what you said, and get each answer scored on correctness, clarity and depth.
          </p>
          <ul className="hero-points">
            <li>Questions can be tailored to your resume or a job description</li>
            <li>The interviewer speaks; you answer with your microphone</li>
            <li>Scored feedback after five questions</li>
          </ul>
        </div>
        <AuthCard />
      </div>
    </div>
  );
}
