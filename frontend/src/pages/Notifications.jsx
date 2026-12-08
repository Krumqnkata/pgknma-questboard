/* Известията на ученика. С отварянето на страницата стават прочетени. */
import { useEffect } from "react";
import { Link } from "react-router-dom";
import { app } from "../api";
import { dayTime } from "../format";
import { useData, useTitle } from "../hooks";
import { useSession } from "../session";
import { Empty, Page, PageHead } from "../components/ui";

export default function Notifications() {
  useTitle("Известия");
  const state = useData(app("notifications/"));
  const { refresh } = useSession();
  // Сървърът ги отбеляза като прочетени: броячът в менюто се нулира.
  useEffect(() => {
    if (state.data) refresh();
  }, [state.data, refresh]);

  return (
    <Page state={state}>
      {(data) => (
        <div className="narrow">
          <PageHead title="Известия" text="Потвърдени и отказани заявки, нови нива и значки." />
          {data.notifications.length ? (
            <ol className="feed">
              {data.notifications.map((item) => (
                <li key={item.id} className={`kind-${item.kind}${item.is_read ? "" : " unread"}`}>
                  <div className="feed-meta">
                    <span className="feed-kind">{item.label}</span>
                    {!item.is_read && <span className="new-label">ново</span>}
                    <time className="muted small" dateTime={item.created_at}>{dayTime(item.created_at)}</time>
                  </div>
                  <p>{item.link ? <Link to={item.link}>{item.text}</Link> : item.text}</p>
                </li>
              ))}
            </ol>
          ) : <Empty>Още нямаш известия. Тук ще разбереш, когато учителят провери заявката ти.</Empty>}
        </div>
      )}
    </Page>
  );
}
