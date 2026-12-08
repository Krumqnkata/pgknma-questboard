/* Смяна на паролата. Задължителна след първия вход с временна парола. */
import { Navigate, useNavigate } from "react-router-dom";
import { app } from "../api";
import SchemaForm from "../components/Form";
import { Page } from "../components/ui";
import { useData, useTitle } from "../hooks";
import { useSession } from "../session";

export default function Password() {
  useTitle("Смяна на паролата");
  const { user, setSession } = useSession();
  const navigate = useNavigate();
  const state = useData(app("password/"));
  if (!user) return <Navigate to="/login/" replace />;

  return (
    <section className="auth">
      <div className="auth-copy">
        <h1 className="hero-title">Нова парола</h1>
        <p className="hero-text">{user.must_change_password
          ? "Влязохте с временна парола. Изберете своя парола, преди да продължите."
          : "Въведете сегашната парола и новата два пъти."}</p>
      </div>
      <div className="panel auth-form">
        <Page state={state}>
          {(data) => (
            <SchemaForm schema={data.form} action={app("password/")} submit="Смени паролата" submitClass="btn btn-block"
              onDone={(result) => { setSession(result); navigate("/"); }} />
          )}
        </Page>
      </div>
    </section>
  );
}
