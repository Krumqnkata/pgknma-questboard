/*
 * Решението на учителя по заявка: готов коментар или свой, „Потвърди“ или „Откажи“.
 * Ползва се в „Днес“ и на страницата на мисията.
 */
import { useState } from "react";
import { api, app } from "../api";
import { useAction } from "../hooks";
import { useSession } from "../session";

export default function ReviewBox({ claim, onDone }) {
  const quick = useSession().review_comments || []; // от „Настройки на играта“
  const [comment, setComment] = useState("");
  const { run, busy } = useAction(onDone);

  const decide = (decision) => run(() => api.post(app(`claims/${claim.id}/review/`), { decision, comment }));

  return (
    <div className="review-box">
      {quick.length > 0 && <div className="quick" role="group" aria-label="Готови коментари">
        {quick.map((text) => (
          <button key={text} type="button" aria-pressed={comment === text}
            onClick={() => setComment(comment === text ? "" : text)}>{text}</button>
        ))}
      </div>}
      <div className="review-actions">
        <input value={comment} onChange={(e) => setComment(e.target.value)} maxLength={500}
          placeholder="Коментар към ученика (по желание)" aria-label="Коментар към ученика" />
        <button type="button" className="btn btn-ok" disabled={busy} onClick={() => decide("approve")}>Потвърди</button>
        <button type="button" className="btn btn-danger" disabled={busy} onClick={() => decide("reject")}>Откажи</button>
      </div>
    </div>
  );
}
