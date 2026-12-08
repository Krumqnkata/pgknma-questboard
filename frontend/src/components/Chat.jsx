/*
 * Чат с асистента: в прозорчето на всяка страница и на страницата „Асистент“.
 *
 * Браузърът праща въпроса към Django (POST /api/assistant/ask/). Django проверява правата,
 * пита услугата на асистента и връща готов отговор. Браузърът никога не говори
 * директно с асистента или с езиковия модел.
 *
 * Разговорът се помни само в този раздел на браузъра (sessionStorage), записан с номера
 * на потребителя: друг човек на същия компютър започва наново.
 */
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { useSession } from "../session";

const KEY = "qb-chat";
const EXAMPLES = {
  student: ["Коя мисия е подходяща за мен?", "Как се печелят монети?", "Какъв час имаме сега?"],
  teacher: ["Кои кабинети са свободни 3 час в сряда?", "Колко заявки ме чакат?", "Къде е 11Б сега?"],
};

function load(userId) {
  try {
    const saved = JSON.parse(sessionStorage.getItem(KEY) || "null");
    if (saved && saved.user === userId) return saved.items;
  } catch { /* започваме наново */ }
  return [];
}

function save(userId, items) {
  try { sessionStorage.setItem(KEY, JSON.stringify({ user: userId, items: items.slice(-30) })); } catch { /* напр. частен режим */ }
}

// Само страници от нашия сайт: адресът започва с една наклонена черта.
const isOwnPage = (url) => /^\/(?![/\\])/.test(url || "");

export default function Chat({ onNavigate }) {
  const { user } = useSession();
  const [items, setItems] = useState(() => load(user.id));
  const [question, setQuestion] = useState("");
  const [waiting, setWaiting] = useState(false);
  const log = useRef(null);
  const input = useRef(null);

  useEffect(() => {
    save(user.id, items);
    if (log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [items, user.id]);

  async function ask(text) {
    // Последните три въпроса с отговорите им: за да разбере асистентът „а в четвъртък?“.
    const history = items.filter((item) => item.kind !== "error").slice(-6)
      .map((item) => ({ role: item.kind === "user" ? "user" : "assistant", text: item.text.slice(0, 400) }));
    setItems((old) => [...old, { kind: "user", text }]);
    setWaiting(true);
    try {
      const data = await api.post("/api/assistant/ask/", { question: text, history });
      setItems((old) => [...old, { kind: "bot", text: data.answer, links: (data.links || []).filter((l) => isOwnPage(l.url)) }]);
    } catch (error) {
      setItems((old) => [...old, { kind: "error", text: error.message }]);
    } finally {
      setWaiting(false);
      input.current?.focus();
    }
  }

  function send(event) {
    event.preventDefault();
    const text = question.trim();
    if (!text || waiting) return;
    setQuestion("");
    ask(text);
  }

  const examples = EXAMPLES[user.role] || EXAMPLES.teacher;
  return (
    <div className="chat">
      <div className="chat-log" ref={log} aria-live="polite">
        <div className="bubble bot">Здравей! Напиши въпрос или избери някой от примерите отдолу.</div>
        {items.map((item, index) => (
          <div key={index} className={`bubble ${item.kind}`}>
            {item.text}
            {item.links?.length > 0 && (
              <span className="bubble-links">
                {item.links.map((link) => <Link key={link.url} to={link.url} onClick={onNavigate}>{link.label}</Link>)}
              </span>
            )}
          </div>
        ))}
        {waiting && <div className="bubble bot waiting">Мисля...</div>}
      </div>
      {items.length === 0 && (
        <div className="chat-examples">
          {examples.map((text) => <button key={text} type="button" onClick={() => ask(text)} disabled={waiting}>{text}</button>)}
        </div>
      )}
      <form className="chat-form" onSubmit={send}>
        <input ref={input} value={question} onChange={(e) => setQuestion(e.target.value)} maxLength={500}
          autoComplete="off" placeholder="Напиши въпрос" aria-label="Въпрос към асистента" />
        <button type="submit" className="btn" disabled={waiting || !question.trim()}>Изпрати</button>
      </form>
    </div>
  );
}
