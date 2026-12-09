/*
 * „Бонус и значка“: учителят дава бонус XP или значка за нещо, което не е мисия.
 * Може да отмени награда до няколко дни, с причина, която ученикът вижда.
 */
import { NavLink } from "react-router-dom";
import { api, app } from "../api";
import { dayTime } from "../format";
import { useAction, useData, useTitle } from "../hooks";
import SchemaForm from "../components/Form";
import { ReasonForm } from "../components/parts";
import { Page, PageHead, Status, Table } from "../components/ui";

/** Двете страници под „Награди“ в менюто. */
export function RewardTabs() {
  return (
    <nav className="tabs" aria-label="Награди">
      <NavLink to="/purchases/">За предаване</NavLink>
      <NavLink to="/rewards/">Бонус и значка</NavLink>
    </nav>
  );
}

export default function Rewards() {
  useTitle("Бонус и значка");
  const state = useData(app("rewards/"));
  const { run } = useAction(state.reload);
  const undo = (item, why) => run(() => api.post(app("rewards/undo/"), { kind: item.kind, id: item.id, why }));

  return (
    <Page state={state}>
      {(data) => (
        <>
          <RewardTabs />
          <PageHead title="Бонус и значка" text="Бонус XP или значка за нещо, което не е мисия. Ученикът получава известие." />
          <div className="columns">
            <section className="panel" aria-labelledby="bonus-title">
              <h2 id="bonus-title">Бонус XP</h2>
              {data.bonus_form ? (
                <>
                  <p className="muted small">Тази седмица можете да дадете още <strong>{data.bonus_left} XP</strong> (лимит {data.bonus_weekly_xp}).
                    Монетите от бонуса спазват седмичния лимит на ученика.</p>
                  <SchemaForm schema={data.bonus_form} action={app("rewards/bonus/")} submit="Дай бонус"
                    disabled={!data.bonus_left} onDone={state.reload} />
                </>
              ) : <p className="muted">Бонус XP е изключен от администратора.</p>}
            </section>
            <section className="panel" aria-labelledby="badge-title">
              <h2 id="badge-title">Значка</h2>
              {data.badge_form
                ? <SchemaForm schema={data.badge_form} action={app("rewards/badge/")} submit="Дай значка" onDone={state.reload} />
                : <p className="muted">Няма значки за даване. Администраторът ги добавя с правило „Дава се от учител“.</p>}
            </section>
          </div>

          <section className="section">
            <div className="section-head">
              <h2>Последно дадени от вас</h2>
              <span className="muted small">Можете да отмените награда до {data.undo_days} дни. Ученикът вижда причината.</span>
            </div>
            <Table>
              <thead><tr><th>Ученик</th><th>Награда</th><th>Кога</th></tr></thead>
              <tbody>
                {data.recent.map((item) => (
                  <tr key={`${item.kind}${item.id}`}>
                    <td>{item.student.name} <span className="muted small">({item.student.nickname})</span></td>
                    <td><span className={item.undone ? "struck" : "plus"}>{item.text}</span>{item.note && `, ${item.note}`}
                      {item.undone && <> <Status status="rejected">отменен</Status></>}</td>
                    <td className="date">{dayTime(item.at)}{item.can_undo && <ReasonForm onSubmit={(why) => undo(item, why)} />}</td>
                  </tr>
                ))}
                {!data.recent.length && <tr><td colSpan="3" className="muted">Още не сте давали награди.</td></tr>}
              </tbody>
            </Table>
          </section>
        </>
      )}
    </Page>
  );
}
