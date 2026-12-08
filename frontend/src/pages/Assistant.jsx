/* Страницата „Асистент“: чатът на цял екран. */
import { Link } from "react-router-dom";
import { useTitle } from "../hooks";
import { useSession } from "../session";
import Chat from "../components/Chat";
import { PageHead } from "../components/ui";

export default function Assistant() {
  useTitle("Асистент");
  const { user, assistant_enabled: on } = useSession();
  const student = user.role === "student";
  return (
    <div className="narrow">
      <PageHead title="Асистент" text={student
        ? "Мисиите, магазинът, значките, правилата на играта и разписанието на твоя клас."
        : "Чакащите заявки и мисиите ви, и справки по разписанието: кой учител кога има час, кой може да замести, къде е даден клас и кои кабинети са свободни."}>
        {!student && <Link className="btn btn-outline" to="/reports/">Справки без асистента</Link>}
      </PageHead>
      {on ? (
        <section className="panel chat-page" aria-label="Разговор с асистента"><Chat /></section>
      ) : <p className="note">Асистентът е изключен от администратора. {!student && <Link to="/reports/">Справките</Link>} работят и без него.</p>}
      <p className="muted small section">Имената на учителите се заменят с кодове, преди въпросът да отиде към езиковия модел.
        Към модела не се изпращат данни за ученици.</p>
    </div>
  );
}
