/*
 * Части, общи за няколко страници: файловете към заявка или мисия,
 * следващата стъпка (кръгът на работа), значките, текстът с връзки
 * и малката форма „Отмени“ с причина.
 */
import { useState } from "react";
import { Link } from "react-router-dom";
import { fileSize } from "../format";
import Icon from "./Icon";

/** Файловете към заявка или мисия. Отварят се през Django с проверка на правата. */
export function Files({ files }) {
  if (!files?.length) return null;
  return (
    <ul className="files">
      {files.map((file) => (
        <li key={file.id}>
          {file.is_image ? (
            <a href={file.url} target="_blank" rel="noopener noreferrer" className="file-thumb">
              <img src={file.url} alt={`Снимка: ${file.name}`} loading="lazy" />
            </a>
          ) : (
            <a href={file.url} target="_blank" rel="noopener noreferrer" className="file-doc">
              <Icon name="file" />
              <span>{file.name}<small>{file.kind_label}, {fileSize(file.size)}</small></span>
            </a>
          )}
        </li>
      ))}
    </ul>
  );
}

/**
 * Текст от ученик или учител: адресите в него стават връзки (напр. към видео).
 * Всичко се показва като обикновен текст, затова в него не може да има HTML.
 */
export function Linkify({ text }) {
  if (!text) return null;
  const pieces = text.split(/(https?:\/\/[^\s<>"]+)/g);
  return (
    <span className="pre">
      {pieces.map((piece, index) => (index % 2
        ? <a key={index} href={piece} target="_blank" rel="noopener noreferrer nofollow">{piece}</a>
        : piece))}
    </span>
  );
}

/**
 * Следващата стъпка и пътят до наградата (backend/web/cycle.py):
 *   ученик:  избери, изпълни и подай, проверка, награда
 *   учител:  задай, провери, награди, виж резултата
 * Стъпките преди текущата са минати, текущата свети.
 */
export function NextStep({ cycle, className = "" }) {
  const now = cycle.steps.findIndex((step) => step.is_now);
  return (
    <section className={`next-step ${className}`} aria-label="Какво следва">
      <div className="next-head">
        <span className="next-icon" aria-hidden="true"><Icon name="sparkle" size={22} /></span>
        <p>{cycle.headline}</p>
        {cycle.link && <Link className="btn btn-small" to={cycle.link}>{cycle.label}</Link>}
      </div>
      <ol className="track">
        {cycle.steps.map((step, index) => (
          <li key={step.title} className={index < now ? "is-past" : index === now ? "is-now" : ""}
            aria-current={index === now ? "step" : undefined}>
            <Link to={step.link}>
              <span className="track-dot" aria-hidden="true">{index < now ? "✓" : index + 1}</span>
              <span className="track-text"><b>{step.title}</b><span>{step.text}</span></span>
            </Link>
          </li>
        ))}
      </ol>
    </section>
  );
}

/** Значките: кръгли медали. Получените са цветни, останалите показват докъде е стигнал ученикът. */
export function Badges({ badges }) {
  return (
    <ul className="medals">
      {badges.map((badge) => (
        <li key={badge.name} className={badge.earned ? "medal earned" : "medal"} title={badge.description}>
          <span className="medal-face" style={{ "--p": `${badge.earned ? 100 : badge.percent}%` }}>
            <Icon name={badge.icon} size={26} />
          </span>
          <strong>{badge.name}</strong>
          <span className="muted small">{badge.earned ? "получена" : `${badge.value} от ${badge.threshold}`}</span>
          <span className="sr-only">{badge.description}</span>
        </li>
      ))}
    </ul>
  );
}

/**
 * „Отмени“ с причина: отваря се малко поле, причината вижда ученикът.
 * onSubmit(why) връща обещание; след успех формата се затваря.
 */
export function ReasonForm({ label = "Отмени", placeholder = "Защо? Ученикът ще го види", onSubmit }) {
  const [open, setOpen] = useState(false);
  const [why, setWhy] = useState("");
  if (!open) {
    return <button type="button" className="link-button danger" onClick={() => setOpen(true)}>{label}</button>;
  }
  async function send(event) {
    event.preventDefault();
    const result = await onSubmit(why);
    if (result) { setOpen(false); setWhy(""); }
  }
  return (
    <form className="reason-form" onSubmit={send}>
      <input value={why} onChange={(e) => setWhy(e.target.value)} placeholder={placeholder} required minLength={3}
        maxLength={200} aria-label="Причина" autoFocus />
      <button type="submit" className="btn btn-danger btn-small">{label}</button>
      <button type="button" className="link-button" onClick={() => setOpen(false)}>Затвори</button>
    </form>
  );
}
