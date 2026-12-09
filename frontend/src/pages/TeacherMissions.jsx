/* Мисиите на учителя: своите и тези, на които е заместник при проверката. */
import { Link } from "react-router-dom";
import { app } from "../api";
import { copyLink, dayTime } from "../format";
import { useData, useTitle } from "../hooks";
import { GuildChip, Page, PageHead, Status, Table } from "../components/ui";

export default function TeacherMissions() {
  useTitle("Моите мисии");
  const state = useData(app("missions/"));
  return (
    <Page state={state}>
      {(data) => (
        <>
          <PageHead title="Моите мисии"
            text="Мисиите, които сте публикували или проверявате като заместник, и колко заявки чакат проверка.">
            <Link className="btn btn-outline" to="/quests/">Куестове</Link>
            <Link className="btn btn-outline" to="/homework/new/">Нова домашна</Link>
            <Link className="btn" to="/missions/new/">Нова мисия</Link>
          </PageHead>
          {data.missions.length ? (
            <Table>
              <thead><tr><th>Мисия</th><th>Гилдия или предмет</th><th className="num">XP</th><th>Срок</th><th>Заявки</th><th>Състояние</th></tr></thead>
              <tbody>
                {data.missions.map((mission) => (
                  <tr key={mission.id}>
                    <td><Link to={`/missions/${mission.id}/`}><strong>{mission.title}</strong></Link>
                      {mission.author && <><br /><span className="tag">заместник на {mission.author}</span></>}
                      {mission.is_group && <><br /><span className="tag">отборна</span></>}
                      {mission.repeat && <><br /><span className="tag">повтаря се {mission.repeat}</span></>}
                      <br /><Link className="small" to={copyLink(mission)}>Копирай</Link></td>
                    <td>{mission.is_homework ? <><span className="tag tag-homework">Домашна</span> {mission.subject}</>
                      : <GuildChip guild={mission.guild} />}</td>
                    <td className="num xp-value">{mission.xp}</td>
                    <td className="date">{dayTime(mission.deadline)}</td>
                    <td>{mission.claims_count}{" "}
                      {mission.pending_count > 0 && <Status status="pending">{mission.pending_count} чакат</Status>}</td>
                    <td>{!mission.is_active ? <Status>спряна</Status> : mission.is_open
                      ? <Status status="approved">активна</Status> : <Status>срокът изтече</Status>}</td>
                  </tr>
                ))}
              </tbody>
            </Table>
          ) : (
            <section className="panel empty-panel">
              <h2>Още нямате мисии</h2>
              <p className="muted">Опишете задача, която учениците могат да изпълнят. Асистентът може да предложи чернова.</p>
              <Link className="btn" to="/missions/new/">Създай първата мисия</Link>
            </section>
          )}
        </>
      )}
    </Page>
  );
}
