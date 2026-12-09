/*
 * Вход с училищния имейл и паролата от администратора.
 * След много грешни пароли входът спира за няколко минути (backend/accounts/lockout.py).
 */
import { useState } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";
import EmailField, { rememberDomain } from "../components/EmailField";
import { useTitle } from "../hooks";
import { useSession } from "../session";

/** Връщаме се само към страница от нашия сайт: защита от пренасочване към чужд сайт. */
function safeNext(value) {
  return value && /^\/(?![/\\])/.test(value) ? value : "/";
}

export default function Login() {
  useTitle("Вход");
  const { user, login, school, email_domains: domains = [] } = useSession();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const next = safeNext(params.get("next"));

  if (user) return <Navigate to={user.must_change_password ? "/password/" : next} replace />;

  async function send(event) {
    event.preventDefault();
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) {
      setError("Допишете имейла след „@“, напр. ivan@abv.bg.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const data = await login(email, password);
      rememberDomain(email);
      if (data.user?.role === "admin") window.location.assign("/admin/");
      else navigate(data.user?.must_change_password ? "/password/" : next, { replace: true });
    } catch (problem) {
      setError(problem.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="auth">
      <div className="auth-copy">
        {school?.logo_url && <img className="school-logo" src={school.logo_url} alt={`Лого на ${school.name || "училището"}`} />}
        <h1 className="hero-title">Вход</h1>
        <p className="hero-text">Влезте с училищния си имейл и паролата, която сте получили от администратора.</p>
      </div>
      <form className="panel form auth-form" onSubmit={send}>
        {error && <p className="note note-error" role="alert">{error}</p>}
        <div className="field">
          <label htmlFor="email">Имейл</label>
          {domains.length > 0 ? (
            <EmailField domains={domains} schoolDomain={school?.email?.split("@")[1]} onChange={setEmail} />
          ) : (
            <input id="email" type="email" autoComplete="username" required autoFocus value={email}
              onChange={(e) => setEmail(e.target.value.trim())} />
          )}
        </div>
        <div className="field">
          <label htmlFor="password">Парола</label>
          <input id="password" type="password" autoComplete="current-password" required value={password}
            onChange={(e) => setPassword(e.target.value)} />
        </div>
        <button type="submit" className="btn btn-block btn-big" disabled={busy}>{busy ? "Влизане..." : "Влез"}</button>
        <p className="muted small">
          С влизането приемате <Link to="/terms/">условията за ползване</Link> и{" "}
          <Link to="/privacy/">политиката за поверителност</Link>.
        </p>
      </form>
    </section>
  );
}
