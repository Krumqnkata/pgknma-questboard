/*
 * „Ръководство“: ученикът ръководител управлява гилдията си като учителя отговорник –
 * проверява заявките, пуска мисии и тестове и сменя описанието.
 * Своите заявки не проверява, а другите вижда само с псевдонимите им (backend/api/app/leaders.py).
 */
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, app } from "../api";
import { day, dayTime } from "../format";
import { useAction, useData, useTitle } from "../hooks";
import Avatar from "../components/Avatar";
import ReviewBox from "../components/ReviewBox";
import { Files, Linkify } from "../components/parts";
import { Empty, Page, PageHead, Status, Table } from "../components/ui";
import ChallengeBoard from "../components/ChallengeBoard";

function Description({ guild, reload }) {
  const [text, setText] = useState(guild.description);
  const { run, busy } = useAction(reload);
  useEffect(() => setText(guild.description), [guild.description]);
  const save = (event) => {
    event.preventDefault();
    run(() => api.post(app(`guilds/${guild.id}/description/`), { description: text }));
  };
  return (
    <form className="panel lead-description" onSubmit={save}>
      <h2>Описание</h2>
      <label className="sr-only" htmlFor="guild-description">Описание на гилдията</label>
      <textarea id="guild-description" rows={3} minLength={10} maxLength={500} value={text}
        onChange={(event) => setText(event.target.value)} />
      <p className="muted small">Вижда се в „Гилдии“ от всички ученици.</p>
      <button type="submit" className="btn btn-small" disabled={busy || text === guild.description}>Запази</button>
    </form>
  );
}

export default function GuildLead() {
  const { id } = useParams();
  const state = useData(app(`guilds/${id}/lead/`));
  useTitle(state.data ? `Ръководство: ${state.data.guild.name}` : "Ръководство");
  return (
    <Page state={state}>
      {(data) => (
        <div className={`guild-${data.guild.id}`}>
          <PageHead title={`Ръководство: ${data.guild.name}`} back={{ to: "/guilds/", label: "Гилдии" }}
            text={`Водиш гилдията${data.co_leaders.length ? ` с ${data.co_leaders.join(", ")}` : ""}${data.teachers.length
              ? `. Учител отговорник: ${data.teachers.join(", ")}` : ""}.`}>
            <Link className="btn" to="/missions/new/">Нова мисия</Link>
            <Link className="btn btn-outline" to={`/guilds/${data.guild.id}/wall/`}>Стена</Link>
            <Link className="btn btn-outline" to="/quests/">Куестове</Link>
            <Link className="btn btn-outline" to="/tests/">Тестове</Link>
          </PageHead>

          <section className="section">
            <h2>Заявки за проверка <span className="muted">{data.claims.length}</span></h2>
            {data.claims.length ? (
              <div className="claim-list">
                {data.claims.map((claim) => (
                  <article key={claim.id} className="panel claim">
                    <header className="claim-head">
                      <div>
                        <Link to={`/missions/${claim.mission.id}/`}><h3>{claim.mission.title}</h3></Link>
                        <p className="muted small">{claim.student}{claim.team.length > 0 && ` с ${claim.team.join(", ")}`},
                          подадена на {dayTime(claim.submitted_at)}</p>
                      </div>
                      <span className="xp-pill">+{claim.mission.xp} XP</span>
                    </header>
                    {claim.evidence && <p className="evidence"><Linkify text={claim.evidence} /></p>}
                    <Files files={claim.files} />
                    <p className="criteria-line"><strong>Критерий:</strong> {claim.mission.criteria}</p>
                    <ReviewBox claim={claim} onDone={state.reload} />
                  </article>
                ))}
              </div>
            ) : (
              <Empty title="Няма заявки за проверка">
                <p>Когато някой заяви мисия на гилдията, ще я видиш тук. Своите заявки не проверяваш.</p>
              </Empty>
            )}
          </section>

          <section className="section">
            <div className="section-head">
              <h2>Мисии на гилдията</h2>
              <Link to="/missions/new/">Нова мисия</Link>
            </div>
            {data.missions.length ? (
              <Table>
                <thead><tr><th>Мисия</th><th className="num">XP</th><th>Срок</th><th className="num">Чакат</th><th>Пусната от</th></tr></thead>
                <tbody>
                  {data.missions.map((mission) => (
                    <tr key={mission.id}>
                      <td><Link to={`/missions/${mission.id}/`}>{mission.title}</Link>
                        {!mission.is_open && <> <Status>затворена</Status></>}
                        <span className="row-links">
                          {mission.is_mine && <Link to={`/missions/${mission.id}/edit/`}>Редактирай</Link>}
                          <Link to={`/missions/new/?copy=${mission.id}`}>Копирай</Link>
                        </span></td>
                      <td className="num">{mission.xp}</td>
                      <td className="date">{day(mission.deadline)}</td>
                      <td className="num">{mission.pending || ""}</td>
                      <td>{mission.is_mine ? "ти" : mission.author}</td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            ) : <p className="muted">Още няма мисии. Пусни първата.</p>}
          </section>

          <ChallengeBoard guildId={data.guild.id} />

          <section className="section lead-cols">
            <div>
              <div className="section-head">
                <h2>Тестове</h2>
                <Link to="/tests/new/">Нов тест</Link>
              </div>
              {data.tests.length ? (
                <ul className="lead-list">
                  {data.tests.map((test) => (
                    <li key={test.id} className="tile">
                      <Link to={`/tests/${test.id}/`}><strong>{test.title}</strong></Link>
                      <span className="muted small">{test.kind_label}, {test.ready} готови въпроса, от {test.author}</span>
                      {!test.is_active && <Status>спрян</Status>}
                    </li>
                  ))}
                </ul>
              ) : <p className="muted">Още няма тестове. Входният тест е пътят на новите членове към гилдията.</p>}
              <p className="muted small">Пускаш тестовете от „Тестове“. Тестовете на гилдията си не решаваш, защото виждаш въпросите.</p>
            </div>
            <Description guild={data.guild} reload={state.reload} />
          </section>

          <section className="section">
            <h2>Членове <span className="muted">{data.members.length}</span></h2>
            <ul className="member-list">
              {data.members.map((member) => (
                <li key={member.id}>
                  <Avatar avatar={member.avatar} size={32} />
                  <span>{member.nickname}</span>
                  {!member.is_main && <span className="tag">втора гилдия</span>}
                </li>
              ))}
            </ul>
          </section>

          {data.attempts.length > 0 && (
            <section className="section">
              <h2>Последни опити на тестовете</h2>
              <Table>
                <thead><tr><th>Ученик</th><th>Тест</th><th className="num">Резултат</th><th>Кога</th></tr></thead>
                <tbody>
                  {data.attempts.map((attempt) => (
                    <tr key={attempt.id}>
                      <td>{attempt.student}</td>
                      <td>{attempt.test}<br /><span className="muted small">{attempt.status_label}</span></td>
                      <td className="num">{attempt.percent}%</td>
                      <td className="date">{dayTime(attempt.started_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            </section>
          )}
        </div>
      )}
    </Page>
  );
}
