/*
 * Решаване на тест: въпросите идват един по един с таймер, без връщане назад.
 * Времето тук е само за показване: решава го сървърът (backend/quizzes/services.py).
 * Ако ученикът отвори друг прозорец, учителят вижда колко пъти. Не се наказва автоматично.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, app, request } from "../api";
import { useTitle } from "../hooks";
import { useToast } from "../toast";
import { LoadError, Loading } from "../components/ui";

function Timer({ question, onEnd }) {
  const [left, setLeft] = useState(question.seconds_left);
  useEffect(() => {
    const end = performance.now() + question.seconds_left * 1000;
    let done = false;
    const timer = setInterval(() => {
      const now = Math.max(0, (end - performance.now()) / 1000);
      setLeft(now);
      if (now <= 0 && !done) { done = true; clearInterval(timer); onEnd(); }
    }, 100);
    return () => clearInterval(timer);
  }, [question, onEnd]);
  return (
    <>
      <span className={`test-time${left <= 3 ? " is-last" : ""}`} aria-hidden="true">{Math.ceil(left)} s</span>
      <div className="test-bar" aria-hidden="true"><span style={{ width: `${Math.min(100, (left * 100) / question.limit)}%` }} /></div>
    </>
  );
}

function Result({ result }) {
  const passed = result.status === "passed";
  return (
    <section className={`panel test-result${passed ? " is-passed" : ""}`}>
      <p className="muted">{result.test}</p>
      <h1>{passed ? "Минат!" : result.status === "void" ? "Опитът е анулиран" : "Този път не"}</h1>
      <p className="test-score">{result.percent}%</p>
      <p>{result.correct} верни от {result.total}. Минава се с {result.pass_percent}%.</p>
      {passed && (result.is_entry ? <p>Вече си в гилдия <strong>{result.guild}</strong>.</p>
        : result.xp > 0 && <p><strong>+{result.xp} XP</strong></p>)}
      {result.status === "void" && <p>{result.void_reason}</p>}
      {result.status === "failed" && <p className="muted">{result.is_entry
        ? `Нов опит можеш да направиш след ${result.retry_days} дни.` : "Опитай пак следващия месец."}</p>}
      <Link className="btn" to="/guilds/">Към гилдиите</Link>
    </section>
  );
}

export default function TestAttempt() {
  const { id } = useParams();
  const toast = useToast();
  const [state, setState] = useState(null);
  const [error, setError] = useState(null);
  const [answer, setAnswer] = useState("");
  const [order, setOrder] = useState([]);
  const sending = useRef(false);
  const url = app(`tests/attempt/${id}/`);
  useTitle(state?.question ? `Въпрос ${state.question.number}` : "Тест");

  const show = useCallback((data) => {
    setState(data);
    setAnswer("");
    setOrder([]);
    sending.current = false;
  }, []);

  useEffect(() => {
    api.get(url).then(show).catch(setError);
  }, [url, show]);

  const send = useCallback(async (value) => {
    if (sending.current || !state?.question) return;
    sending.current = true;
    try {
      show(await api.post(url, { question: state.question.id, answer: value }));
    } catch (problem) {
      sending.current = false;
      toast.error(problem.message);
    }
  }, [state, url, show, toast]);

  // Изтекло време: изпраща каквото е написано (или празен отговор).
  const latest = useRef({ answer, order });
  latest.current = { answer, order };
  const timeUp = useCallback(() => {
    const { answer: typed, order: picked } = latest.current;
    send(state?.question?.kind === "order" ? picked.join(",") : typed);
  }, [send, state]);

  // Друг прозорец или раздел: само се отбелязва.
  useEffect(() => {
    const left = () => {
      if (document.visibilityState === "hidden" && !sending.current) {
        request("POST", app(`tests/attempt/${id}/left/`), {}, { keepalive: true }).catch(() => {});
      }
    };
    document.addEventListener("visibilitychange", left);
    return () => document.removeEventListener("visibilitychange", left);
  }, [id]);

  if (error) return <LoadError error={error} />;
  if (!state) return <Loading />;
  if (state.result) return <Result result={state.result} />;

  const question = state.question;
  const togglePick = (value) => setOrder((old) => (old.includes(value) ? old.filter((v) => v !== value) : [...old, value]));

  return (
    <section className="panel test-panel" key={question.id}>
      <div className="test-top">
        <span>{question.test}</span>
        <span>Въпрос {question.number} от {question.total}</span>
        <Timer question={question} onEnd={timeUp} />
      </div>
      <h1 className="test-text">{question.text}</h1>

      {question.kind === "choice" && (
        <div className="test-options">
          {question.options.map((option) => (
            <button key={option.value} type="button" className="test-option" onClick={() => send(option.value)}>{option.text}</button>
          ))}
        </div>
      )}

      {question.kind === "order" && (
        <>
          <p className="muted">Натискай стъпките в правилния ред.</p>
          <div className="test-options">
            {question.options.map((option) => {
              const place = order.indexOf(option.value);
              return (
                <button key={option.value} type="button" className={`test-option${place >= 0 ? " is-picked" : ""}`}
                  onClick={() => togglePick(option.value)}>
                  <span className="order-no" aria-hidden="true">{place >= 0 ? place + 1 : ""}</span>{option.text}
                </button>
              );
            })}
          </div>
          <div className="form-actions">
            <button type="button" className="btn" disabled={order.length !== question.options.length}
              onClick={() => send(order.join(","))}>Готово</button>
            <button type="button" className="btn btn-outline" onClick={() => setOrder([])}>Отначало</button>
          </div>
        </>
      )}

      {question.kind === "text" && (
        <form onSubmit={(e) => { e.preventDefault(); send(answer); }}>
          <label htmlFor="answer" className="sr-only">Отговор</label>
          <input id="answer" className="test-input" autoComplete="off" autoCapitalize="off" spellCheck="false" maxLength={300}
            value={answer} onChange={(e) => setAnswer(e.target.value)} autoFocus />
          <div className="form-actions"><button type="submit" className="btn">Отговори</button></div>
        </form>
      )}
    </section>
  );
}
