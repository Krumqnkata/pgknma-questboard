/*
 * Предизвикателствата между гилдиите: обща цел за периода и лента за всяка гилдия.
 * Показва се в „Гилдии“, в „Ръководство“ и на началната страница (compact).
 * Наградите след края се дават от сървъра (backend/missions/challenges.py).
 */
import { Link } from "react-router-dom";
import { api, app } from "../api";
import { day } from "../format";
import { useAction, useData } from "../hooks";
import { GuildChip, Progress, Status } from "./ui";

function Challenge({ challenge, onCancel }) {
  const { target } = challenge;
  return (
    <article className="tile challenge">
      <header className="challenge-head">
        <div>
          <h3>{challenge.title}</h3>
          <p className="muted small">
            Цел: {target} {challenge.goal_label} за гилдия, от {day(challenge.starts_on)} до {day(challenge.ends_on)}.
            Награда: +{challenge.reward_xp} XP за всеки член на успялата гилдия. Зададено от {challenge.author}.
          </p>
        </div>
        {challenge.settled_at ? <Status>приключило</Status>
          : challenge.is_running ? <Status status="pending">тече</Status> : <Status>предстои</Status>}
      </header>
      <ul className="challenge-rows">
        {challenge.rows.map((row) => (
          <li key={row.guild.id} className={`guild-${row.guild.id}`}>
            <GuildChip guild={row.guild} />
            <Progress value={row.value} max={target} label={`${row.guild.name}: ${row.value} от ${target}`} />
            <span className="challenge-value">{row.value}/{target}</span>
            {row.succeeded && <Status status="approved">успя</Status>}
          </li>
        ))}
      </ul>
      {challenge.can_cancel && (
        <details className="challenge-cancel">
          <summary>Отмени</summary>
          <button type="button" className="btn btn-danger btn-small" onClick={() => onCancel(challenge)}>
            Да, отмени предизвикателството</button>
        </details>
      )}
    </article>
  );
}

/** guildId: показват се само общите и тези за тази гилдия; compact: без приключилите и без бутона. */
export default function ChallengeBoard({ guildId = null, compact = false }) {
  const state = useData(app("challenges/"));
  const { run } = useAction(state.reload);
  if (!state.data) return null;
  const { current, finished, can_create: canCreate } = state.data;
  const mine = (challenge) => !guildId || !challenge.guild || challenge.guild.id === guildId;
  const shown = current.filter(mine);
  if (compact && !shown.length) return null;
  const cancel = (challenge) => run(() => api.post(app(`challenges/${challenge.id}/cancel/`)));
  return (
    <section className="section challenges">
      <div className="section-head">
        <h2>Предизвикателства</h2>
        {canCreate && !compact && <Link to="/challenges/new/">Ново предизвикателство</Link>}
      </div>
      {shown.length ? shown.map((challenge) => <Challenge key={challenge.id} challenge={challenge} onCancel={cancel} />)
        : <p className="muted">Сега няма предизвикателство.{canCreate && " Задайте обща цел за седмицата."}</p>}
      {!compact && finished.filter(mine).length > 0 && (
        <details className="challenges-finished">
          <summary>Приключили</summary>
          {finished.filter(mine).map((challenge) => <Challenge key={challenge.id} challenge={challenge} onCancel={cancel} />)}
        </details>
      )}
    </section>
  );
}
