import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { resetPassword } from "../api";
import { describeError } from "../api/client";
import Alert from "../components/Alert";
import { useAuth } from "../context/AuthContext";

export default function ResetPassword() {
  const { signOut } = useAuth();
  const { hash } = useLocation();
  const token = new URLSearchParams(hash.slice(1)).get("token");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [done, setDone] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError(null);
    if (password.length < 8) {
      setError("Use at least 8 characters for your password.");
      return;
    }
    if (password !== confirm) {
      setError("The two passwords don't match.");
      return;
    }
    setLoading(true);
    try {
      await resetPassword(token, password);
      signOut();
      setDone(true);
    } catch (err) {
      setError(describeError(err).message);
    }
    setLoading(false);
  }

  let content;
  if (done) {
    content = (
      <>
        <Alert kind="success" title="Password changed">You can now sign in with your new password.</Alert>
        <Link to="/" className="btn btn-primary btn-lg">Sign in</Link>
      </>
    );
  } else if (!token) {
    content = (
      <>
        <Alert title="This link is incomplete">Open the link from your email again, or ask for a new one.</Alert>
        <Link to="/forgot-password" className="text-small">Get a new link</Link>
      </>
    );
  } else {
    content = (
      <form className="stack" onSubmit={submit} noValidate>
        {error && <Alert title="Couldn't change the password">{error}</Alert>}
        <div className="field">
          <label className="field-label" htmlFor="password">New password</label>
          <input id="password" className="input" type="password" autoComplete="new-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
          <span className="field-hint">At least 8 characters.</span>
        </div>
        <div className="field">
          <label className="field-label" htmlFor="confirm">Repeat the new password</label>
          <input id="confirm" className="input" type="password" autoComplete="new-password" required value={confirm} onChange={(e) => setConfirm(e.target.value)} />
        </div>
        <button type="submit" className="btn btn-primary btn-lg" disabled={loading || !password || !confirm} aria-busy={loading}>
          {loading ? "Changing password" : "Change password"}
        </button>
        <Link to="/forgot-password" className="text-small">Get a new link</Link>
      </form>
    );
  }

  return (
    <div className="container page">
      <div className="card password-card stack">
        <h1>Choose a new password</h1>
        {content}
      </div>
    </div>
  );
}
