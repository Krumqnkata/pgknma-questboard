/*
 * „Моите постижения“: изпълнените мисии, значките, куестовете, гилдиите и тестовете
 * на ученика, а отделно – сертификат, подреден за лист A4. „Запази като PDF“ отваря
 * печата на браузъра, където се избира „Запиши като PDF“ (styles/pages.css → @media print).
 */
import { Link } from "react-router-dom";
import { app } from "../api";
import { dayYear } from "../format";
import { useData, useTitle } from "../hooks";
import Icon from "../components/Icon";
import { Empty, GuildChip, Page, PageHead, Table } from "../components/ui";

function Totals({ totals }) {
  const items = [
    ["missions", "изпълнени мисии", "flag"],
    ["xp", "опит (XP)", "bolt"],
    ["level", `ниво${totals.level_name ? `, ${totals.level_name}` : ""}`, "trophy"],
    ["badges", "значки", "star"],
    ["quests", "завършени куеста", "crown"],
    ["tests", "минати теста", "check"],
  ];
  return (
    <div className="portfolio-totals">
      {items.map(([key, label, icon]) => (
        <div key={key} className="portfolio-total">
          <Icon name={icon} size={20} /><b>{totals[key]}</b><span>{label}</span>
        </div>
      ))}
    </div>
  );
}

export default function Portfolio() {
  useTitle("Моите постижения");
  const state = useData(app("portfolio/"));
  return (
    <Page state={state}>
      {(data) => (
        <>
          <PageHead title="Моите постижения" back={{ to: "/profile/", label: "Профил" }}
            text="Всичко, което си направил в Questboard. Сертификатът е за CV или за кандидатстване.">
            <Link className="btn" to="/portfolio/certificate/">Сертификат (PDF)</Link>
          </PageHead>
          <Totals totals={data.totals} />

          <section className="section">
            <h2>Изпълнени мисии</h2>
            {data.missions.length ? (
              <Table>
                <thead><tr><th>Мисия</th><th>Гилдия или предмет</th><th className="num">XP</th><th>Потвърдена</th></tr></thead>
                <tbody>
                  {data.missions.map((mission, index) => (
                    <tr key={`${mission.id}-${index}`}>
                      <td><Link to={`/missions/${mission.id}/`}>{mission.title}</Link></td>
                      <td>{mission.guild ? <GuildChip guild={mission.guild} /> : mission.source}</td>
                      <td className="num xp-value">{mission.xp}</td>
                      <td className="date">{dayYear(mission.at)}</td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            ) : <Empty title="Още няма потвърдени мисии"><p>Когато учител потвърди твоя заявка, мисията ще е тук.</p></Empty>}
          </section>

          <div className="columns section">
            <section className="tile">
              <h2>Значки</h2>
              {data.badges.length ? (
                <ul className="portfolio-list">
                  {data.badges.map((badge) => (
                    <li key={badge.name}><Icon name={badge.icon} size={18} />
                      <span><strong>{badge.name}</strong><br /><span className="muted small">{badge.description}</span></span></li>
                  ))}
                </ul>
              ) : <p className="muted">Още нямаш значки.</p>}
            </section>
            <section className="tile">
              <h2>Куестове и тестове</h2>
              {data.quests.length + data.tests.length ? (
                <ul className="portfolio-list">
                  {data.quests.map((quest) => (
                    <li key={`q${quest.id}`}><Icon name="crown" size={18} />
                      <span>Куест „{quest.title}“<br /><span className="muted small">{dayYear(quest.at)}</span></span></li>
                  ))}
                  {data.tests.map((test, index) => (
                    <li key={`t${index}`}><Icon name="check" size={18} />
                      <span>{test.title}, {test.percent}%<br /><span className="muted small">{dayYear(test.at)}</span></span></li>
                  ))}
                </ul>
              ) : <p className="muted">Още няма завършени куестове и минати тестове.</p>}
              {data.guilds.length > 0 && <p className="tags">Гилдии: {data.guilds.map((guild) => <GuildChip key={guild.id} guild={guild} />)}</p>}
              {data.leads.length > 0 && <p className="small">Ученик ръководител на {data.leads.map((guild) => guild.name).join(", ")}.</p>}
            </section>
          </div>
        </>
      )}
    </Page>
  );
}

export function Certificate() {
  useTitle("Сертификат");
  const state = useData(app("portfolio/"));
  return (
    <Page state={state}>
      {(data) => (
        <>
          <div className="no-print certificate-actions">
            <Link className="btn btn-outline" to="/portfolio/">Назад</Link>
            <button type="button" className="btn" onClick={() => window.print()}>Запази като PDF</button>
            <p className="muted small">В прозореца за печат избери „Запиши като PDF“.</p>
          </div>
          <article className="certificate">
            <header className="certificate-head">
              {data.school.logo_url && <img src={data.school.logo_url} alt="" />}
              <span>{data.school.name}</span>
            </header>
            <p className="certificate-kicker">Удостоверение</p>
            <h1>{data.student.name}</h1>
            <p className="certificate-lead">
              {data.student.school_class && `${data.student.school_class} клас. `}Участва в училищната платформа
              Questboard с мисии от училищния живот{data.guilds.length > 0 && `, в гилдия ${data.guilds.map((guild) => guild.name).join(" и ")}`}
              {data.leads.length > 0 && `, и води гилдия ${data.leads.map((guild) => guild.name).join(", ")}`}.
            </p>
            <Totals totals={data.totals} />
            {data.badges.length > 0 && (
              <section>
                <h2>Значки</h2>
                <p>{data.badges.map((badge) => badge.name).join(", ")}</p>
              </section>
            )}
            {data.missions.length > 0 && (
              <section>
                <h2>Изпълнени мисии{data.missions.length > 12 ? " (последните 12)" : ""}</h2>
                <ul className="certificate-missions">
                  {data.missions.slice(0, 12).map((mission, index) => (
                    <li key={`${mission.id}-${index}`}>{mission.title}<span>{dayYear(mission.at)}</span></li>
                  ))}
                </ul>
              </section>
            )}
            <footer className="certificate-foot">
              <span>{dayYear(data.today)}</span>
              <span className="certificate-sign">Класен ръководител</span>
              <span className="certificate-sign">Директор</span>
            </footer>
          </article>
        </>
      )}
    </Page>
  );
}
