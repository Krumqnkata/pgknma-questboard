/*
 * Гилдиите за учителя: кой за коя гилдия отговаря.
 * За своите гилдии учителят вижда членовете, тестовете и последните опити, а и
 * предложенията за мисии от учениците ръководители (backend/missions/leaders.py).
 */
import { Link, NavLink } from "react-router-dom";
import { api, app } from "../api";
import { dayTime } from "../format";
import { useAction, useData, useTitle } from "../hooks";
import { ReasonForm } from "../components/parts";
import { GuildChip, Page, PageHead, Status, Table } from "../components/ui";

/** Предложенията за мисии, на които учителят може да отговори. */
function Proposals({ proposals, reload }) {
  const { run } = useAction(reload);
  if (!proposals.length) return null;
  const decline = (item, reason) => run(() => api.post(app(`proposals/${item.id}/decline/`), { reason }));
  return (
    <section className="section">
      <h2>Предложения за мисии <span className="muted">{proposals.length}</span></h2>
      <p className="muted small">От учениците ръководители на гилдиите. Вие избирате XP и срок, когато я публикувате.</p>
      <ul className="proposal-list">
        {proposals.map((item) => (
          <li key={item.id} className="tile">
            <p><GuildChip guild={item.guild} /> <strong>{item.title}</strong> <span className="muted small">от {item.by}</span></p>
            <p className="small">{item.description}</p>
            <p className="small"><strong>Критерий:</strong> {item.criteria}</p>
            <div className="guild-actions">
              <Link className="btn btn-small" to={`/missions/new/?proposal=${item.id}`}>Направи мисия</Link>
              <ReasonForm label="Откажи" placeholder="Защо? Ученикът ще го види" onSubmit={(reason) => decline(item, reason)} />
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}

/** Двете страници под „Гилдии“ в менюто на учителя. */
export function GuildTabs() {
  return (
    <nav className="tabs" aria-label="Гилдии">
      <NavLink to="/guilds/">Гилдии</NavLink>
      <NavLink to="/tests/" end>Тестове</NavLink>
    </nav>
  );
}

export default function TeacherGuilds() {
  useTitle("Гилдии");
  const state = useData(app("guilds/"));
  return (
    <Page state={state}>
      {(data) => (
        <>
          <GuildTabs />
          <PageHead title="Гилдии" text="Отговорниците се избират от администратора. Мисии и тестове може да прави всеки учител." />
          <Proposals proposals={data.proposals} reload={state.reload} />
          <Table>
            <thead><tr><th>Гилдия</th><th>Отговаря</th><th className="num">Ученици</th></tr></thead>
            <tbody>
              {data.guilds.map((guild) => (
                <tr key={guild.id}>
                  <td><GuildChip guild={guild} /><br /><span className="muted small">{guild.description}</span></td>
                  <td>{guild.leaders.length ? guild.leaders.join(", ") : <span className="muted">няма отговорник</span>}
                    {guild.student_leaders.length > 0 && <><br /><span className="muted small">ученици: {guild.student_leaders.join(", ")}</span></>}</td>
                  <td className="num">{guild.members}</td>
                </tr>
              ))}
            </tbody>
          </Table>

          {data.mine.map((row) => (
            <section key={row.guild.id} className={`section guild-led guild-${row.guild.id}`} aria-labelledby={`guild-${row.guild.id}`}>
              <div className="section-head">
                <h2 id={`guild-${row.guild.id}`}>{row.guild.name}</h2>
                <Link to="/tests/">Пусни тест</Link>
              </div>
              <Table>
                <thead><tr><th>Членове ({row.members.length})</th><th>Псевдоним</th><th>Клас</th><th>Гилдията е</th></tr></thead>
                <tbody>
                  {row.members.map((student) => (
                    <tr key={student.id}><td>{student.name}</td><td>{student.nickname}</td><td>{student.school_class}</td>
                      <td>{student.is_main ? "основна" : "втора"}</td></tr>
                  ))}
                  {!row.members.length && <tr><td colSpan="4" className="muted">Още няма членове.</td></tr>}
                </tbody>
              </Table>
              <h3>Тестове</h3>
              {row.tests.length ? row.tests.map((test) => (
                <p key={test.title}><strong>{test.title}</strong> <span className="muted small">{test.kind_label}, от {test.author}</span></p>
              )) : <p className="muted">Още няма тест за тази гилдия.</p>}
              {row.attempts.length > 0 && (
                <>
                  <h3>Последни опити</h3>
                  <Table>
                    <thead><tr><th>Ученик</th><th>Тест</th><th>Кога</th><th className="num">Резултат</th><th>Състояние</th></tr></thead>
                    <tbody>
                      {row.attempts.map((attempt) => (
                        <tr key={attempt.id}>
                          <td>{attempt.student.name} <span className="muted small">{attempt.student.school_class}</span></td>
                          <td>{attempt.test}</td><td>{dayTime(attempt.started_at)}</td>
                          <td className="num">{attempt.percent}%</td>
                          <td><Status status={attempt.status}>{attempt.status_label}</Status></td>
                        </tr>
                      ))}
                    </tbody>
                  </Table>
                </>
              )}
            </section>
          ))}
        </>
      )}
    </Page>
  );
}
