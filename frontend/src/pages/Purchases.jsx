/* „За предаване“: какво са взели учениците от магазина и учителят трябва да предаде или отбележи. */
import { api, app } from "../api";
import { dayTime } from "../format";
import { useAction, useData, useTitle } from "../hooks";
import { Page, PageHead, Table } from "../components/ui";
import { RewardTabs } from "./Rewards";

export default function Purchases() {
  useTitle("За предаване");
  const state = useData(app("purchases/"));
  const { run, busy } = useAction(state.reload);

  return (
    <Page state={state}>
      {(data) => (
        <>
          <RewardTabs />
          <PageHead title="За предаване"
            text="Каквото учениците са взели от магазина. Отбележете го, когато го предадете или използват при вас." />
          {data.purchases.length ? (
            <Table>
              <thead><tr><th>Ученик</th><th>Какво</th><th>Купена</th><th /></tr></thead>
              <tbody>
                {data.purchases.map((purchase) => (
                  <tr key={purchase.id}>
                    <td>{purchase.student.name}<br /><span className="muted small">{purchase.student.nickname}, {purchase.student.school_class}</span></td>
                    <td><strong>{purchase.name}</strong>{purchase.sponsor && <><br /><span className="muted small">от {purchase.sponsor}</span></>}</td>
                    <td className="date">{dayTime(purchase.purchased_at)}</td>
                    <td className="num">
                      <button type="button" className="btn btn-outline btn-small" disabled={busy}
                        onClick={() => run(() => api.post(app(`purchases/${purchase.id}/use/`)))}>
                        {purchase.is_sponsor ? "Отбележи като предадена" : "Отбележи като използвана"}</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          ) : (
            <section className="panel empty-panel">
              <h2>Нищо не чака</h2>
              <p className="muted">„Подсказка“ и „Удължен срок“ не са тук, защото ученикът ги използва сам от страницата на мисията.</p>
            </section>
          )}
        </>
      )}
    </Page>
  );
}
