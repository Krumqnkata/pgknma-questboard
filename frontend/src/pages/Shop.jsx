/*
 * Магазинът: привилегии, награди от външни контрибутори и неща за профила (титли и рамки).
 * Бутонът „Купи“ казва и защо не може: ниво, бройки или монети.
 */
import { Link } from "react-router-dom";
import { api, app } from "../api";
import { day, dayTime } from "../format";
import { useAction, useData, useTitle } from "../hooks";
import Avatar from "../components/Avatar";
import Icon from "../components/Icon";
import { Empty, Page, PageHead, Status, Table } from "../components/ui";

function BuyButton({ item, stats, onBuy, busy }) {
  if (item.owned) return <Status status="approved">твоя</Status>;
  let reason = "";
  if (!item.unlocked) reason = `Отключва се на ниво ${item.min_level}`;
  else if (item.sold_out) reason = "Изчерпана";
  else if (stats.coins < item.price) reason = "Не стигат монетите";
  return (
    <button type="button" className="btn btn-small" disabled={!!reason || busy} onClick={() => onBuy(item)}>
      {reason || `Купи за ${item.price_text}`}
    </button>
  );
}

function Price({ item }) {
  return <span className="price"><Icon name="coin" size={16} />{item.price}</span>;
}

export default function Shop() {
  useTitle("Магазин");
  const state = useData(app("shop/"));
  const { run, busy } = useAction(state.reload);
  const buy = (item) => run(() => api.post(app(`shop/${item.id}/buy/`)));

  return (
    <Page state={state}>
      {(data) => {
        const { stats, me } = data;
        const button = (item) => <BuyButton item={item} stats={stats} onBuy={buy} busy={busy} />;
        return (
          <>
            <PageHead title="Магазин"
              text={`Монетите се печелят от опита: ${stats.coins_this_week} от ${stats.weekly_limit} тази седмица.`}>
              <div className="wallet" aria-label="Твоите монети"><Icon name="coin" size={22} /><b>{stats.coins}</b>
                <span>{stats.coins === 1 ? "монета" : "монети"}</span></div>
            </PageHead>

            <section>
              <h2 className="section-title">Привилегии</h2>
              {data.privileges.length ? (
                <div className="shop-grid">
                  {data.privileges.map((item) => (
                    <article key={item.id} className="shop-item">
                      <div className="shop-top"><h3>{item.name}</h3><Price item={item} /></div>
                      <p className="muted small">{item.description}</p>
                      <div className="shop-foot">{button(item)}</div>
                    </article>
                  ))}
                </div>
              ) : <Empty>В момента няма привилегии за продажба.</Empty>}
            </section>

            {data.sponsor_rewards.length > 0 && (
              <section className="section">
                <div className="section-head">
                  <h2>Награди от външни контрибутори</h2>
                  <span className="muted small">Билети, книги и курсове от хора и организации извън училище.</span>
                </div>
                <div className="shop-grid">
                  {data.sponsor_rewards.map((item) => (
                    <article key={item.id} className="shop-item ticket">
                      <div className="ticket-sponsor">
                        {item.sponsor.logo && <img src={item.sponsor.logo} alt="" width="32" height="32" />}
                        {item.sponsor.website
                          ? <a href={item.sponsor.website} target="_blank" rel="noopener noreferrer">{item.sponsor.name}</a>
                          : <span>{item.sponsor.name}</span>}
                      </div>
                      <div className="shop-top"><h3>{item.name}</h3><Price item={item} /></div>
                      <p className="muted small">{item.description}</p>
                      {item.handed_over_by && <p className="muted small">Предава: {item.handed_over_by}</p>}
                      {item.left !== null && <p className="ticket-left">{item.left ? `остават ${item.left} от ${item.stock}` : "изчерпана"}</p>}
                      <div className="shop-foot">{button(item)}</div>
                    </article>
                  ))}
                </div>
              </section>
            )}

            {data.cosmetics.length > 0 && (
              <section className="section">
                <div className="section-head">
                  <h2>За профила</h2>
                  <span className="muted small">Само за външен вид в класациите. Отключват се с нивото.
                    Слагаш ги от <Link to="/profile/">профила</Link>.</span>
                </div>
                <div className="shop-grid">
                  {data.cosmetics.map((item) => (
                    <article key={item.id} className={`shop-item cosmetic${item.unlocked ? "" : " is-locked"}`}>
                      <div className="shop-top"><h3>{item.name}</h3><Price item={item} /></div>
                      <div className="preview">
                        {item.kind === "frame" ? (
                          <span className="who"><Avatar avatar={me.avatar} size={48} frame={item.frame} /><strong>{me.nickname}</strong></span>
                        ) : (
                          <span className="who"><Avatar avatar={me.avatar} size={32} />
                            <span className="who-text"><strong>{me.nickname}</strong><span className="player-title">{item.name}</span></span></span>
                        )}
                      </div>
                      <div className="shop-foot">{button(item)}</div>
                    </article>
                  ))}
                </div>
              </section>
            )}

            <section className="section">
              <h2>Моите покупки</h2>
              {data.purchases.length ? (
                <Table>
                  <thead><tr><th>Какво</th><th>Цена</th><th>Купена</th><th>Състояние</th></tr></thead>
                  <tbody>
                    {data.purchases.map((purchase) => (
                      <tr key={purchase.id}>
                        <td>{purchase.name}</td>
                        <td>{purchase.price_text}</td>
                        <td className="date">{dayTime(purchase.purchased_at)}</td>
                        <td>{purchase.is_cosmetic ? <Status>за профила</Status>
                          : purchase.used_at ? <Status>{purchase.kind === "sponsor" ? "получена" : "използвана"} на {day(purchase.used_at)}</Status>
                            : <Status status="approved">{purchase.kind === "sponsor"
                              ? `чака те при ${purchase.handed_over_by || "учител"}` : "неизползвана"}</Status>}</td>
                      </tr>
                    ))}
                  </tbody>
                </Table>
              ) : (
                <p className="muted">Още нищо не си купил. „Удължен срок“ мести срока на мисия или домашна само за теб,
                  а „Подсказка“ е насока от асистента.</p>
              )}
            </section>
          </>
        );
      }}
    </Page>
  );
}

