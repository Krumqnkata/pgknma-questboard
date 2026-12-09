/*
 * Дати, числа и думи на български.
 * Сървърът праща датите във вид ISO 8601 (2026-12-07T14:30:00+02:00),
 * а тук се показват като „7 декември, 14:30“ в часовата зона на училището.
 */

const ZONE = "Europe/Sofia";

function parts(value, options) {
  const date = new Date(value);
  const formatted = new Intl.DateTimeFormat("bg-BG", { timeZone: ZONE, ...options }).formatToParts(date);
  return Object.fromEntries(formatted.map((part) => [part.type, part.value]));
}

/** „7 декември“ */
export function day(value) {
  if (!value) return "";
  const p = parts(value, { day: "numeric", month: "long" });
  return `${p.day} ${p.month}`;
}

/** „7 декември 2026“ */
export function dayYear(value) {
  if (!value) return "";
  const p = parts(value, { day: "numeric", month: "long", year: "numeric" });
  return `${p.day} ${p.month} ${p.year}`;
}

/** „7 декември, 14:30“ */
export function dayTime(value) {
  if (!value) return "";
  const p = parts(value, { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
  return `${p.day} ${p.month}, ${p.hour}:${p.minute}`;
}

/** „7 декември 2026, 14:30“ */
export function fullDate(value) {
  if (!value) return "";
  const p = parts(value, { day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit",
    hourCycle: "h23" });
  return `${p.day} ${p.month} ${p.year}, ${p.hour}:${p.minute}`;
}

/** „14:30“ */
export function time(value) {
  if (!value) return "";
  const p = parts(value, { hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
  return `${p.hour}:${p.minute}`;
}

/** Колко остава до срока: „последен ден“, „остава 1 ден“, „остават 3 дни“. */
export function timeLeft(deadline) {
  const hours = (new Date(deadline) - Date.now()) / 3600000;
  if (hours <= 24) return "последен ден";
  const days = Math.ceil(hours / 24);
  return days === 1 ? "остава 1 ден" : `остават ${days} дни`;
}

export const isSoon = (deadline) => new Date(deadline) - Date.now() <= 3 * 86400000;
export const isNew = (created) => Date.now() - new Date(created) <= 3 * 86400000;

/** Единствено или множествено число: plural(1, "монета", "монети") → „1 монета“. */
/** Адресът на формата за копие на мисия: попълнена като нея, без срока. */
export function copyLink(mission) {
  return `/${mission.is_homework ? "homework" : "missions"}/new/?copy=${mission.id}`;
}

export function plural(count, one, many) {
  return `${count} ${Math.abs(count) === 1 ? one : many}`;
}

export const coins = (count) => plural(count, "монета", "монети");

/** Размер на файл: „340 KB“, „2,1 MB“. */
export function fileSize(bytes) {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1).replace(".", ",")} MB`;
}

/**
 * Трудност на мисия според XP спрямо най-многото позволено:
 * до 1/3 е лесна, до 2/3 е средна, над това е трудна.
 */
export function difficulty(xp, maxXp) {
  const share = (xp || 0) / (maxXp || 1);
  if (share <= 1 / 3) return { slug: "easy", name: "Лесна" };
  if (share <= 2 / 3) return { slug: "medium", name: "Средна" };
  return { slug: "hard", name: "Трудна" };
}
