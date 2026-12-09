/*
 * Страницата на мисия.
 *   ученик: какво да направи, заявката му, удължен срок и подсказка от асистента;
 *   учител: описанието и всички заявки, които потвърждава или отказва.
 */
import { Fragment } from "react";
import { Link, useParams } from "react-router-dom";
import { api, app } from "../api";
import { copyLink, dayTime, fullDate } from "../format";
import { useAction, useData, useTitle } from "../hooks";
import { useSession } from "../session";
import SchemaForm from "../components/Form";
import { Files, Linkify, ReasonForm } from "../components/parts";
import { GuildChip, Page, PageHead, Status, Table } from "../components/ui";
import ReviewBox from "../components/ReviewBox";

function Facts({ mission, myDeadline, canClaim, teacher }) {
  const later = myDeadline && new Date(myDeadline) > new Date(mission.deadline);
  return (
    <dl className="facts">
      {mission.is_homework ? (
        <><dt>Домашна по</dt><dd>{mission.subject}</dd><dt>Класове</dt><dd>{mission.school_classes.join(", ")}</dd></>
      ) : <><dt>Гилдия</dt><dd><GuildChip guild={mission.guild} /></dd></>}
      <dt>Опит</dt><dd className="xp-value">{mission.xp} XP{mission.is_group && " на човек"}</dd>
      {mission.quest && <><dt>Куест</dt><dd>Стъпка {mission.quest.step} от{" "}
        <Link to={`/quests/${mission.quest.id}/`}>„{mission.quest.title}“</Link></dd></>}
      {mission.repeat && <><dt>Повтаря се</dt><dd>{mission.repeat}</dd></>}
      {mission.is_group && <><dt>Отбор</dt><dd>от {mission.team_min} до {mission.team_max} ученици</dd></>}
      {mission.reward_badge && <><dt>Значка</dt><dd>{mission.reward_badge}</dd></>}
      {mission.reward_item && <><dt>Награда</dt><dd>{mission.reward_item.name}
        {mission.reward_item.sponsor && <><br /><span className="muted small">от {mission.reward_item.sponsor}</span></>}</dd></>}
      <dt>Срок</dt>
      <dd>{fullDate(mission.deadline)}{!teacher && canClaim && later && <><br /><strong>за теб: {dayTime(myDeadline)}</strong></>}</dd>
      <dt>Състояние</dt>
      <dd>{!mission.is_active ? "спряна" : mission.is_open || canClaim ? "приема заявки" : "срокът изтече"}</dd>
      {teacher && (
        <>
          <dt>Подсказки</dt><dd>{mission.hints_allowed ? "разрешени" : "забранени"}</dd>
          <dt>Удължен срок</dt>
          <dd>{mission.extensions_allowed ? "разрешен" : "забранен"}
            {mission.extensions.map((item) => <span key={item.student} className="small"><br />{item.student} до {dayTime(item.until)}</span>)}</dd>
          <dt>Проверяват</dt><dd>{mission.reviewers.join(", ")}</dd>
        </>
      )}
    </dl>
  );
}

function Description({ mission, student }) {
  return (
    <section className="panel brief">
      <h2>{student ? "Какво трябва да направиш" : "Описание"}</h2>
      <p className="pre">{mission.description}</p>
      <h3>Критерий за изпълнение</h3>
      <p className="pre criteria">{mission.criteria}</p>
      {mission.files.length > 0 && <><h3>Файлове към мисията</h3><Files files={mission.files} /></>}
    </section>
  );
}

