/*
 * Плочка за мисия: в светлия цвят на гилдията (домашните са в тюркоазено),
 * с иконата на гилдията, наградата в XP, трудността и срока.
 * Трудността е според XP спрямо най-многото позволено (format.js → difficulty).
 */
import { Link } from "react-router-dom";
import { day, difficulty, isNew, isSoon, timeLeft } from "../format";
import Icon, { GuildIcon } from "./Icon";
import { Status } from "./ui";

export default function MissionCard({ mission, maxXp }) {
  const level = difficulty(mission.xp, maxXp);
  const claim = mission.claim;
  const guild = mission.is_homework ? "homework" : mission.guild?.id;
  return (
    <Link to={`/missions/${mission.id}/`} className={`mission guild-${guild}`}>
      <div className="mission-top">
        <span className="mission-icon" aria-hidden="true">
          {mission.is_homework ? <Icon name="book" size={20} /> : <GuildIcon guild={mission.guild} size={20} />}
        </span>
        <span className="mission-source">{mission.source}</span>
        <span className="xp-pill">+{mission.xp} XP</span>
      </div>
      <h3>{mission.title}</h3>
      <p className="mission-text">{mission.description}</p>
      <div className="tags">
        <span className={`tag level-${level.slug}`}>{level.name.toLowerCase()}</span>
        {mission.is_homework && <span className="tag">домашна</span>}
        {mission.is_group && <span className="tag">отборна, до {mission.team_max}</span>}
        {mission.repeat && <span className="tag">{mission.repeat}</span>}
        {mission.quest && <span className="tag">куест, стъпка {mission.quest.step}</span>}
        {mission.has_reward && <span className="tag tag-reward"><Icon name="gift" size={13} />награда</span>}
        {!claim && isNew(mission.created_at) && <span className="tag tag-new">нова</span>}
        {mission.is_extended && <span className="tag">удължен срок</span>}
      </div>
      <div className="mission-foot">
        {claim ? <Status status={claim.status}>{claim.status === "approved" ? "✓ " : ""}{claim.status_label}</Status>
          : <span className={isSoon(mission.deadline) ? "soon" : ""}><Icon name="clock" size={15} />
            {isSoon(mission.deadline) ? timeLeft(mission.deadline) : `до ${day(mission.deadline)}`}</span>}
        <span className="muted">{mission.done_count ? `изпълнили ${mission.done_count}` : "бъди първият"}</span>
      </div>
    </Link>
  );
}
