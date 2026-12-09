/*
 * Страницата на куест: стъпките по ред. Ученикът вижда кои е минал, коя е отключена
 * и кои са заключени; авторът (или ръководителят на гилдията) добавя стъпки.
 */
import { Link, useParams } from "react-router-dom";
import { app } from "../api";
import { day } from "../format";
import { useData, useTitle } from "../hooks";
import Icon from "../components/Icon";
import { GuildChip, Page, PageHead, Progress, Status } from "../components/ui";

const STATE = {
  done: { label: "минал", status: "approved", icon: "tick" },
  open: { label: "отключена", status: "pending", icon: "flag" },
  locked: { label: "заключена", status: null, icon: "lock" },
};

export default function QuestDetail() {
  const { id } = useParams();
  const state = useData(app(`quests/${id}/`));
  useTitle(state.data?.quest.title || "Куест");
  return (
    <Page state={state}>
      {({ quest, steps, can_manage: manages, completions, completed_at: completedAt }) => {
        const done = steps.filter((step) => step.state === "done").length;
        return (
          <div className={quest.guild ? `guild-${quest.guild.id}` : ""}>
            <PageHead title={quest.title} back={{ to: "/quests/", label: "Куестове" }} text={quest.description}>
              {manages && <Link className="btn" to={`/missions/new/?quest=${quest.id}`}>Добави стъпка</Link>}
              {manages && <Link className="btn btn-outline" to={`/quests/${quest.id}/edit/`}>Редактирай</Link>}
            </PageHead>

            <div className="quest-summary section">
              {quest.guild ? <GuildChip guild={quest.guild} /> : <span className="tag">за всички ученици</span>}
              <span className="xp-pill">+{quest.reward_xp} XP накрая</span>
              {quest.reward_badge && <span className="tag tag-reward">значка „{quest.reward_badge}“</span>}
              {!quest.is_active && <Status>спрян</Status>}
              {manages && <span className="muted small">Завършили: {completions}. Пуснат от {quest.author}.</span>}
            </div>

            {steps[0]?.state && (
              <div className="section">
                <Progress value={done} max={steps.length} label={`Минати стъпки: ${done} от ${steps.length}`} />
                <p className="small">{completedAt ? `Завърши куеста на ${day(completedAt)}.`
                  : `Минати ${done} от ${steps.length} стъпки.`}</p>
              </div>
            )}

            {steps.length ? (
              <ol className="quest-steps">
                {steps.map((step) => {
                  const look = STATE[step.state] || { icon: "flag" };
                  return (
                    <li key={step.id} className={`tile quest-step${step.state ? ` is-${step.state}` : ""}`}>
                      <span className="quest-step-number" aria-hidden="true">
                        {step.state ? <Icon name={look.icon} size={18} /> : step.quest.step}
                      </span>
                      <div>
                        <p className="muted small">Стъпка {step.quest.step}</p>
                        <h3>{step.state === "locked" ? step.title
                          : <Link to={`/missions/${step.id}/`}>{step.title}</Link>}</h3>
                        <p className="small muted">{step.xp} XP, срок до {day(step.deadline)}</p>
                      </div>
                      {look.label && <Status status={look.status}>{look.label}</Status>}
                    </li>
                  );
                })}
              </ol>
            ) : (
              <p className="muted">Още няма стъпки.{manages && " Добавете първата с „Добави стъпка“."}</p>
            )}
          </div>
        );
      }}
    </Page>
  );
}
