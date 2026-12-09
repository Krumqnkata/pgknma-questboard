/*
 * Въпросите на теста. Редактира само авторът.
 * Асистентът може да предложи въпроси: те са чернови, докато учителят не ги одобри.
 */
import { useParams } from "react-router-dom";
import { api, app } from "../api";
import { useAction, useData, useTitle } from "../hooks";
import SchemaForm from "../components/Form";
import { Page, PageHead, Status } from "../components/ui";

export default function TestEdit() {
  const { id } = useParams();
  const state = useData(app(`tests/${id}/`));
  const { run, busy } = useAction(state.reload);
  useTitle(state.data?.test.title);
  const act = (question, action) => run(() => api.post(app(`tests/${id}/questions/${question.id}/`), { action }));

  return (
    <Page state={state}>
      {(data) => (
        <>
          <PageHead title={data.test.title} text={`${data.test.kind_label} тест на ${data.test.guild.name}.`}
            back={{ to: "/tests/", label: "Всички тестове" }} />
          <div className="mission-layout">
            <div>
              <section className="panel">
                <h2>Въпроси ({data.questions.length})</h2>
                {data.questions.length ? data.questions.map((question) => (
                  <div key={question.id} className={`question${question.is_approved ? "" : " is-draft"}`}>
                    <p><strong>{question.text}</strong> <span className="muted small">{question.kind_label}, {question.seconds} s</span>
                      {!question.is_approved && <> <Status status="pending">чернова</Status></>}</p>
                    <p className="pre small answers">{question.answers}</p>
                    <div className="form-actions">
                      {!question.is_approved && (
                        <button type="button" className="btn btn-small" disabled={busy} onClick={() => act(question, "approve")}>Одобри</button>
                      )}
                      <button type="button" className="btn btn-danger btn-small" disabled={busy} onClick={() => act(question, "delete")}>Изтрий</button>
                    </div>
                  </div>
                )) : <p className="muted">Още няма въпроси. Трябват поне {data.min_questions} одобрени, за да се пусне тестът.</p>}
              </section>
              <section className="panel">
                <h2>Нов въпрос</h2>
                <SchemaForm schema={data.question_form} action={app(`tests/${id}/questions/`)} submit="Добави" onDone={state.reload} />
              </section>
            </div>
            <aside className="side">
              <section className="panel panel-tip">
                <h3>Въпроси от асистента</h3>
                <p className="muted small">Предложените въпроси са чернови. Проверете отговорите и одобрете само верните.</p>
                <SchemaForm schema={data.draft_form} action={app(`tests/${id}/questions/draft/`)} submit="Предложи"
                  submitClass="btn btn-outline btn-block" onDone={state.reload} />
              </section>
              <section className="panel">
                <h3>Настройки</h3>
                <SchemaForm schema={data.settings_form} action={app(`tests/${id}/settings/`)} submit="Запази"
                  submitClass="btn btn-outline" onDone={state.reload} />
              </section>
            </aside>
          </div>
        </>
      )}
    </Page>
  );
}
