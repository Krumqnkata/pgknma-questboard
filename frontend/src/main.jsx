/*
 * Входната точка на уеб приложението. Тук се свързват:
 *   - сесията (кой е влязъл),
 *   - съобщенията след действие,
 *   - маршрутите (кой адрес коя страница показва) от App.jsx.
 */
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import { SessionProvider } from "./session";
import { ToastProvider } from "./toast";
import "./styles/tokens.css";
import "./styles/base.css";
import "./styles/components.css";
import "./styles/pages.css";

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <BrowserRouter>
      <ToastProvider>
        <SessionProvider>
          <App />
        </SessionProvider>
      </ToastProvider>
    </BrowserRouter>
  </StrictMode>,
);

// Регистрира service worker-а, за да може сайтът да се инсталира като приложение
// и да показва „Няма връзка“, когато интернетът липсва (backend/web/views/app.py).
if ("serviceWorker" in navigator && import.meta.env.PROD) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch(() => { /* без него сайтът пак работи */ });
  });
}
