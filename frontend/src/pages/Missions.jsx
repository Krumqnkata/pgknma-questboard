/*
 * Активните мисии за ученика, с филтър по гилдия и за домашните.
 * Филтърът е в браузъра: всички мисии вече са заредени.
 */
import { useState } from "react";
import { Link } from "react-router-dom";
import { app } from "../api";
import { dayTime } from "../format";
import { useData, useTitle } from "../hooks";
import MissionCard from "../components/MissionCard";
import { GuildIcon } from "../components/Icon";
import { Empty, Page, PageHead } from "../components/ui";

export default function Missions() {
  useTitle("Мисии");
  const state = useData(app("missions/"));
  const [filter, setFilter] = useState("all");

  return (
    <Page state={state}>
      {(data) => {
        const homework = data.missions.filter((mission) => mission.is_homework);
        const shown = data.missions.filter((mission) => filter === "all"
          || (filter === "homework" ? mission.is_homework : mission.guild?.id === filter));
        return (
          <>
            <PageHead title="Активни мисии" text="Избери мисия, изпълни я и заяви изпълнението. Учителят ще я провери.">
              <Link className="btn btn-outline" to="/quests/">Куестове</Link>
            </PageHead>
            <div className="filters" role="group" aria-label="Филтър по гилдия">
              <button type="button" aria-pressed={filter === "all"} onClick={() => setFilter("all")}>
                Всички <span className="muted">{data.missions.length}</span></button>
              {homework.length > 0 && (
                <button type="button" className="chip-homework" aria-pressed={filter === "homework"}
                  onClick={() => setFilter("homework")}>Домашни <span className="muted">{homework.length}</span></button>
              )}
              {data.guilds.map((guild) => (
                <button key={guild.id} type="button" className={`guild-${guild.id}`} aria-pressed={filter === guild.id}
                  onClick={() => setFilter(guild.id)}>
                  <GuildIcon guild={guild} size={14} />{guild.name}{guild.is_mine && <span className="muted"> (твоя)</span>}
                </button>
              ))}
            </div>

            {shown.length ? (
              <div className="mission-grid section">
                {shown.map((mission) => <MissionCard key={mission.id} mission={mission} maxXp={data.max_xp} />)}
              </div>
            ) : <Empty title="Няма активни мисии">Провери пак по-късно.</Empty>}

            {data.to_extend.length > 0 && (
              <section className="panel section">
                <h2>Срокът току-що мина</h2>
                <p className="muted">Имаш „Удължен срок“ ({data.passes}). Отвори мисията и го използвай, ако ти трябва още време.</p>
                <ul className="plain-list">
                  {data.to_extend.map((mission) => (
                    <li key={mission.id}><Link to={`/missions/${mission.id}/`}>{mission.title}</Link>{" "}
                      <span className="muted small">{mission.source}, срокът беше до {dayTime(mission.deadline)}</span></li>
                  ))}
                </ul>
              </section>
            )}
          </>
        );
      }}
    </Page>
  );
}
