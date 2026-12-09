/* Ново предизвикателство между гилдиите (учител – за всички или една, ръководител – за своята). */
import { Link, useNavigate } from "react-router-dom";
import { app } from "../api";
import { useData, useTitle } from "../hooks";
import SchemaForm from "../components/Form";
import { Page, PageHead } from "../components/ui";

export default function ChallengeForm() {
  useTitle("Ново предизвикателство");
  const navigate = useNavigate();
  const url = app("challenges/new/");
  const state = useData(url);
  return (
    <Page state={state}>
      {(data) => (
        <>
          <PageHead title="Ново предизвикателство" back={{ to: "/guilds/", label: "Гилдии" }}
            text="Обща цел за периода, напр. 20 потвърдени мисии. Всяка гилдия вижда лентата си, а след края членовете на успелите получават наградата." />
          <section className="panel narrow">
            <SchemaForm schema={data.form} action={url} submit="Започни" onDone={() => navigate(-1)}>
              <Link className="btn btn-outline" to="/guilds/">Отказ</Link>
            </SchemaForm>
          </section>
        </>
      )}
    </Page>
  );
}
