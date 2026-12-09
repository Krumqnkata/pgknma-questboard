/*
 * Гилдиите за ученика. Влиза се с входен тест пред учител: учителят казва код,
 * ученикът го въвежда тук и въпросите започват.
 */
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, app } from "../api";
import { day, dayTime } from "../format";
import { useAction, useData, useTitle } from "../hooks";
import { GuildIcon } from "../components/Icon";
import { Page, PageHead, Status, Table } from "../components/ui";
import ChallengeBoard from "../components/ChallengeBoard";

function StartTest({ running }) {
  const [code, setCode] = useState("");
  const navigate = useNavigate();
  const { run, busy } = useAction();

  if (running) {
    return (
      <section className="panel code-panel">
        <h2>Имаш започнат тест</h2>
        <p>„{running.test}“. Времето тече и докато те няма.</p>
        <Link className="btn" to={`/tests/attempt/${running.id}/`}>Продължи теста</Link>
      </section>
    );
  }
  async function start(event) {
    event.preventDefault();
    const result = await run(() => api.post(app("tests/start/"), { code }), { quiet: true });
    if (result?.id) navigate(`/tests/attempt/${result.id}/`);
  }
  return (
    <section className="panel code-panel">
      <div>
        <h2>Тест пред учител</h2>
        <p className="muted">Учителят пуска теста и казва кода. След като започнеш, въпросите идват един по един с таймер
          и връщане назад няма.</p>
      </div>
      <form className="code-form" onSubmit={start}>
        <label htmlFor="code">Код от учителя</label>
        <input id="code" className="code-input" inputMode="numeric" autoComplete="off" maxLength={7} placeholder="000000"
          value={code} onChange={(e) => setCode(e.target.value)} required />
        <button type="submit" className="btn" disabled={busy || code.trim().length < 6}>Започни теста</button>
      </form>
    </section>
  );
}

export default function Guilds() {
  useTitle("Гилдии");
  const state = useData(app("guilds/"));
  const { run, busy } = useAction(state.reload);
  const post = (guild, action) => run(() => api.post(app(`guilds/${guild.id}/${action}/`)));

  return (
    <Page state={state}>
      {(data) => {
        const mine = data.guilds.filter((guild) => guild.is_main || guild.is_second);
        return (
          <>
            <PageHead title="Гилдии"
              text="Гилдията е според интересите ти. Можеш да си в две. Влиза се с входен тест, а членовете решават и месечен тест за XP." />
            <StartTest running={data.running} />
            <ChallengeBoard />

            <div className="guild-grid section">
              {data.guilds.map((guild) => (
                <article key={guild.id} className={`guild-card guild-${guild.id}${guild.is_main || guild.is_second ? " is-mine" : ""}`}>
                  <header>
                    <span className="guild-emblem"><GuildIcon guild={guild} size={26} /></span>
                    <h2>{guild.name}</h2>
                    {guild.is_main && <span className="tag">основна</span>}
                    {guild.is_second && <span className="tag">втора</span>}
                  </header>
                  <p className="muted small">{guild.description}</p>
                  <p className="small"><strong>{guild.members}</strong> ученици
                    {guild.leaders.length > 0 && <>. Отговаря: <strong>{guild.leaders.join(", ")}</strong></>}
                    {guild.student_leaders.length > 0 && <>. Водят я: <strong>{guild.student_leaders.join(", ")}</strong></>}</p>
                  {guild.tests.length ? guild.tests.map((test) => (
                    <div className="guild-test" key={test.id}>
                      <strong>{test.title}</strong>
                      <span className="muted small">{test.kind_label}, {test.questions_count} въпроса по {test.seconds} s,
                        минава се с {test.pass_percent}%{test.xp > 0 && `, +${test.xp} XP`}</span>
                      {test.problem ? <span className="small">{test.problem}</span> : <span className="small plus">Можеш да го решиш.</span>}
                    </div>
                  )) : <p className="muted small">Още няма тест за тази гилдия.</p>}
                  {(guild.is_main || guild.is_second) && (
                    <div className="guild-actions">
                      {guild.i_lead && <Link className="btn btn-small" to={`/guilds/${guild.id}/lead/`}>Ръководство</Link>}
                      <Link className="btn btn-outline btn-small" to={`/guilds/${guild.id}/wall/`}>Стена</Link>
                      {guild.is_second && !data.next_main_change && (
                        <button type="button" className="btn btn-outline btn-small" disabled={busy} onClick={() => post(guild, "main")}>
                          Направи основна</button>
                      )}
                      <details>
                        <summary>Напусни</summary>
                        <p className="small">За да се върнеш, ще трябва пак да минеш входния тест.</p>
                        <button type="button" className="btn btn-danger btn-small" disabled={busy} onClick={() => post(guild, "leave")}>
                          Да, напускам</button>
                      </details>
                    </div>
                  )}
                </article>
              ))}
            </div>

            {mine.length > 0 && (
              <p className="muted small">Цветът на сайта е на основната ти гилдия и твоят XP се брои за нея. Основната се сменя
                веднъж на {data.main_change_days} дни{data.next_main_change && `, следващата смяна е от ${day(data.next_main_change)}`}.</p>
            )}

            {data.attempts.length > 0 && (
              <section className="section">
                <h2>Моите опити</h2>
                <Table>
                  <thead><tr><th>Тест</th><th>Кога</th><th className="num">Резултат</th><th>Състояние</th></tr></thead>
                  <tbody>
                    {data.attempts.map((attempt) => (
                      <tr key={attempt.id}>
                        <td>{attempt.test}<br /><span className="muted small">{attempt.guild}</span></td>
                        <td className="date">{dayTime(attempt.started_at)}</td>
                        <td className="num">{attempt.correct} от {attempt.total} ({attempt.percent}%)</td>
                        <td><Status status={attempt.status}>{attempt.status_label}</Status></td>
                      </tr>
                    ))}
                  </tbody>
                </Table>
              </section>
            )}
          </>
        );
      }}
    </Page>
  );
}
