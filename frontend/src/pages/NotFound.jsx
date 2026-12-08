import { Link } from "react-router-dom";
import { useTitle } from "../hooks";

export default function NotFound() {
  useTitle("Страницата не е намерена");
  return (
    <section className="error-page">
      <p className="error-code">404</p>
      <h1>Страницата не е намерена</h1>
      <p className="lead">Няма такава страница или нямате достъп до нея. Проверете адреса или се върнете към началото.</p>
      <Link className="btn" to="/">Към началото</Link>
    </section>
  );
}
