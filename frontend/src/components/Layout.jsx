/*
 * Рамката на всяка страница.
 *   компютър: меню отляво (икона и надпис), съдържанието вдясно;
 *   телефон: лента горе (лого, известия, профил) и плаващо меню отдолу, под палеца.
 * Тук са и бутонът за асистента, долният колонтитул и съобщението за бисквитките.
 */
import { useCallback, useEffect, useState } from "react";
import { Link, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useSession } from "../session";
import Avatar from "./Avatar";
import Chat from "./Chat";
import Icon from "./Icon";

// Менюто според ролята. match: кои адреси светят като „тук си“.
const MENUS = {
  student: [
    { to: "/", label: "Начало", icon: "home", match: (p) => p === "/" },
    { to: "/missions/", label: "Мисии", icon: "flag", match: (p) => p.startsWith("/missions") },
    // count: "lead" – заявките, които чакат ученика ръководител (само ако води гилдия)
    { to: "/guilds/", label: "Гилдии", icon: "shield", match: (p) => p.startsWith("/guilds") || p.startsWith("/tests"), count: "lead" },
    { to: "/shop/", label: "Магазин", icon: "bag", match: (p) => p.startsWith("/shop") },
    { to: "/leaderboard/", label: "Класация", icon: "trophy", match: (p) => p.startsWith("/leaderboard") },
  ],
  teacher: [
    { to: "/review/", label: "Днес", icon: "check", match: (p) => p.startsWith("/review"), count: "review" },
    { to: "/missions/", label: "Мисии", icon: "flag", match: (p) => p.startsWith("/missions") || p.startsWith("/homework") },
    { to: "/guilds/", label: "Гилдии", icon: "shield", match: (p) => p.startsWith("/guilds") || p.startsWith("/tests") },
    { to: "/purchases/", label: "Награди", icon: "gift", match: (p) => p.startsWith("/purchases") || p.startsWith("/rewards") },
    // На телефона класацията на учителя е от „Днес“ (стъпка „Виж резултата“), за да има място за справките.
    { to: "/leaderboard/", label: "Класация", icon: "trophy", match: (p) => p.startsWith("/leaderboard"), dock: false },
    { to: "/reports/", label: "Справки", icon: "calendar", match: (p) => p.startsWith("/reports") },
  ],
};

function Brand({ school }) {
  return (
    <Link className="brand" to="/">
      {school?.logo_url ? <img className="brand-logo" src={school.logo_url} alt="" width="40" height="40" />
        : <span className="brand-mark" aria-hidden="true"><Icon name="sparkle" size={22} /></span>}
      <span className="brand-text">
        <strong>Questboard</strong>
        <span>{school?.name || "Мисии в училищния живот"}</span>
      </span>
    </Link>
  );
}

function ThemeToggle({ withLabel = false }) {
  const [theme, setTheme] = useState(() => document.documentElement.dataset.theme || "light");
  function toggle() {
    const next = theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("qb-theme", next); } catch { /* напр. частен режим */ }
    setTheme(next);
  }
  const label = theme === "dark" ? "Светла тема" : "Тъмна тема";
  return (
    <button type="button" className={withLabel ? "side-link" : "icon-button"} onClick={toggle} aria-pressed={theme === "dark"}
      aria-label={withLabel ? undefined : label} title={label}>
      <span className={withLabel ? "side-icon" : "icon-wrap"}><Icon name={theme === "dark" ? "sun" : "moon"} /></span>
      {withLabel && <span>{label}</span>}
    </button>
  );
}

function CookieNote() {
  const [seen, setSeen] = useState(() => {
    try { return !!localStorage.getItem("qb-cookies"); } catch { return false; }
  });
  if (seen) return null;
  function ok() {
    try { localStorage.setItem("qb-cookies", "1"); } catch { /* ще се покаже пак */ }
    setSeen(true);
  }
  // Ползваме само необходими бисквитки, затова тук се съобщава, без да се иска съгласие.
  return (
    <div className="cookie-note" role="region" aria-label="Бисквитки">
      <p>Questboard ползва само бисквитки, без които сайтът не работи: за входа и за защита на формите.
        Няма реклами и проследяване. <Link to="/privacy/#cookies">Подробности</Link></p>
      <button type="button" className="btn btn-small" onClick={ok}>Разбрах</button>
    </div>
  );
}

/*
 * Асистентът: бутонът е в менюто (отстрани на компютър, горе до звънчето на телефон),
 * а не да плава над страницата и да закрива бутони. Прозорецът с разговора се отваря
 * долу вдясно само при нужда.
 */
function AssistantButton({ open, onToggle, withLabel = false, className }) {
  return (
    <button type="button" className={className} onClick={onToggle} aria-expanded={open} aria-controls="assistant-popup"
      aria-label={withLabel ? undefined : "Асистент"}>
      <span className={withLabel ? "side-icon" : "icon-wrap"}><Icon name={open ? "close" : "chat"} size={withLabel ? 20 : 22} /></span>
      {withLabel && <span>Асистент</span>}
    </button>
  );
}

