/*
 * Началната страница на ученика: мозайка от плочки.
 *   поздрав с аватара и кръгче за нивото, опит, монети, серия, монети тази седмица,
 *   следващата стъпка, мисиите за него, значките, заявките, последните движения,
 *   наградите в училище и новините от блога.
 */
import { Link } from "react-router-dom";
import { app } from "../api";
import { day } from "../format";
import { useData, useTitle } from "../hooks";
import { useSession } from "../session";
import Avatar, { Who } from "../components/Avatar";
import Celebrate from "../components/Celebrate";
import Icon from "../components/Icon";
import LevelRing from "../components/LevelRing";
import MissionCard from "../components/MissionCard";
import { Badges, NextStep } from "../components/parts";
import SchoolBoard from "../components/SchoolBoard";
import { Empty, GuildChip, Page, Status } from "../components/ui";
import ChallengeBoard from "../components/ChallengeBoard";

function Hello({ user, stats }) {
  const title = stats.level_title ? stats.level_title[0].toUpperCase() + stats.level_title.slice(1) : "Начинаещ";
  return (
    <section className="tile hello" aria-labelledby="player-name">
      <div className="hello-who">
        <Avatar avatar={user.avatar} size={64} />
        <div>
          <p className="muted">Здравей,</p>
          <h1 id="player-name">{user.nickname}</h1>
          <div className="tags">
            {user.title && <span className="tag tag-reward">{user.title}</span>}
            {user.guilds.map((guild) => <GuildChip key={guild.id} guild={guild} />)}
          </div>
        </div>
      </div>
      <div className="hello-level">
        <LevelRing level={stats.level} percent={stats.progress_percent} />
        <div>
          <strong className="hello-rank">{title}</strong>
          <p className="muted">{stats.next_level ? `още ${stats.xp_to_next_level} XP до ниво ${stats.next_level}` : "най-високото ниво"}</p>
          <div className="form-actions">
            <Link className="btn btn-small" to="/missions/">Към мисиите</Link>
            <Link className="btn btn-small btn-outline" to="/shop/">Магазин</Link>
          </div>
        </div>
      </div>
    </section>
  );
}

function Stat({ kind, icon, value, label, children }) {
  return (
    <div className={`tile stat stat-${kind}`}>
      <span className="stat-icon" aria-hidden="true"><Icon name={icon} size={20} /></span>
      <b>{value}</b>
      <span>{label}</span>
      {children}
    </div>
  );
}

function FirstSteps({ steps }) {
  return (
    <section className="tile first-steps section">
      <h2>Първи стъпки</h2>
      <p className="muted">Мисия, после XP и монети, после награда и следващата мисия.</p>
      <ul className="checklist">
        {steps.map((step) => (
          <li key={step.title} className={step.done ? "is-done" : ""}>
            <i aria-hidden="true">{step.done ? "✓" : ""}</i>
            {step.done ? <span>{step.title} <span className="sr-only">(готово)</span></span>
              : <span><Link to={step.link}>{step.title}</Link><br /><span className="muted small">{step.hint}</span></span>}
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function Home() {
  useTitle("Начало");
  const { user } = useSession();
  const state = useData(app("home/"));

  return (
    <Page state={state}>
      {(data) => {
        const { stats } = data;
        const week = Math.round((stats.coins_this_week * 100) / (stats.weekly_limit || 1));
        return (
          <>
            <div className="bento">
              <Hello user={user} stats={stats} />
              <Stat kind="xp" icon="bolt" value={stats.xp} label="опит (XP)" />
              <Stat kind="coin" icon="coin" value={stats.coins} label={stats.coins === 1 ? "монета" : "монети"} />
              <Stat kind="streak" icon="flame" value={stats.streak} label={stats.streak === 1 ? "седмица подред" : "седмици подред"} />
              <Stat kind="week" icon="calendar" value={`${stats.coins_this_week}/${stats.weekly_limit}`} label="монети тази седмица">
                <span className="mini-bar" aria-hidden="true"><i style={{ width: `${week}%` }} /></span>
              </Stat>
              <NextStep cycle={data.cycle} className="tile wide" />
            </div>

            {data.first_steps.length > 0 && <FirstSteps steps={data.first_steps} />}

            <ChallengeBoard compact guildId={user?.guild_id} />

            <section className="section">
              <div className="section-head">
                <h2>Мисии за теб</h2>
                <Link to="/missions/">Всички мисии</Link>
              </div>
              {data.suggested.length ? (
                <div className="mission-grid">
                  {data.suggested.map((mission) => <MissionCard key={mission.id} mission={mission} maxXp={data.max_xp} />)}
                </div>
              ) : <Empty>Нямаш нови мисии: заявил си всички активни. Провери пак по-късно.</Empty>}
            </section>

            {data.badges.length > 0 && (
              <section className="section">
                <div className="section-head">
                  <h2>Значки</h2>
                  <span className="muted">{data.badges.filter((b) => b.earned).length} от {data.badges.length}</span>
                </div>
                <Badges badges={data.badges} />
              </section>
            )}

            <div className="columns section">
              <section className="tile" id="moite-zayavki">
                <h2>Моите заявки</h2>
                {data.claims.length ? (
                  <ul className="list">
                    {data.claims.map((claim) => (
                      <li key={claim.id}>
                        <Link to={`/missions/${claim.mission.id}/`}>{claim.mission.title}</Link>
                        <Status status={claim.status}>{claim.status_label}</Status>
                        {claim.review_comment && <p className="teacher-note">{claim.review_comment}</p>}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <Empty>
                    <p>Още нямаш заявки. Избери мисия и я изпълни.</p>
                    <Link className="btn btn-small" to="/missions/">Към мисиите</Link>
                  </Empty>
                )}
              </section>

              <section className="tile">
                <h2>Последни движения</h2>
                {data.xp_history.length || data.coin_history.length ? (
                  <ul className="list">
                    {data.xp_history.map((entry, index) => (
                      <li key={`xp${index}`}><span className="amount amount-xp">+{entry.amount} XP</span><span>{entry.reason}</span></li>
                    ))}
                    {data.coin_history.map((entry, index) => (
                      <li key={`c${index}`}>
                        <span className={`amount ${entry.amount > 0 ? "amount-coin" : "amount-minus"}`}>
                          {entry.amount > 0 && "+"}{entry.text}</span>
                        <span>{entry.reason}</span>
                      </li>
                    ))}
                  </ul>
                ) : <Empty>Тук ще видиш опита и монетите, които печелиш и харчиш.</Empty>}
              </section>
            </div>

            {data.awards.length > 0 && (
              <section className="tile section">
                <h2>Последни награди в училище</h2>
                <ul className="list awards">
                  {data.awards.map((award, index) => (
                    <li key={index}>
                      <Who student={award.student} />
                      <span>получи {award.kind} <strong>{award.text}</strong></span>
                      <time className="muted small" dateTime={award.at}>{day(award.at)}</time>
                    </li>
                  ))}
                </ul>
              </section>
            )}

            <SchoolBoard />
            <Celebrate items={data.celebrations} nickname={user.nickname} />
          </>
        );
      }}
    </Page>
  );
}
