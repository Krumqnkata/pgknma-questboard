/*
 * „Днес“: началната страница на учителя. Следващата стъпка и заявките,
 * които чакат решение. Няколко заявки могат да се потвърдят наведнъж.
 */
import { useState } from "react";
import { Link } from "react-router-dom";
import { api, app } from "../api";
import { dayTime } from "../format";
import { useAction, useData, useTitle } from "../hooks";
import { Files, Linkify, NextStep } from "../components/parts";
import ReviewBox from "../components/ReviewBox";
import SchoolBoard from "../components/SchoolBoard";
import { Empty, Page, PageHead } from "../components/ui";

export default function Review() {
  useTitle("Днес");
  const state = useData(app("review/"));
  const [picked, setPicked] = useState([]);
  const { run, busy } = useAction(state.reload);

  async function approvePicked() {
    await run(() => api.post(app("review/bulk/"), { claims: picked }));
    setPicked([]);
  }
  const toggle = (id) => setPicked((old) => (old.includes(id) ? old.filter((item) => item !== id) : [...old, id]));

  return (
    <Page state={state}>
      {(data) => (
        <>
          <PageHead title="Днес"><Link className="btn" to="/missions/new/">Нова мисия</Link></PageHead>
          <NextStep cycle={data.cycle} className="tile" />
          {data.claims.length > 0 ? (
            <>
              <div className="bulk-bar">
                <h2>Заявки за проверка <span className="muted">{data.claims.length}</span></h2>
                {data.claims.length > 1 && (
                  <>
                    <label className="check-inline">
                      <input type="checkbox" checked={picked.length === data.claims.length}
                        onChange={(e) => setPicked(e.target.checked ? data.claims.map((c) => c.id) : [])} />
                      Избери всички
                    </label>
                    <button type="button" className="btn btn-outline btn-small" disabled={!picked.length || busy}
                      onClick={approvePicked}>Потвърди избраните{picked.length ? ` (${picked.length})` : ""}</button>
                  </>
                )}
              </div>
              <div className="claim-list">
                {data.claims.map((claim) => (
                  <article key={claim.id} className={`panel claim${picked.includes(claim.id) ? " is-picked" : ""}`}>
                    <header className="claim-head">
                      {data.claims.length > 1 && (
                        <label className="pick">
                          <input type="checkbox" checked={picked.includes(claim.id)} onChange={() => toggle(claim.id)} />
                          <span className="sr-only">Избери заявката на {claim.student.nickname}</span>
                        </label>
                      )}
                      <div>
                        <Link to={`/missions/${claim.mission.id}/`}><h3>{claim.mission.title}</h3></Link>
                        <p className="muted small">{claim.student.name} ({claim.student.nickname}), {claim.student.school_class},
                          подадена на {dayTime(claim.submitted_at)}
                          {claim.is_extended && <span className="tag">удължен срок</span>}</p>
                      </div>
                      <span className="xp-pill">+{claim.mission.xp} XP</span>
                    </header>
                    {claim.team.length > 0 ? (
                      <p className="tags"><span className="muted small">Отбор, решението важи за всички:</span>
                        {claim.team.map((member) => <span key={member.id} className="tag">{member.name} ({member.nickname}), {member.school_class}</span>)}</p>
                    ) : claim.mission.is_group && <p className="muted small">Отборна мисия, но в отбора е останал само капитанът.</p>}
                    {claim.evidence && <p className="evidence"><Linkify text={claim.evidence} /></p>}
                    <Files files={claim.files} />
                    <p className="criteria-line"><strong>Критерий:</strong> {claim.mission.criteria}</p>
                    {claim.peer && (
                      <p className={`peer-note small peer-${claim.peer.verdict}`}>
                        <strong>Първа проверка от {claim.peer.by || "ученик ръководител"}:</strong> {claim.peer.label}
                        {claim.peer.comment && <>. „{claim.peer.comment}“</>}
                      </p>
                    )}
                    <ReviewBox claim={claim} onDone={state.reload} />
                  </article>
                ))}
              </div>
            </>
          ) : (
            <Empty title="Няма заявки за проверка">
              <p>Когато ученик заяви изпълнение на ваша мисия или на мисия, на която сте заместник, ще я видите тук.</p>
              <Link className="btn btn-outline" to="/missions/">Към моите мисии</Link>
            </Empty>
          )}
          <SchoolBoard parts={["events"]} />
        </>
      )}
    </Page>
  );
}