function AssistantPopup({ onClose }) {
  useEffect(() => {
    const close = (event) => event.key === "Escape" && onClose();
    document.addEventListener("keydown", close);
    return () => document.removeEventListener("keydown", close);
  }, [onClose]);
  return (
    <section className="assistant-popup" id="assistant-popup" role="dialog" aria-label="Асистент">
      <header>
        <span className="assistant-face" aria-hidden="true"><Icon name="sparkle" size={18} /></span>
        <strong>Асистент</strong>
        <Link to="/assistant/" onClick={onClose} className="small">На цял екран</Link>
        <button type="button" className="icon-button" onClick={onClose} aria-label="Затвори"><Icon name="close" size={18} /></button>
      </header>
      <Chat onNavigate={onClose} />
    </section>
  );
}

function NavItem({ item, pathname, count, className }) {
  const active = item.match(pathname);
  return (
    <Link to={item.to} className={`${className}${active ? " active" : ""}`} aria-current={active ? "page" : undefined}>
      <span className="side-icon"><Icon name={item.icon} size={20} /></span>
      <span className="nav-label">{item.label}</span>
      {count > 0 && <b className="nav-count" aria-label={`${count} чакат`}>{count}</b>}
    </Link>
  );
}

export default function Layout() {
  const { user, school, counts, assistant_enabled: assistantOn, logout } = useSession();
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const menu = (user && MENUS[user.role]) || [];
  const count = (item) => (item.count && counts?.[item.count]) || 0;
  const name = user?.nickname || user?.name || user?.email;
  const [assistantOpen, setAssistantOpen] = useState(false);
  const closeAssistant = useCallback(() => setAssistantOpen(false), []);
  const toggleAssistant = () => setAssistantOpen((open) => !open);
  // Асистентът не се показва на своята страница и докато се решава тест.
  const assistant = assistantOn && user && user.role !== "admin" && !user.must_change_password
    && !pathname.startsWith("/assistant") && !pathname.startsWith("/tests/attempt");

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  async function leave() {
    await logout();
    navigate("/");
  }

  return (
    <div className={`app${menu.length ? " has-menu" : " is-guest"}`}>
      <a className="skip-link" href="#content">Към съдържанието</a>

      {menu.length > 0 && (
        <aside className="sidebar" aria-label="Меню">
          <Brand school={school} />
          <nav className="side-nav" aria-label="Основно меню">
            {menu.map((item) => <NavItem key={item.to} item={item} pathname={pathname} count={count(item)} className="side-link" />)}
            {user.role === "student" && (
              <NavItem item={{ to: "/notifications/", label: "Известия", icon: "bell", match: (p) => p.startsWith("/notifications") }}
                pathname={pathname} count={counts?.notifications || 0} className="side-link" />
            )}
            {user.is_staff && (
              <a className="side-link" href="/admin/"><span className="side-icon"><Icon name="more" /></span>Администрация</a>
            )}
          </nav>
          <div className="side-foot">
            {assistant && <AssistantButton open={assistantOpen} onToggle={toggleAssistant} withLabel className="side-link" />}
            <ThemeToggle withLabel />
            <Link className="side-me" to="/profile/">
              {user.avatar ? <Avatar avatar={user.avatar} size={38} /> : <span className="side-icon"><Icon name="users" /></span>}
              <span><strong>{name}</strong><small>{user.role_label}</small></span>
            </Link>
            <button type="button" className="side-link" onClick={leave}>
              <span className="side-icon"><Icon name="logout" /></span><span>Изход</span>
            </button>
          </div>
        </aside>
      )}

      <header className="topbar">
        <Brand school={school} />
        <div className="tools">
          {assistant && <AssistantButton open={assistantOpen} onToggle={toggleAssistant} className="icon-button" />}
          {user?.role === "student" && (
            <Link className="icon-button bell" to="/notifications/"
              aria-label={counts?.notifications ? `Известия: ${counts.notifications} нови` : "Известия"}>
              <Icon name="bell" />
              {counts?.notifications > 0 && <span className="bell-count" aria-hidden="true">{counts.notifications}</span>}
            </Link>
          )}
          <ThemeToggle />
          {user ? (
            <Link className="me-link" to="/profile/" aria-label={`Профил: ${name}`}>
              {user.avatar ? <Avatar avatar={user.avatar} size={36} /> : <Icon name="users" />}
            </Link>
          ) : pathname !== "/login/" && <Link className="btn btn-small" to="/login/">Вход</Link>}
        </div>
      </header>

      <div className="stage">
        <main id="content" className="main">
          <Outlet />
        </main>
        <footer className="footer">
          <span>Questboard{school?.name ? ` в ${school.name}` : ""}: училищна платформа с мисии, точки и асистент.</span>
          <nav aria-label="Правна информация">
            <Link to="/terms/">Условия за ползване</Link>
            <Link to="/privacy/">Поверителност</Link>
            <span>Отворен код под лиценз GPL-3.0</span>
          </nav>
        </footer>
      </div>

      {menu.length > 0 && (
        <nav className="dock" aria-label="Меню">
          {menu.filter((item) => item.dock !== false).map((item) => (
            <NavItem key={item.to} item={item} pathname={pathname} count={count(item)} className="dock-link" />
          ))}
        </nav>
      )}

      {assistant && assistantOpen && <AssistantPopup onClose={closeAssistant} />}
      <CookieNote />
    </div>
  );
}
