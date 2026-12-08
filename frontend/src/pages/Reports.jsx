/*
 * Справки по разписанието, без асистента: къде трябва да е някой според разписанието.
 * Самата справка идва от общото API: GET /api/reports/<справка>/?teacher=...&day=...
 * Ученикът вижда само справките за своя клас.
 */
import { useState } from "react";
import { Link } from "react-router-dom";
import { api, app } from "../api";
import { useData, useTitle } from "../hooks";
import { Page, PageHead, Table } from "../components/ui";

function Result({ result }) {
  const subject = result.teacher || result.class || "Свободни кабинети";
  return (
    <section className="section report">
      <h2>{subject}, {result.day || "цялата седмица"}{result.period && `, ${result.period} час`}</h2>
      {result.message && <p>{result.message}</p>}
      {Array.isArray(result.lessons) && (result.lessons.length ? (
        <Table>
          <thead><tr><th>Ден</th><th className="num">Час</th><th>Време</th><th>Клас</th><th>Предмет</th><th>Учител</th><th>Кабинет</th></tr></thead>
          <tbody>
            {result.lessons.map((lesson, index) => (
              <tr key={index}><td>{lesson.day}</td><td className="num">{lesson.period}</td><td>{lesson.start}-{lesson.end}</td>
                <td>{lesson.class}</td><td>{lesson.subject}</td><td>{lesson.teacher}</td><td><strong>{lesson.room}</strong></td></tr>
            ))}
          </tbody>
        </Table>
      ) : <p className="muted">Няма часове.</p>)}
      {Array.isArray(result.free_periods) && (
        <div className="chip-row">
          {result.free_periods.length ? result.free_periods.map((slot) => (
            <span key={slot.period} className="chip">{slot.period} час, {slot.start}-{slot.end}</span>
          )) : <span className="muted">Няма свободни часове през този ден.</span>}
        </div>
      )}
      {Array.isArray(result.same_subject) && (
        <div className="panel">
          {result.lesson ? <p>Час: <strong>{result.lesson.subject}</strong>, {result.lesson.class}, кабинет {result.lesson.room}</p>
            : <p className="muted">Учителят няма час тогава.</p>}
          <dl className="facts">
            <dt>Свободни със същия предмет</dt><dd>{result.same_subject.join(", ") || "няма"}</dd>
            <dt>Други свободни учители</dt><dd>{(result.other_free || []).join(", ") || "няма"}</dd>
          </dl>
        </div>
      )}
      {Array.isArray(result.rooms) && (
        <div className="chip-row">
          {result.rooms.length ? result.rooms.map((room) => <span key={room} className="chip">{room}</span>)
            : <span className="muted">Няма свободни кабинети.</span>}
        </div>
      )}
    </section>
  );
}

function ReportForm({ meta }) {
  const [form, setForm] = useState({ report: "", teacher: "", class_name: meta.own_class, day: "", period: "" });
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (key) => (event) => setForm((old) => ({ ...old, [key]: event.target.value }));

  async function show(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const params = new URLSearchParams({ teacher: form.teacher, class_name: form.class_name, day: form.day, period: form.period });
    try {
      setResult(await api.get(`/api/reports/${form.report}/?${params}`));
    } catch (problem) {
      setResult(null);
      setError(problem.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <form className="panel report-form" onSubmit={show}>
        <div className="field">
          <label htmlFor="report">Справка</label>
          <select id="report" required value={form.report} onChange={set("report")}>
            <option value="">Изберете</option>
            {meta.reports.map((item) => <option key={item.key} value={item.key}>{item.title}</option>)}
          </select>
        </div>
        {meta.teachers.length > 0 && (
          <div className="field">
            <label htmlFor="teacher">Учител</label>
            <input id="teacher" list="teacher-list" value={form.teacher} onChange={set("teacher")} placeholder="име или фамилия" />
            <datalist id="teacher-list">{meta.teachers.map((name) => <option key={name} value={name} />)}</datalist>
          </div>
        )}
        <div className="field">
          <label htmlFor="class_name">Клас</label>
          {meta.classes.length ? (
            <select id="class_name" value={form.class_name} onChange={set("class_name")}>
              <option value="">Всички</option>
              {meta.classes.map((name) => <option key={name}>{name}</option>)}
            </select>
          ) : <input id="class_name" value={form.class_name} readOnly />}
        </div>
        <div className="field">
          <label htmlFor="day">Ден</label>
          <select id="day" value={form.day} onChange={set("day")}>
            <option value="">Днес</option>
            {meta.days.map((day) => <option key={day}>{day}</option>)}
          </select>
        </div>
        <div className="field">
          <label htmlFor="period">Час</label>
          <input id="period" type="number" min="1" max="14" value={form.period} onChange={set("period")} placeholder="сега" />
        </div>
        <button type="submit" className="btn" disabled={busy || !form.report}>Покажи</button>
      </form>
      {error && <p className="note note-error section" role="alert">{error}</p>}
      {result && <Result result={result} />}
    </>
  );
}

export default function Reports() {
  useTitle("Справки");
  const state = useData(app("reports/"));
  return (
    <Page state={state}>
      {(meta) => (
        <>
          <PageHead title="Справки по разписанието" text="Къде трябва да е някой според разписанието, а не къде е в действителност.">
            <Link className="btn btn-outline" to="/assistant/">Попитай асистента</Link>
          </PageHead>
          <ReportForm meta={meta} />
        </>
      )}
    </Page>
  );
}
