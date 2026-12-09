/*
 * Началната страница за гости: какво е Questboard. Само общи числа, без лични данни.
 * Вдясно е колаж от плочки като в приложението: най-новата мисия, опит, монети и ниво.
 */
import { Link } from "react-router-dom";
import { app } from "../api";
import { day } from "../format";
import { useData, useTitle } from "../hooks";
import { useSession } from "../session";
import Icon from "../components/Icon";
import LevelRing from "../components/LevelRing";
import SchoolBoard from "../components/SchoolBoard";
import { GuildChip, Loading } from "../components/ui";

// Текстовете на стъпките са от „Настройки на играта“, а иконите са тук.
const STEP_ICONS = ["flag", "check", "gift"];

export default function Landing() {
  useTitle("Мисии в училищния живот");
  const { school } = useSession();
  const { data } = useData(app("landing/"));
  if (!data) return <Loading />;
  const mission = data.mission;
  // Гилдията на най-новата мисия; без мисия картата е в цвета на Техничарите (или на първата гилдия)
  const guild = data.guilds.find((item) => item.name === mission?.guild)
    || data.guilds.find((item) => item.icon === "wrench") || data.guilds[0];

  return (
    <div className="landing">
      <section className="hero">
        <div className="hero-copy">
          {school?.logo_url && <img className="school-logo" src={school.logo_url} alt={`Лого на ${school.name || "училището"}`} />}
          <h1 className="hero-title">{data.texts.title}</h1>
          <p className="hero-text">{data.texts.text}</p>
          <div className="form-actions">
            <Link className="btn btn-big" to="/login/">Вход</Link>
            <a className="btn btn-big btn-outline" href="#kak-raboti">Как работи</a>
          </div>
        </div>

        <div className="collage" aria-label="Най-новата активна мисия">
          <div className={`mission collage-mission guild-${guild?.id}`}>
            <div className="mission-top">
              <span className="mission-icon" aria-hidden="true"><Icon name={guild?.icon || "wrench"} size={20} /></span>
              <span className="mission-source">{mission?.guild || guild?.name}</span>
              <span className="xp-pill">+{mission?.xp ?? 50} XP</span>
            </div>
            <h3>{mission?.title || "Първата мисия"}</h3>
            <p className="mission-text">{mission ? `Срок до ${day(mission.deadline)}.` : "Учителите публикуват мисиите тук."}</p>
          </div>
          <div className="collage-chip stat-xp" aria-hidden="true"><Icon name="bolt" size={18} />+{mission?.xp ?? 50} XP</div>
          <div className="collage-chip stat-coin" aria-hidden="true"><Icon name="coin" size={18} />+1 монета</div>
          <div className="collage-ring" aria-hidden="true"><LevelRing level={4} percent={66} size={96} /></div>
        </div>
      </section>

      <div className="chip-row" aria-label="Гилдии">
        {data.guilds.map((item) => <GuildChip key={item.id} guild={item} />)}
      </div>

      <section className="numbers" aria-label="Платформата в числа">
        <div className="tile stat stat-level"><b>{data.numbers.missions}</b><span>активни мисии</span></div>
        <div className="tile stat stat-coin"><b>{data.numbers.students}</b><span>ученици</span></div>
        <div className="tile stat stat-streak"><b>{data.numbers.approved}</b><span>изпълнени мисии</span></div>
        <div className="tile stat stat-xp"><b>{data.numbers.xp}</b><span>спечелен опит (XP)</span></div>
      </section>

      <section className="section" id="kak-raboti">
        <h2>Как работи</h2>
        <ol className="how">
          {data.texts.steps.map((step, index) => (
            <li key={index} className="tile">
              <span className="how-icon" aria-hidden="true"><Icon name={STEP_ICONS[index]} size={22} /></span>
              <h3>{step.title}</h3>
              <p className="muted">{step.text}</p>
            </li>
          ))}
        </ol>
      </section>

      <SchoolBoard />
    </div>
  );
}
