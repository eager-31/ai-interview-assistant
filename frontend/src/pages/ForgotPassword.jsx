import { useState } from "react";
import { Link } from "react-router-dom";
import { forgotPassword } from "../api";
import { describeError } from "../api/client";
import Alert from "../components/Alert";

export default function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [sent, setSent] = useState(null);

  async function submit(event) {
    event.preventDefault();
    setError(null);
    setLoading(true);
    try {
      setSent(await forgotPassword(email.trim()));
    } catch (err) {
      setError(describeError(err).message);
    }
    setLoading(false);
  }

  return (
    <div className="container page">
      <div className="card password-card stack">
        <h1>Reset your password</h1>
        {sent ? (
          <Alert kind="success" title="Check your email">{sent} Look in your spam folder too.</Alert>
        ) : (
          <form className="stack" onSubmit={submit} noValidate>
            <p>Enter the email you signed up with and we'll send you a link to choose a new password.</p>
            {error && <Alert title="Couldn't send the link">{error}</Alert>}
            <div className="field">
              <label className="field-label" htmlFor="email">Email</label>
              <input id="email" className="input" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
            </div>
            <button type="submit" className="btn btn-primary btn-lg" disabled={loading || !email.trim()} aria-busy={loading}>
              {loading ? "Sending" : "Send reset link"}
            </button>
          </form>
        )}
        <Link to="/" className="text-small">Back to sign in</Link>
      </div>
    </div>
  );
}
