/*
 * Нова мисия, нова домашна или редакция. Полетата идват от Django формата (web/forms.py).
 * При новата мисия асистентът може да попълни формата от идея в едно-две изречения.
 * Нищо не се публикува без учителя.
 */
import { useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { api, app } from "../api";
import { useData, useTitle } from "../hooks";
import { useSession } from "../session";
import { useToast } from "../toast";
import SchemaForm from "../components/Form";
import { Page, PageHead } from "../components/ui";

function Draft({ onDraft }) {
  const [idea, setIdea] = useState("");
  const [busy, setBusy] = useState(false);
  const toast = useToast();

  async function send(event) {
    event.preventDefault();
    setBusy(true);
    try {
      const draft = await api.post("/api/assistant/mission-draft/", { idea });
      // Числата и изборите във формата са текст: „120“, „5“, а празен избор е „“.
      onDraft(Object.fromEntries(Object.entries(draft).map(([key, value]) => [key, typeof value === "boolean"
        ? value : value === null ? "" : String(value)])));
      toast.success("Черновата е готова. Прегледайте и редактирайте, преди да публикувате.");
    } catch (error) {
      toast.error(error.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel panel-tip">
      <h3>Чернова с асистента</h3>
      <p className="muted small">Опишете идеята с едно-две изречения. Асистентът попълва формата, а вие я преглеждате.
        Нищо не се публикува без вас.</p>
      <form onSubmit={send} className="form">
        <label htmlFor="idea" className="sr-only">Идея за мисия</label>
        <textarea id="idea" rows="4" maxLength={1000} value={idea} onChange={(e) => setIdea(e.target.value)}
          placeholder="Напр. учениците да помогнат при подготовката на коледния базар" />
        <button type="submit" className="btn btn-outline btn-block" disabled={busy || idea.trim().length < 5}>
          {busy ? "Асистентът пише..." : "Направи чернова"}</button>
      </form>
    </section>
  );
}

export default function MissionForm({ homework = false, edit = false }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const { assistant_enabled: assistantOn, user } = useSession();
  const [preset, setPreset] = useState(null);
  // Ученик ръководител пуска мисии за гилдията си и се връща в „Ръководство“.
  const leader = user.role === "student";
  const hub = leader ? `/guilds/${user.leads[0]}/lead/` : "/missions/";
  // ?copy=<номер>: формата идва попълнена като тази мисия (без срока)
  const [params] = useSearchParams();
  const copy = edit ? null : params.get("copy");
  const quest = edit ? null : params.get("quest"); // ?quest=<номер>: новата мисия е следващата стъпка
  const query = new URLSearchParams({
    ...(homework && { kind: "homework" }), ...(copy && { copy }), ...(quest && { quest }),
  }).toString();
  const url = edit ? app(`missions/${id}/edit/`) : app(`missions/new/${query ? `?${query}` : ""}`);
  const state = useData(url);
  const title = edit ? "Редакция" : `${homework ? "Нова домашна" : "Нова мисия"}${copy ? " (копие)" : ""}`;
  useTitle(title);

  return (
    <Page state={state}>
      {(data) => (
        <>
          <PageHead title={title} text={edit ? data.title : "Учениците ще я видят веднага след публикуване."}
            back={edit ? { to: `/missions/${id}/`, label: "Към мисията" }
              : { to: hub, label: leader ? "Ръководство" : "Моите мисии" }} />
          <div className="mission-layout">
            <section className="panel">
              <SchemaForm schema={data.form} action={url} preset={preset} submit={edit ? "Запази промените" : "Публикувай"}
                onDone={(result) => navigate(quest ? `/quests/${quest}/`
                  : leader ? `/guilds/${result.guild}/lead/` : `/missions/${result.id}/`)}>
                <Link className="btn btn-outline" to={edit ? `/missions/${id}/` : hub}>Отказ</Link>
              </SchemaForm>
            </section>
            {!edit && !homework && !leader && assistantOn && <aside className="side"><Draft onDraft={setPreset} /></aside>}
          </div>
        </>
      )}
    </Page>
  );
}
