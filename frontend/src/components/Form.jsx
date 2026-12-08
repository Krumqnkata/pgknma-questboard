/*
 * Форма, описана от сървъра (backend/api/app/forms.py → form_schema).
 *
 * Сървърът казва кои са полетата, етикетите, подсказките и възможностите за избор.
 * Тук те се рисуват, а при запис данните се пращат като FormData (с файловете).
 * Сървърът ги проверява със същата Django форма; грешките идват до всяко поле.
 *
 *   <SchemaForm schema={data.form} action={app("missions/new/")} submit="Публикувай" onDone={...} />
 */
import { useEffect, useMemo, useRef, useState } from "react";
import { request } from "../api";
import { useToast } from "../toast";
import { useSession } from "../session";

function initialValues(schema) {
  return Object.fromEntries(schema.fields.map((field) => [field.name, field.value]));
}

export default function SchemaForm({ schema, action, submit, onDone, preset, extra, children, className = "",
  submitClass = "btn", disabled = false }) {
  const [values, setValues] = useState(() => initialValues(schema));
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const form = useRef(null);
  const toast = useToast();
  const { refresh } = useSession();

  // Ново описание от сървъра (напр. след запис): стойностите се взимат наново.
  useEffect(() => {
    setValues(initialValues(schema));
    setErrors({});
  }, [schema]);

  // Готови стойности отвън (напр. черновата от асистента) се слагат върху формата.
  useEffect(() => {
    if (preset) setValues((old) => ({ ...old, ...preset }));
  }, [preset]);

  const set = (name, value) => setValues((old) => ({ ...old, [name]: value }));

  async function send(event) {
    event.preventDefault();
    const data = new FormData();
    for (const field of schema.fields) {
      const value = values[field.name];
      if (field.type === "checkbox") {
        if (value) data.append(field.name, "on");
      } else if (field.type === "checkboxes" || field.type === "files") {
        (value || []).forEach((item) => data.append(field.name, item));
      } else {
        data.append(field.name, value ?? "");
      }
    }
    Object.entries(extra || {}).forEach(([name, value]) => data.append(name, value));
    setBusy(true);
    try {
      const result = await request("POST", action, data);
      setErrors({});
      if (result.message) toast.success(result.message);
      refresh();
      await onDone?.(result);
    } catch (error) {
      setErrors(error.data?.errors || {});
      toast.error(error.message);
      // Курсорът отива в първото поле с грешка (след като React покаже грешките).
      requestAnimationFrame(() => form.current?.querySelector('[aria-invalid="true"]')?.focus());
    } finally {
      setBusy(false);
    }
  }

  const fields = useMemo(() => Object.fromEntries(schema.fields.map((field) => [field.name, field])), [schema]);
  const field = (name) => fields[name] && (
    <Field key={name} field={fields[name]} value={values[name]} errors={errors[name]} onChange={(v) => set(name, v)} />
  );
  const main = schema.main || schema.fields.map((item) => item.name);
  const more = schema.main ? schema.fields.filter((item) => !main.includes(item.name)) : [];

  return (
    <form ref={form} className={`form ${className}`} onSubmit={send} noValidate>
      {(errors.__all__ || []).map((text) => <p key={text} className="note note-error">{text}</p>)}
      {main.map(field)}
      {more.length > 0 && (
        <details className="more-fields" open={schema.more_open || more.some((item) => errors[item.name])}>
          <summary>Още настройки <span className="muted small">по желание: {schema.more_summary}</span></summary>
          {more.map((item) => field(item.name))}
        </details>
      )}
      <div className="form-actions">
        <button type="submit" className={submitClass} disabled={busy || disabled}>{busy ? "Изпращане..." : submit}</button>
        {children}
      </div>
    </form>
  );
}

export function Field({ field, value, errors, onChange }) {
  const id = `f-${field.name}`;
  const help = field.help && <small className="help" id={`${id}-help`}>{field.help}</small>;
  const errorList = (errors || []).map((text) => <small key={text} className="error">{text}</small>);
  const common = {
    id, name: field.name, "aria-invalid": errors?.length ? "true" : undefined,
    "aria-describedby": field.help ? `${id}-help` : undefined, ...field.attrs,
  };

  if (field.type === "checkbox") {
    return (
      <div className={`field field-check${errors?.length ? " has-error" : ""}`}>
        <label><input type="checkbox" {...common} checked={!!value} onChange={(e) => onChange(e.target.checked)} />
          {field.label}</label>
        {help}{errorList}
      </div>
    );
  }

  let input;
  if (field.type === "textarea") {
    input = <textarea {...common} rows={field.attrs.rows || 3} value={value} onChange={(e) => onChange(e.target.value)} />;
  } else if (field.type === "select") {
    input = (
      <select {...common} value={value} onChange={(e) => onChange(e.target.value)}>
        {field.choices.map((choice) => <option key={choice.value} value={choice.value}>{choice.label}</option>)}
      </select>
    );
  } else if (field.type === "checkboxes") {
    const picked = value || [];
    const toggle = (choice) => onChange(picked.includes(choice) ? picked.filter((v) => v !== choice) : [...picked, choice]);
    input = (
      <div className="check-list" role="group" aria-labelledby={`${id}-label`}>
        {field.choices.filter((choice) => choice.value !== "").map((choice) => (
          <label key={choice.value}>
            <input type="checkbox" checked={picked.includes(choice.value)} onChange={() => toggle(choice.value)} />
            {choice.label}
          </label>
        ))}
      </div>
    );
  } else if (field.type === "files") {
    input = <FilePicker id={id} accept={field.attrs.accept} files={value || []} onChange={onChange} />;
  } else {
    input = <input type={field.type} {...common} value={value ?? ""} onChange={(e) => onChange(e.target.value)} />;
  }

  return (
    <div className={`field${errors?.length ? " has-error" : ""}`}>
      <label htmlFor={id} id={`${id}-label`}>{field.label}{field.required && <span className="req" aria-hidden="true"> *</span>}</label>
      {input}
      {help}{errorList}
    </div>
  );
}

/** Избор на файлове с бутон на български (бутонът на браузъра е на езика на браузъра). */
export function FilePicker({ id, accept, files, onChange }) {
  const input = useRef(null);
  useEffect(() => {
    if (!files.length && input.current) input.current.value = "";
  }, [files]);
  return (
    <div className="file-picker">
      <input ref={input} id={id} type="file" multiple accept={accept} className="sr-only"
        onChange={(e) => onChange(Array.from(e.target.files))} />
      <label htmlFor={id} className="btn btn-outline btn-small">Избери файлове</label>
      <span className="file-names">{files.length ? files.map((file) => file.name).join(", ") : "Няма избрани файлове"}</span>
    </div>
  );
}
