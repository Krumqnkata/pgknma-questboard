/*
 * Полето за имейл при вход: едно поле, в което се пише името, а вдясно е доставчикът
 * („@edu.mon.bg ⌄“). Натискането отваря списък: най-отгоре трите най-чести, после
 * другите и накрая „Друг домейн…“ за писане на ръка. Списъкът е от „Настройки на играта“.
 *
 * Клавиатура: „@“ в името или стрелка надолу върху доставчика отварят списъка; там
 * стрелките местят, Enter избира, Esc затваря, а първата буква скача до доставчик с нея.
 * Поставен цял адрес („ivan@abv.bg“) се разделя сам. Последният доставчик се помни.
 */
import { useEffect, useRef, useState } from "react";
import Icon from "./Icon";

const OTHER = ""; // „Друг домейн“: пише се на ръка
const MAIN = 3; // толкова от началото на списъка са „Най-често“
const REMEMBERED = "qb-email-domain";

function remembered(domains) {
  try {
    const saved = localStorage.getItem(REMEMBERED);
    if (saved && domains.includes(saved)) return saved;
  } catch { /* напр. частен режим */ }
  return domains[0] ?? OTHER;
}

/** Запомня доставчика след успешен вход, за да е избран следващия път. */
export function rememberDomain(email) {
  try { localStorage.setItem(REMEMBERED, email.split("@")[1] || ""); } catch { /* няма значение */ }
}

export default function EmailField({ id = "email", domains, schoolDomain = "", onChange }) {
  const [name, setName] = useState("");
  const [domain, setDomain] = useState(() => remembered(domains));
  const [own, setOwn] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const box = useRef(null);
  const list = useRef(null);
  const toggle = useRef(null);
  const ownField = useRef(null);
  const focusAfter = useRef(null); // кое поле да получи фокуса, след като списъкът се затвори
  const typing = domain === OTHER;
  const options = [...domains, OTHER];
  const note = (item) => (item === "edu.mon.bg" ? "профил от МОН" : item === schoolDomain ? "училищен" : "");

  useEffect(() => {
    onChange(name ? `${name}@${typing ? own : domain}` : "");
  }, [name, domain, own, typing, onChange]);

  // Отвореният списък получава фокуса и затваря при натискане извън полето.
  useEffect(() => {
    if (!open) return undefined;
    list.current?.focus();
    const away = (event) => { if (!box.current?.contains(event.target)) setOpen(false); };
    document.addEventListener("pointerdown", away);
    return () => document.removeEventListener("pointerdown", away);
  }, [open]);

  useEffect(() => {
    if (open) list.current?.querySelector(`[data-index="${active}"]`)?.scrollIntoView({ block: "nearest" });
  }, [open, active]);

  // След избор фокусът отива в полето за домейн („Друг“) или обратно на бутона – след като са на екрана.
  useEffect(() => {
    if (open || !focusAfter.current) return;
    focusAfter.current.current?.focus();
    focusAfter.current = null;
  }, [open, typing]);

  function openList() {
    setActive(Math.max(0, options.indexOf(domain)));
    setOpen(true);
  }

  function choose(value) {
    focusAfter.current = value === OTHER ? ownField : toggle;
    setOpen(false);
    setDomain(value);
  }

  function typeName(text) {
    const value = text.trim();
    const at = value.indexOf("@");
    if (at === -1) {
      setName(value);
      return;
    }
    setName(value.slice(0, at));
    const typed = value.slice(at + 1).toLowerCase();
    if (!typed) openList(); // написа „@“: избира доставчика
    else if (domains.includes(typed)) setDomain(typed);
    else {
      setDomain(OTHER);
      setOwn(typed);
    }
  }

  function listKeys(event) {
    const last = options.length - 1;
    const moves = { ArrowDown: Math.min(active + 1, last), ArrowUp: Math.max(active - 1, 0), Home: 0, End: last };
    if (event.key in moves) {
      event.preventDefault();
      setActive(moves[event.key]);
    } else if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      choose(options[active]);
    } else if (event.key === "Escape") {
      event.preventDefault();
      focusAfter.current = typing ? ownField : toggle;
      setOpen(false);
    } else if (event.key === "Tab") {
      setOpen(false);
    } else if (/^[a-z0-9]$/i.test(event.key)) {
      // първата буква: следващият доставчик, който започва с нея
      const after = [...domains.slice(active + 1), ...domains.slice(0, active + 1)];
      const hit = after.find((item) => item.startsWith(event.key.toLowerCase()));
      if (hit) setActive(options.indexOf(hit));
    }
  }

  const option = (item, index) => (
    <li key={item || "other"} id={`${id}-option-${index}`} data-index={index} role="option"
      aria-selected={item === domain} className={`email-option${index === active ? " is-active" : ""}`}
      onPointerEnter={() => setActive(index)} onClick={() => choose(item)}>
      <span className="email-tick" aria-hidden="true">{item === domain && <Icon name="tick" size={16} />}</span>
      {item ? <span>{item}</span> : <span>Друг домейн…</span>}
      {item ? note(item) && <small>{note(item)}</small> : <Icon name="pen" size={16} />}
    </li>
  );

  return (
    <div className={`email-box${open ? " is-open" : ""}`} ref={box}>
      <input id={id} className="email-name" type="text" inputMode="email" autoComplete="username"
        autoCapitalize="none" spellCheck={false} required autoFocus placeholder="име" value={name}
        onChange={(event) => typeName(event.target.value)} />
      {typing ? (
        <span className="email-own">
          <span className="email-at" aria-hidden="true">@</span>
          <input ref={ownField} type="text" inputMode="url" autoCapitalize="none" spellCheck={false} required
            aria-label="Доставчик на имейла (напишете го)" placeholder="домейн.bg" value={own}
            onChange={(event) => setOwn(event.target.value.trim().replace(/^@/, "").toLowerCase())} />
          {domains.length > 0 && (
            <button type="button" className="email-pick" onClick={openList} aria-label="Избери доставчик от списъка"
              aria-haspopup="listbox" aria-expanded={open}>
              <Icon name="chevron" size={18} />
            </button>
          )}
        </span>
      ) : (
        <button ref={toggle} type="button" className="email-domain" aria-haspopup="listbox" aria-expanded={open}
          aria-controls={`${id}-domains`} aria-label={`Доставчик на имейла: ${domain}`}
          onClick={() => (open ? setOpen(false) : openList())}
          onKeyDown={(event) => {
            if (event.key === "ArrowDown" || event.key === "ArrowUp") {
              event.preventDefault();
              openList();
            }
          }}>
          <span className="email-at">@</span><span className="email-domain-name">{domain}</span>
          <Icon name="chevron" size={16} />
        </button>
      )}
      {open && (
        <ul ref={list} id={`${id}-domains`} className="email-menu" role="listbox" tabIndex={-1}
          aria-label="Доставчик на имейла" aria-activedescendant={`${id}-option-${active}`} onKeyDown={listKeys}>
          <li role="presentation" className="email-group">Най-често</li>
          {domains.slice(0, MAIN).map((item, index) => option(item, index))}
          {domains.length > MAIN && <li role="presentation" className="email-group">Други</li>}
          {domains.slice(MAIN).map((item, index) => option(item, MAIN + index))}
          <li role="presentation" className="email-divider" />
          {option(OTHER, options.length - 1)}
        </ul>
      )}
    </div>
  );
}
