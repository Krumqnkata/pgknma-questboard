/*
 * Голямата карта „Браво!“ при ново ниво, значка, бонус или награда.
 * Показва се веднъж на началната страница; сървърът я отбелязва като видяна.
 * <dialog> с showModal() пази фокуса вътре и се затваря с Esc.
 */
import { useEffect, useRef } from "react";
import Icon from "./Icon";

export default function Celebrate({ items, nickname }) {
  const dialog = useRef(null);
  useEffect(() => {
    if (items.length && dialog.current?.showModal && !dialog.current.open) dialog.current.showModal();
  }, [items]);
  if (!items.length) return null;

  return (
    <dialog ref={dialog} className="celebrate" aria-labelledby="celebrate-title"
      onClick={(event) => event.target === dialog.current && dialog.current.close()}>
      <div className="confetti" aria-hidden="true">{Array.from({ length: 18 }, (_, i) => <i key={i} />)}</div>
      <p className="celebrate-hello">Браво, {nickname}!</p>
      <h2 id="celebrate-title">{items.length === 1 ? items[0].label : "Имаш нови постижения"}</h2>
      <ul>
        {items.map((item, index) => (
          <li key={index}>
            <span className="badge-icon"><Icon name={item.kind === "level_up" ? "bolt" : "star"} size={22} /></span>
            <span>{item.text}</span>
          </li>
        ))}
      </ul>
      <form method="dialog"><button type="submit" className="btn btn-block" autoFocus>Продължи</button></form>
    </dialog>
  );
}
