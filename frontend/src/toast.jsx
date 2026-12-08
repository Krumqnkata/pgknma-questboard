/*
 * Кратките съобщения след действие („Купено: Подсказка.“, „Грешна парола.“).
 * Показват се горе за няколко секунди. Грешките остават по-дълго.
 */
import { createContext, useCallback, useContext, useMemo, useState } from "react";

const ToastContext = createContext(null);
let nextId = 1;

export function ToastProvider({ children }) {
  const [items, setItems] = useState([]);

  const close = useCallback((id) => setItems((list) => list.filter((item) => item.id !== id)), []);

  const show = useCallback((text, kind) => {
    if (!text) return;
    const id = nextId++;
    setItems((list) => [...list.slice(-3), { id, text, kind }]);
    setTimeout(() => close(id), kind === "error" ? 9000 : 5000);
  }, [close]);

  const toast = useMemo(() => ({
    success: (text) => show(text, "success"),
    error: (text) => show(text, "error"),
  }), [show]);

  return (
    <ToastContext.Provider value={toast}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {items.map((item) => (
          <div key={item.id} className={`toast toast-${item.kind}`}>
            <span>{item.text}</span>
            <button type="button" onClick={() => close(item.id)} aria-label="Затвори съобщението">×</button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  return useContext(ToastContext);
}
