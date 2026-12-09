/*
 * Страницата на ученик ръководител на гилдия („от ученици за ученици“).
 * Първа проверка на заявките, предложения за мисии, членовете и последните тестове.
 * Оттук не се дават точки: XP идва само след решение на учител (backend/missions/leaders.py).
 */
import { useState } from "react";
import { useParams } from "react-router-dom";
import { api, app } from "../api";
import { dayTime } from "../format";
import { useAction, useData, useTitle } from "../hooks";
import Avatar from "../components/Avatar";
import SchemaForm from "../components/Form";
import { Files, Linkify } from "../components/parts";
import { Empty, GuildChip, Page, PageHead, Status, Table } from "../components/ui";

const PROPOSAL_STATUS = { pending: "pending", accepted: "approved", declined: "rejected" };

function PeerCheck({ claim, onDone }) {
  const [comment, setComment] = useState(claim.peer?.comment || "");
  const { run, busy } = useAction(onDone);
  const send = (verdict) => run(() => api.post(app(`claims/${claim.id}/peer/`), { verdict, comment }));
  return (
    <div className="review-actions">
      <input value={comment} onChange={(e) => setComment(e.target.value)} maxLength={300}
        placeholder="Бележка към учителя (нужна при „Липсва нещо“)" aria-label="Бележка към учителя" />
      <button type="button" className="btn btn-ok" disabled={busy} onClick={() => send("good")}>Изглежда добре</button>
      <button type="button" className="btn btn-outline" disabled={busy} onClick={() => send("missing")}>Липсва нещо</button>
    </div>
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
              ? ` и учител ${data.teachers.join(", ")}` : ""}. Предлагаш мисии и правиш първа проверка на заявките. Точките дава учителят.`} />

          <section className="section">
            <h2>Заявки за първа проверка</h2>
            {data.claims.length ? (
              <div className="claim-list">
                {data.claims.map((claim) => (
                  <article key={claim.id} className="panel claim">
                    <header className="claim-head">
                      <div>
                        <h3>{claim.mission.title}</h3>
                        <p className="muted small">{claim.student}{claim.team.length > 0 && ` с ${claim.team.join(", ")}`},
                          подадена на {dayTime(claim.submitted_at)}</p>
                      </div>
                      <span className="xp-pill">+{claim.mission.xp} XP</span>
                    </header>
                    {claim.evidence && <p className="evidence"><Linkify text={claim.evidence} /></p>}
                    <Files files={claim.files} />
                    <p className="criteria-line"><strong>Критерий:</strong> {claim.mission.criteria}</p>
                    {claim.peer && <p className="small">Вече отбелязано: <strong>{claim.peer.label}</strong>{claim.peer.by && ` (${claim.peer.by})`}.
                      Можеш да го промениш.</p>}
                    <PeerCheck claim={claim} onDone={state.reload} />
                  </article>
                ))}
              </div>
            ) : (
              <Empty title="Няма заявки за проверка">
                <p>Когато някой заяви мисия на гилдията, ще я видиш тук. Своите заявки не проверяваш.</p>
              </Empty>
            )}
          </section>

          <section className="section lead-cols">
            <div className="panel">
              <h2>Предложи мисия</h2>
              <p className="muted small">Учителят решава дали да я пусне, за колко XP и до кога.</p>
              <SchemaForm schema={data.form} action={app(`guilds/${id}/propose/`)} submit="Изпрати на учителя"
                onDone={state.reload} />
            </div>
            <div>
              <h2>Предложенията на гилдията</h2>
              {data.proposals.length ? (
                <ul className="proposal-list">
                  {data.proposals.map((item) => (
                    <li key={item.id} className="tile">
                      <strong>{item.title}</strong> <Status status={PROPOSAL_STATUS[item.status]}>{item.status_label}</Status>
                      <p className="muted small">от {item.by}{item.answer && `. Учителят: „${item.answer}“`}</p>
                    </li>
                  ))}
                </ul>
              ) : <p className="muted">Още няма предложения.</p>}
            </div>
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
              <h2>Последни тестове</h2>
              <Table>
                <thead><tr><th>Ученик</th><th>Тест</th><th className="num">Резултат</th><th>Кога</th></tr></thead>
                <tbody>
                  {data.attempts.map((attempt) => (
                    <tr key={attempt.id}>
                      <td>{attempt.student}</td>
                      <td>{attempt.test}<br /><span className="muted small">{attempt.status_label}</span></td>
                      <td className="num">{attempt.percent}%</td>
                      <td>{dayTime(attempt.started_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            </section>
          )}
          <p className="muted small"><GuildChip guild={data.guild} /> Виждаш съучениците само с псевдонимите им.</p>
        </div>
      )}
    </Page>
  );
}
