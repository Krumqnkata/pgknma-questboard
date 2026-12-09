/* Нов куест или промяна. Стъпките се добавят после от страницата на куеста. */
import { Link, useNavigate, useParams } from "react-router-dom";
import { app } from "../api";
import { useData, useTitle } from "../hooks";
import SchemaForm from "../components/Form";
import { Page, PageHead } from "../components/ui";

export default function QuestForm({ edit = false }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const url = edit ? app(`quests/${id}/edit/`) : app("quests/new/");
  const state = useData(url);
  const title = edit ? "Редакция на куест" : "Нов куест";
  useTitle(title);
  const back = edit ? `/quests/${id}/` : "/quests/";
  return (
    <Page state={state}>
      {(data) => (
        <>
          <PageHead title={title} back={{ to: back, label: edit ? data.title : "Куестове" }}
            text="После добавете стъпките една по една. Всяка стъпка е мисия." />
          <section className="panel narrow">
            <SchemaForm schema={data.form} action={url} submit={edit ? "Запази" : "Създай куеста"}
              onDone={(result) => navigate(`/quests/${result.id}/`)}>
              <Link className="btn btn-outline" to={back}>Отказ</Link>
            </SchemaForm>
          </section>
        </>
      )}
    </Page>
  );
}
