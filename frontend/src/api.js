/*
 * Връзката с API-то на Django. Всички заявки на приложението минават оттук.
 *
 * - Входът е със сесия (бисквитка), както в администрацията. Няма токени в браузъра.
 * - Django изисква CSRF ключ при всяко действие (POST). Взимаме го от бисквитката csrftoken.
 * - При грешка се хвърля ApiError с текста от сървъра (на български), за да се покаже на човека.
 */

export const APP = "/api/app/";

export class ApiError extends Error {
  constructor(message, status, data) {
    super(message);
    this.status = status;
    this.data = data || {};
  }
}

function csrfToken() {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : "";
}

const GENERIC = {
  403: "Нямате достъп до тази страница.",
  404: "Няма такава страница или нямате достъп до нея.",
  413: "Файловете са твърде големи.",
  500: "Грешка в сървъра. Опитайте пак след малко.",
};

export async function request(method, url, body, options = {}) {
  const init = { method, credentials: "same-origin", headers: { Accept: "application/json" }, ...options };
  if (method !== "GET") init.headers["X-CSRFToken"] = csrfToken();
  if (body instanceof FormData) {
    init.body = body; // браузърът сам слага multipart/form-data с файловете
  } else if (body !== undefined) {
    init.headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(url, init);
  } catch {
    throw new ApiError("Няма връзка със сървъра. Проверете интернета и опитайте отново.", 0);
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    // Временна парола: първо трябва да се смени (backend/accounts/middleware.py).
    if (data.code === "password_change" && window.location.pathname !== "/password/") {
      window.location.assign("/password/");
    }
    throw new ApiError(data.detail || GENERIC[response.status] || "Възникна грешка. Опитайте отново.",
      response.status, data);
  }
  return data;
}

export const api = {
  get: (url) => request("GET", url),
  post: (url, body) => request("POST", url, body ?? {}),
};

/** Адрес от API-то на приложението: app("missions/5/") → "/api/app/missions/5/". */
export const app = (path) => APP + path;
