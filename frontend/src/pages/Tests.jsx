/*
 * Тестовете на гилдиите за учителя. Тестът се решава пред учител:
 * учителят го пуска за няколко минути и казва кода на учениците в стаята.
 */
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, app } from "../api";
import { dayTime } from "../format";
import { useAction, useData, useTitle } from "../hooks";
import { GuildChip, Page, PageHead, Status, Table } from "../components/ui";
import { GuildTabs } from "./TeacherGuilds";

// limits: от „Настройки на играта“ – колко минути може да е пуснат тестът и колко въпроса трябват
function OpenTest({ test, limits }) {
  const [minutes, setMinutes] = useState(String(Math.min(Math.max(15, limits.minutes.min), limits.minutes.max)));
  const navigate = useNavigate();
  const { run, busy } = useAction();
  async function open(event) {
    event.preventDefault();
    const result = await run(() => api.post(app(`tests/${test.id}/open/`), { minutes }), { quiet: true });
    if (result?.id) navigate(`/tests/sessions/${result.id}/`);
  }
  return (
    <form className="open-form" onSubmit={open}>
      <label className="sr-only" htmlFor={`minutes-${test.id}`}>Минути</label>
      <input id={`minutes-${test.id}`} type="number" min={limits.minutes.min} max={limits.minutes.max} value={minutes} onChange={(e) => setMinutes(e.target.value)} />
      <span className="small muted">мин</span>
      <button type="submit" className="btn btn-small" disabled={busy || !test.is_active || test.ready < limits.min_questions}>Пусни</button>
    </form>
  );
}

export default function Tests() {
  useTitle("Тестове");
  const state = useData(app("tests/"));
  return (
    <Page state={state}>
      {(data) => (
        <>
          <GuildTabs />
          <PageHead title="Тестове на гилдиите" text="Тестът се решава пред учител: пуснете го и кажете кода на учениците в стаята.">
            <Link className="btn" to="/tests/new/">Нов тест</Link>
          </PageHead>
          {data.tests.length ? (
            <Table>
              <thead><tr><th>Тест</th><th>Гилдия</th><th>Въпроси</th><th>Правила</th><th>Пусни</th></tr></thead>
              <tbody>
                {data.tests.map((test) => (
                  <tr key={test.id}>
                    <td>{test.is_mine ? <Link to={`/tests/${test.id}/`}><strong>{test.title}</strong></Link>
                      : <><strong>{test.title}</strong><br /><span className="muted small">от {test.author}</span></>}
                      <br /><span className="tag">{test.kind_label}</span>{!test.is_active && <> <Status>спрян</Status></>}</td>
                    <td><GuildChip guild={test.guild} /></td>
                    <td>{test.ready}{test.drafts > 0 && <> <Status status="pending">{test.drafts} чернови</Status></>}</td>
                    <td className="small">{test.questions_count} по {test.seconds} s, {test.pass_percent}%{test.xp > 0 && `, ${test.xp} XP`}</td>
                    <td><OpenTest test={test} limits={data} /></td>
                  </tr>
                ))}
              </tbody>
            </Table>
          ) : (
            <section className="panel empty-panel">
              <h2>Още няма тестове</h2>
              <p className="muted">Създайте входен тест за гилдия. Асистентът може да предложи въпроси.</p>
            </section>
          )}

          {data.sessions.length > 0 && (
            <section className="section">
              <h2>Моите последни сесии</h2>
              <Table>
                <thead><tr><th>Тест</th><th>Пуснат</th><th className="num">Опити</th><th>Състояние</th></tr></thead>
                <tbody>
                  {data.sessions.map((item) => (
                    <tr key={item.id}>
                      <td><Link to={`/tests/sessions/${item.id}/`}>{item.test}</Link> <span className="muted small">{item.guild}</span></td>
                      <td className="date">{dayTime(item.opened_at)}</td><td className="num">{item.attempts}</td>
                      <td>{item.is_open ? <Status status="approved">пуснат, код {item.code}</Status> : <Status>приключил</Status>}</td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            </section>
          )}
        </>
      )}
    </Page>
  );
}
