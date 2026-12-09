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
  const { assistant_enabled: assistantOn } = useSession();
  const [preset, setPreset] = useState(null);
  // ?proposal=<номер>: мисия от предложение на ученик ръководител (формата идва попълнена)
  const [params] = useSearchParams();
  const proposal = !edit && !homework ? params.get("proposal") : null;
  const query = homework ? "?kind=homework" : proposal ? `?proposal=${encodeURIComponent(proposal)}` : "";
  const url = edit ? app(`missions/${id}/edit/`) : app(`missions/new/${query}`);
  const state = useData(url);
  const title = edit ? "Редакция" : homework ? "Нова домашна" : "Нова мисия";
  useTitle(title);

  return (
    <Page state={state}>
      {(data) => (
        <>
          <PageHead title={title} text={edit ? data.title : data.proposal
            ? `По предложение на ${data.proposal.by} за гилдия ${data.proposal.guild.name}. Изберете XP и срок.`
            : "Учениците ще я видят веднага след публикуване."}
            back={edit ? { to: `/missions/${id}/`, label: "Към мисията" } : { to: "/missions/", label: "Моите мисии" }} />
          <div className="mission-layout">
            <section className="panel">
              <SchemaForm schema={data.form} action={url} preset={preset} submit={edit ? "Запази промените" : "Публикувай"}
                onDone={(result) => navigate(`/missions/${result.id}/`)}>
                <Link className="btn btn-outline" to={edit ? `/missions/${id}/` : "/missions/"}>Отказ</Link>
              </SchemaForm>
            </section>
            {!edit && !homework && assistantOn && <aside className="side"><Draft onDraft={setPreset} /></aside>}
          </div>
        </>
      )}
    </Page>
  );
}
