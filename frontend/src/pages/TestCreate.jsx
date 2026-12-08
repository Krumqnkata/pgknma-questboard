/* Нов тест на гилдия. След това учителят добавя въпросите. */
import { Link, useNavigate } from "react-router-dom";
import { app } from "../api";
import { useData, useTitle } from "../hooks";
import SchemaForm from "../components/Form";
import { Page, PageHead } from "../components/ui";

export default function TestCreate() {
  useTitle("Нов тест");
  const state = useData(app("tests/new/"));
  const navigate = useNavigate();
  return (
    <Page state={state}>
      {(data) => (
        <div className="narrow">
          <PageHead title="Нов тест" text="След това добавяте въпросите." back={{ to: "/tests/", label: "Всички тестове" }} />
          <section className="panel">
            <SchemaForm schema={data.form} action={app("tests/new/")} submit="Създай"
              onDone={(result) => navigate(`/tests/${result.id}/`)}>
              <Link className="btn btn-outline" to="/tests/">Отказ</Link>
            </SchemaForm>
          </section>
        </div>
      )}
    </Page>
  );
}
