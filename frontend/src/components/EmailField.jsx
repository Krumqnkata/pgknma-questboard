/*
 * Полето за имейл при вход: името се пише, „@“ стои винаги, а доставчикът се избира
 * от падащо меню (gmail.com, abv.bg...). Ако го няма в списъка, „друг“ позволява
 * домейнът да се напише на ръка. Списъкът е от „Настройки на играта“.
 *
 * Ако някой постави целия адрес или браузърът го попълни сам, той се разделя:
 * „ivan@abv.bg“ → „ivan“ и доставчик abv.bg. Последният избран доставчик се помни.
 */
import { useEffect, useRef, useState } from "react";

const OTHER = ""; // „друг“: домейнът се пише на ръка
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

export default function EmailField({ id = "email", domains, onChange }) {
  const [name, setName] = useState("");
  const [domain, setDomain] = useState(() => remembered(domains));
  const [own, setOwn] = useState(""); // написаният на ръка домейн
  const domainField = useRef(null);
  const typing = domain === OTHER;

  useEffect(() => {
    onChange(name ? `${name}@${typing ? own : domain}` : "");
  }, [name, domain, own, typing, onChange]);

  function typeName(text) {
    const value = text.trim();
    const at = value.indexOf("@");
    if (at === -1) {
      setName(value);
      return;
    }
    // Цял адрес (поставен или от браузъра): името отделно, доставчикът от списъка или на ръка.
    setName(value.slice(0, at));
    const typed = value.slice(at + 1).toLowerCase();
    if (!typed) {
      // Написа „@“: продължава в менюто (там първите букви избират доставчика) или в полето за домейн.
      domainField.current?.focus();
      return;
    }
    if (domains.includes(typed)) {
      setDomain(typed);
    } else {
      setDomain(OTHER);
      setOwn(typed);
    }
  }

  return (
    <div className="email-split">
      <input id={id} type="text" inputMode="email" autoComplete="username" autoCapitalize="none" spellCheck={false}
        required autoFocus value={name} onChange={(event) => typeName(event.target.value)} placeholder="име" />
      <span className="email-at" aria-hidden="true">@</span>
      {typing ? (
        <span className="email-own">
          <input ref={domainField} type="text" inputMode="url" autoCapitalize="none" spellCheck={false} required
            autoFocus={domains.length > 0} aria-label="Доставчик на имейла (напишете го)" placeholder="домейн.bg"
            value={own} onChange={(event) => setOwn(event.target.value.trim().replace(/^@/, "").toLowerCase())} />
          {domains.length > 0 && (
            <button type="button" className="link-button" onClick={() => setDomain(domains[0])}>списък</button>
          )}
        </span>
      ) : (
        <select ref={domainField} aria-label="Доставчик на имейла" value={domain}
          onChange={(event) => setDomain(event.target.value)}>
          {domains.map((item) => <option key={item} value={item}>{item}</option>)}
          <option value={OTHER}>друг (ще го напиша)</option>
        </select>
      )}
    </div>
  );
}
