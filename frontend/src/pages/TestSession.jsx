/*
 * Пуснат тест: кодът за учениците и резултатите им на живо.
 * Страницата се обновява сама на 10 секунди, но не и докато учителят пише причина за анулиране.
 */
import { useEffect, useRef } from "react";
import { useParams } from "react-router-dom";
import { api, app } from "../api";
import { time } from "../format";
import { useAction, useData, useTitle } from "../hooks";
import { ReasonForm } from "../components/parts";
import { Page, PageHead, Status, Table } from "../components/ui";

export default function TestSession() {
  const { id } = useParams();
  const state = useData(app(`tests/sessions/${id}/`));
  const { run, busy } = useAction(state.reload);
  const box = useRef(null);
  const { reload } = state;
  const open = state.data?.session.is_open;
  useTitle(state.data ? `Код ${state.data.session.code}` : "Тест");

  useEffect(() => {
    if (!open) return undefined;
    const timer = setInterval(() => {
      if (!box.current?.querySelector(".reason-form")) reload();
    }, 10000);
    return () => clearInterval(timer);
  }, [open, reload]);

  const action = (body) => run(() => api.post(app(`tests/sessions/${id}/action/`), body));

  return (
    <Page state={state}>
      {(data) => (
        <div ref={box}>
          <PageHead title={data.session.test} text={data.session.guild} back={{ to: "/tests/", label: "Всички тестове" }} />
          <section className="panel session-panel">
            {data.session.is_open ? (
              <>
                <p>Код за учениците</p>
                <p className="session-code">{data.session.code}</p>
                <p className="muted">Може да се започне до {time(data.session.expires_at)}. Страницата се обновява сама.</p>
                <button type="button" className="btn btn-outline btn-small" disabled={busy} onClick={() => action({ action: "close" })}>
                  Спри теста</button>
              </>
            ) : <p className="session-code is-closed">приключил</p>}
          </section>

          <section className="section">
            <h2>Ученици ({data.attempts.length})</h2>
            {data.attempts.length ? (
              <Table>
                <thead><tr><th>Ученик</th><th>Клас</th><th className="num">Въпрос</th><th className="num">Верни</th>
                  <th className="num">Излизал</th><th>Състояние</th></tr></thead>
                <tbody>
                  {data.attempts.map((attempt) => (
                    <tr key={attempt.id}>
                      <td>{attempt.student.name}<br /><span className="muted small">{attempt.student.nickname}</span></td>
                      <td>{attempt.student.school_class}</td>
                      <td className="num">{attempt.position} от {attempt.total}</td>
                      <td className="num">{attempt.correct}{attempt.finished && ` (${attempt.percent}%)`}</td>
                      <td className="num">{attempt.left_page ? <strong className="minus">{attempt.left_page}</strong> : 0}</td>
                      <td><Status status={attempt.status}>{attempt.status_label}</Status>
                        {attempt.status !== "void" ? (
                          <ReasonForm label="Анулирай" onSubmit={(why) => action({ action: "void", attempt: attempt.id, why })} />
                        ) : <><br /><span className="muted small">{attempt.void_reason}</span></>}</td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            ) : <p className="muted">Още никой не е започнал.</p>}
          </section>
        </div>
      )}
    </Page>
  );
}
