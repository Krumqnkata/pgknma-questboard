/*
 * Куестовете: поредици от мисии, в които следващата стъпка се отключва след предишната.
 * Ученикът вижда докъде е стигнал, а учителят и ученикът ръководител – куестовете си.
 * Правилата са в backend/missions/quests.py.
 */
import { Link } from "react-router-dom";
import { app } from "../api";
import { useData, useTitle } from "../hooks";
import { Empty, GuildChip, Page, PageHead, Progress, Status, Table } from "../components/ui";

function QuestCard({ quest }) {
  return (
    <article className={`tile quest-card${quest.guild ? ` guild-${quest.guild.id}` : ""}`}>
      <header className="quest-card-head">
        {quest.guild ? <GuildChip guild={quest.guild} /> : <span className="tag">за всички</span>}
        <span className="xp-pill">+{quest.reward_xp} XP накрая</span>
      </header>
      <h3><Link to={`/quests/${quest.id}/`}>{quest.title}</Link></h3>
      <p className="muted small">{quest.description}</p>
      <Progress value={quest.done} max={quest.steps} label={`Стъпки: ${quest.done} от ${quest.steps}`} />
      <p className="small">
        {quest.is_complete ? <Status status="approved">завършен</Status>
          : <>Стъпка {quest.done + 1} от {quest.steps}: <Link to={`/missions/${quest.current.id}/`}>{quest.current.title}</Link></>}
        {quest.reward_badge && <span className="muted"> Значка накрая: {quest.reward_badge}.</span>}
      </p>
    </article>
  );
}

export default function Quests() {
  useTitle("Куестове");
  const state = useData(app("quests/"));
  return (
    <Page state={state}>
      {(data) => (
        <>
          <PageHead title="Куестове" back={{ to: "/missions/", label: "Мисии" }}
            text="Поредица от мисии: следващата стъпка се отключва, когато предишната е потвърдена. След последната идва бонусът.">
            {data.can_create && <Link className="btn" to="/quests/new/">Нов куест</Link>}
          </PageHead>

          {data.quests && (data.quests.length ? (
            <div className="quest-grid section">
              {data.quests.map((quest) => <QuestCard key={quest.id} quest={quest} />)}
            </div>
          ) : (
            <Empty title="Още няма куестове">
              <p>Когато учител или ръководител на гилдия пусне куест, ще го видиш тук.</p>
            </Empty>
          ))}

          {data.managed.length > 0 && (
            <section className="section">
              <h2>{data.quests ? "Куестове, които водиш" : "Вашите куестове"}</h2>
              <Table>
                <thead><tr><th>Куест</th><th>Гилдия</th><th className="num">Стъпки</th><th className="num">Завършили</th><th>Състояние</th></tr></thead>
                <tbody>
                  {data.managed.map((quest) => (
                    <tr key={quest.id}>
                      <td><Link to={`/quests/${quest.id}/`}><strong>{quest.title}</strong></Link></td>
                      <td>{quest.guild ? <GuildChip guild={quest.guild} /> : <span className="muted">всички</span>}</td>
                      <td className="num">{quest.steps}</td>
                      <td className="num">{quest.completions}</td>
                      <td>{quest.is_active ? <Status status="approved">активен</Status> : <Status>спрян</Status>}</td>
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
