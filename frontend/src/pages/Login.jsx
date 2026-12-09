/*
 * Вход с училищния имейл и паролата от администратора.
 * След много грешни пароли входът спира за няколко минути (backend/accounts/lockout.py).
 */
import { useRef, useState } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";
import { useTitle } from "../hooks";
import { useSession } from "../session";

/**
 * Домейните, с които може да се довърши имейлът: „ivan“ или „ivan@g“ → gmail.com...
 * Списъкът е от „Настройки на играта“ (session.email_domains). Нищо, ако адресът е пълен.
 */
function domainsFor(email, domains) {
  const at = email.indexOf("@");
  const local = at === -1 ? email : email.slice(0, at);
  const typed = at === -1 ? "" : email.slice(at + 1).toLowerCase();
  if (!local || /\s/.test(local) || domains.includes(typed)) return [];
  return domains.filter((domain) => domain.startsWith(typed)).slice(0, 4);
}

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
  const passwordField = useRef(null);
  const next = safeNext(params.get("next"));
  const endings = domainsFor(email, domains);

  function finish(domain) {
    setEmail(`${email.split("@")[0]}@${domain}`);
    passwordField.current?.focus();
  }

  if (user) return <Navigate to={user.must_change_password ? "/password/" : next} replace />;

  async function send(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const data = await login(email, password);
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
          <input id="email" type="email" autoComplete="email" required autoFocus value={email}
            onChange={(e) => setEmail(e.target.value.trim())} />
          {endings.length > 0 && (
            <div className="quick email-endings" role="group" aria-label="Довърши имейла">
              {endings.map((domain) => (
                <button key={domain} type="button" onClick={() => finish(domain)}
                  aria-label={`${email.split("@")[0]}@${domain}`}>@{domain}</button>
              ))}
            </div>
          )}
        </div>
        <div className="field">
          <label htmlFor="password">Парола</label>
          <input id="password" ref={passwordField} type="password" autoComplete="current-password" required value={password}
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
