/*
 * Малките части, които се повтарят по страниците: заглавие на страница,
 * зареждане, грешка, етикет със състояние, чип на гилдия, лента с напредък.
 */
import { Link } from "react-router-dom";
import Icon, { GuildIcon } from "./Icon";

export function PageHead({ title, text, children, back }) {
  return (
    <header className="page-head">
      <div>
        {back && <Link className="back-link" to={back.to}><Icon name="back" size={16} />{back.label}</Link>}
        <h1>{title}</h1>
        {text && <p className="lead">{text}</p>}
      </div>
      {children && <div className="page-actions">{children}</div>}
    </header>
  );
}

/** Докато данните идват: празни сиви блокове вместо въртящо се колелце. */
export function Loading() {
  return (
    <div className="loading" aria-busy="true" aria-label="Зареждане">
      <span /><span /><span />
    </div>
  );
}

/** Страницата не се зареди: текстът от сървъра и бутон за нов опит. */
export function LoadError({ error, retry }) {
  return (
    <section className="panel error-box" role="alert">
      <h2>Страницата не се зареди</h2>
      <p>{error.message}</p>
      {retry && <button type="button" className="btn btn-outline" onClick={retry}>Опитай пак</button>}
    </section>
  );
}

/**
 * Обвивка за страница с данни: показва зареждане и грешка, а когато данните дойдат, вика children(data).
 *   <Page state={useData(...)}>{(data) => ...}</Page>
 */
export function Page({ state, children }) {
  if (state.error && !state.data) return <LoadError error={state.error} retry={state.reload} />;
  if (!state.data) return <Loading />;
  return children(state.data);
}

const STATUS_CLASS = { approved: "ok", passed: "ok", rejected: "bad", failed: "bad", pending: "wait", running: "wait" };

export function Status({ status, children }) {
  return <span className={`status status-${STATUS_CLASS[status] || "plain"}`}>{children}</span>;
}

export function GuildChip({ guild, children }) {
  if (!guild) return null;
  return (
    <span className={`chip guild-${guild.code}`}>
      <GuildIcon guild={guild} size={14} />{children || guild.name}
    </span>
  );
}

export function Progress({ value, max = 100, label }) {
  const percent = Math.max(0, Math.min(100, (value * 100) / (max || 1)));
  return (
    <div className="progress" role="progressbar" aria-valuenow={value} aria-valuemin="0" aria-valuemax={max}
      aria-label={label}>
      <span style={{ width: `${percent}%` }} />
    </div>
  );
}

export function Empty({ title, children }) {
  return (
    <div className="empty">
      {title && <h3>{title}</h3>}
      {children}
    </div>
  );
}

/** Таблица, която на тесен екран се плъзга настрани. */
export function Table({ children, className = "" }) {
  return <div className="table-wrap"><table className={className}>{children}</table></div>;
}

/** Прост сегментиран превключвател (напр. „Тази седмица / Общо“). */
export function Segmented({ options, value, onChange, label }) {
  return (
    <div className="segmented" role="group" aria-label={label}>
      {options.map((option) => (
        <button key={option.value} type="button" aria-pressed={option.value === value}
          onClick={() => onChange(option.value)}>{option.label}</button>
      ))}
    </div>
  );
}