function StudentView({ data, reload }) {
  const { mission, claim } = data;
  const { run, busy } = useAction(reload);
  const post = (path) => run(() => api.post(app(`missions/${mission.id}/${path}/`)));

  return (
    <div className="mission-layout">
      <div>
        <Description mission={mission} student />
        <section className="panel">
          <h2>Твоята заявка</h2>
          {claim && (
            <div className="my-claim">
              <div className="row">
                <Status status={claim.status}>{claim.status_label}</Status>
                <span className="muted small">подадена на {dayTime(claim.submitted_at)}</span>
              </div>
              {claim.captain && <p>Ти си в отбора на <strong>{claim.captain}</strong>.</p>}
              {data.team.length > 1 && (
                <p className="tags"><span className="muted small">Отбор:</span>
                  {data.team.map((member) => <span key={member.nickname} className="tag">{member.nickname}{member.is_captain && ", капитан"}</span>)}</p>
              )}
              {claim.captain && claim.status === "pending" && (
                <button type="button" className="btn btn-outline btn-small" disabled={busy} onClick={() => post("leave-team")}>
                  Напусни отбора</button>
              )}
              {claim.evidence && <p className="evidence"><Linkify text={claim.evidence} /></p>}
              <Files files={claim.files} />
              {claim.review_comment && <p className="teacher-note"><strong>{claim.reviewer}:</strong> {claim.review_comment}</p>}
            </div>
          )}
          {data.locked && <p className="note">{data.locked}{" "}
            <Link to={`/quests/${mission.quest.id}/`}>Към куеста</Link></p>}
          {data.is_mine && (
            <p className="muted">Ти пусна тази мисия. Заявките по нея проверяваш в
              {" "}<Link to={`/guilds/${mission.guild?.id}/lead/`}>„Ръководство“</Link>.</p>
          )}
          {data.can_claim ? (
            <>
              {claim && <p>Заявката е отказана. Поправи каквото трябва и я подай отново до {dayTime(data.my_deadline)}.</p>}
              {claim?.files.length > 0 && <p className="muted small">Ако прикачиш нови файлове, те заменят старите.</p>}
              <SchemaForm schema={data.claim_form} action={app(`missions/${mission.id}/claim/`)} submit="Заяви изпълнение"
                onDone={reload} />
            </>
          ) : !claim && !data.is_mine && !data.locked && (
            <p className="muted">{data.can_extend ? "Срокът мина, но още можеш да го удължиш." : "Мисията вече не приема заявки."}</p>
          )}
        </section>
      </div>

      <aside className="side">
        <section className="panel"><Facts mission={mission} myDeadline={data.my_deadline} canClaim={data.can_claim} /></section>
        {data.can_extend && (
          <section className="panel panel-tip">
            <h3>Трябва ти още време?</h3>
            {data.passes ? (
              <>
                <p className="muted small">Срокът се мести само за теб с {data.extension_days} дни. Може веднъж за тази мисия. Имаш {data.passes}.</p>
                <button type="button" className="btn btn-outline btn-small" disabled={busy} onClick={() => post("extend")}>
                  Използвай „Удължен срок“</button>
              </>
            ) : (
              <p className="muted small">С „Удължен срок“ срокът се мести само за теб с {data.extension_days} дни.{" "}
                <Link to="/shop/">Вземи го от магазина.</Link></p>
            )}
          </section>
        )}
        {((mission.hints_allowed && data.can_claim) || data.hints.length > 0) && (
          <section className="panel panel-tip">
            <h3>Подсказка от асистента</h3>
            {data.hints.map((hint, index) => (
              <div className="hint" key={index}>
                <p className="pre">{hint.text}</p>
                <p className="muted small">{dayTime(hint.created_at)}</p>
              </div>
            ))}
            {mission.hints_allowed && data.can_claim && (data.hint_tokens ? (
              <>
                <p className="muted small">Подсказката дава насока, а не готово решение. Имаш {data.hint_tokens}{" "}
                  {data.hint_tokens === 1 ? "подсказка" : "подсказки"}.</p>
                <button type="button" className="btn btn-outline btn-small" disabled={busy} onClick={() => post("hint")}>
                  {busy ? "Асистентът мисли..." : "Използвай 1 подсказка"}</button>
              </>
            ) : <p className="muted small">Нямаш подсказка. <Link to="/shop/">Купи от магазина.</Link></p>)}
          </section>
        )}
      </aside>
    </div>
  );
}

function TeacherView({ data, reload }) {
  const { mission, claims } = data;
  const { run } = useAction(reload);
  const undo = (claim, why) => run(() => api.post(app(`claims/${claim.id}/undo/`), { why }));

  return (
    <>
      <div className="mission-layout">
        <Description mission={mission} />
        <aside className="side">
          <section className="panel">
            <Facts mission={mission} teacher />
            <div className="form-actions">
              {data.is_author && <Link className="btn btn-outline btn-small" to={`/missions/${mission.id}/edit/`}>Редактирай</Link>}
              <Link className="btn btn-outline btn-small" to={copyLink(mission)}>Копирай</Link>
            </div>
          </section>
        </aside>
      </div>

      <section className="section">
        <div className="section-head"><h2>Заявки ({claims.length})</h2></div>
        {claims.length ? (
          <Table>
            <thead><tr><th>Ученик</th><th>Доказателство</th><th>Подадена</th><th>Състояние</th></tr></thead>
            <tbody>
              {claims.map((claim) => (
                <Fragment key={claim.id}>
                  <tr>
                    <td>{claim.student.name}<br /><span className="muted small">{claim.student.nickname}, {claim.student.school_class}</span>
                      {claim.captain && <><br /><span className="tag">в отбора на {claim.captain}</span></>}</td>
                    <td><Linkify text={claim.evidence} /><Files files={claim.files} /></td>
                    <td className="date">{dayTime(claim.submitted_at)}{claim.is_extended && <><br /><span className="tag">удължен срок</span></>}</td>
                    <td>
                      <Status status={claim.status}>{claim.status_label}</Status>
                      {claim.review_comment && <p className="teacher-note small">{claim.review_comment}</p>}
                      {claim.status === "approved" && <ReasonForm onSubmit={(why) => undo(claim, why)} />}
                    </td>
                  </tr>
                  {claim.can_review && (
                    <tr className="review-row"><td colSpan="4"><ReviewBox claim={claim} onDone={reload} /></td></tr>
                  )}
                </Fragment>
              ))}
            </tbody>
          </Table>
        ) : <p className="muted">Още няма заявки по тази мисия.</p>}
      </section>
    </>
  );
}

export default function MissionDetail() {
  const { id } = useParams();
  const { user } = useSession();
  const state = useData(app(`missions/${id}/`));
  useTitle(state.data?.mission.title);
  const teacher = user.role === "teacher";

  return (
    <Page state={state}>
      {(data) => (
        <>
          <PageHead title={data.mission.title} back={{ to: "/missions/", label: teacher ? "Моите мисии" : "Всички мисии" }} />
          {teacher ? <TeacherView data={data} reload={state.reload} /> : <StudentView data={data} reload={state.reload} />}
        </>
      )}
    </Page>
  );
}
