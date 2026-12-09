/*
 * Класацията: гилдии, класове и ученици. Учениците се виждат само с псевдоними.
 * Филтрите са в адреса (?period=week&guild=2), за да може класацията да се сподели с връзка.
 */
import { useSearchParams } from "react-router-dom";
import { app } from "../api";
import { useData, useTitle } from "../hooks";
import Avatar, { Who } from "../components/Avatar";
import Icon from "../components/Icon";
import { GuildChip, Page, PageHead, Segmented, Table } from "../components/ui";

function Movement({ row, period }) {
  if (period !== "all" || !row.movement) return null;
  const up = row.movement > 0;
  return (
    <span className={`move ${up ? "up" : "down"}`}
      title={`${up ? "нагоре" : "надолу"} с ${Math.abs(row.movement)} от началото на седмицата`}>
      {up ? "▲" : "▼"}{Math.abs(row.movement)}
    </span>
  );
}

function StudentRow({ row, period }) {
  return (
    <tr className={`${row.is_me ? "me" : ""}${row.rank <= 3 && row.xp ? ` top-${row.rank}` : ""}`}>
      <td className="rank">{row.rank}<Movement row={row} period={period} /></td>
      <td><Who student={row} me={row.is_me} /></td>
      <td>{row.guilds.length ? row.guilds.map((guild) => <GuildChip key={guild.id} guild={guild} />)
        : <span className="muted">без гилдия</span>}</td>
      <td className="num">{row.level}</td>
      <td className="num"><strong>{row.xp}</strong></td>
    </tr>
  );
}

export default function Leaderboard() {
  useTitle("Класация");
  const [params, setParams] = useSearchParams();
  const state = useData(app(`leaderboard/?${params.toString()}`));
  const change = (key, value) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value); else next.delete(key);
    setParams(next, { replace: true });
  };

  return (
    <Page state={state}>
      {(data) => {
        const podium = data.students.slice(0, 3).filter((row) => row.xp);
        return (
          <>
            <PageHead title="Класация" text="Учениците се показват само с псевдоними.">
              <Segmented label="Период" value={data.period} onChange={(value) => change("period", value === "all" ? "" : value)}
                options={[{ value: "week", label: "Тази седмица" }, { value: "all", label: "Общо" }]} />
            </PageHead>

            {podium.length === 3 && (
              <ol className="top3" aria-label="Първите трима">
                {podium.map((row) => (
                  <li key={row.id} className={`top3-${row.rank}${row.is_me ? " is-me" : ""}`}>
                    <span className="top3-rank" aria-label={`място ${row.rank}`}>
                      {row.rank === 1 ? <Icon name="crown" size={18} /> : row.rank}
                    </span>
                    <Avatar avatar={row.avatar} size={row.rank === 1 ? 72 : 56} />
                    <strong>{row.name}</strong>
                    {row.title && <span className="player-title">{row.title}</span>}
                    <span className="top3-xp">{row.xp} XP</span>
                  </li>
                ))}
              </ol>
            )}

            <section className="section">
              <div className="section-head">
                <h2>Ученици{data.period === "week" && <span className="muted small"> XP от началото на седмицата</span>}</h2>
                <div className="inline-filters">
                  <label className="sr-only" htmlFor="filter-guild">Гилдия</label>
                  <select id="filter-guild" value={params.get("guild") || ""} onChange={(e) => change("guild", e.target.value)}>
                    <option value="">Всички гилдии</option>
                    {data.filters.guilds.map((guild) => <option key={guild.id} value={guild.id}>{guild.name}</option>)}
                  </select>
                  <label className="sr-only" htmlFor="filter-class">Клас</label>
                  <select id="filter-class" value={params.get("class") || ""} onChange={(e) => change("class", e.target.value)}>
                    <option value="">Всички класове</option>
                    {data.filters.classes.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
                  </select>
                  <Segmented label="Колко ученици" value={String(data.top)} onChange={(value) => change("top", value === "10" ? "" : value)}
                    options={[{ value: "10", label: "Топ 10" }, { value: "100", label: "Топ 100" }]} />
                </div>
              </div>
              <Table stack={false} className="ranking">
                <thead><tr><th>#</th><th>Псевдоним</th><th>Гилдия</th><th className="num">Ниво</th><th className="num">XP</th></tr></thead>
                <tbody>
                  {data.students.map((row) => <StudentRow key={row.id} row={row} period={data.period} />)}
                  {!data.students.length && <tr><td colSpan="5" className="muted">Няма ученици по този филтър.</td></tr>}
                  {data.my_row && (
                    <>
                      <tr className="gap" aria-hidden="true"><td colSpan="5">...</td></tr>
                      <StudentRow row={data.my_row} period={data.period} />
                    </>
                  )}
                </tbody>
              </Table>
              <p className="muted small">Показани са {data.students.length} от {data.total_students} ученици.
                {data.period === "all" && " Стрелките показват с колко места се е качил или паднал всеки от началото на седмицата."}</p>
            </section>

            <div className="columns section">
              <section className="panel">
                <h2>Гилдии</h2>
                <p className="muted small">XP на всеки ученик се брои само за основната му гилдия.</p>
                <Table stack={false}>
                  <thead><tr><th>#</th><th>Гилдия</th><th className="num">XP</th><th className="num">Членове</th></tr></thead>
                  <tbody>
                    {data.guilds.map((row) => (
                      <tr key={row.name} className={`${row.rank === 1 && row.xp ? "top-1" : ""}${row.name === data.my_guild ? " me" : ""}`}>
                        <td className="rank">{row.rank}</td>
                        <td><GuildChip guild={{ id: row.guild_id, icon: row.icon, name: row.name }} /></td>
                        <td className="num">{row.xp}</td><td className="num">{row.members}</td>
                      </tr>
                    ))}
                  </tbody>
                </Table>
              </section>
              <section className="panel">
                <h2>Класове</h2>
                <Table stack={false}>
                  <thead><tr><th>#</th><th>Клас</th><th className="num">XP</th><th className="num">Средно на ученик</th></tr></thead>
                  <tbody>
                    {data.classes.map((row) => (
                      <tr key={row.name} className={row.rank === 1 && row.xp ? "top-1" : ""}>
                        <td className="rank">{row.rank}</td><td>{row.name}</td>
                        <td className="num">{row.xp}</td><td className="num">{row.average}</td>
                      </tr>
                    ))}
                    {!data.classes.length && <tr><td colSpan="4" className="muted">Още няма класове с ученици.</td></tr>}
                  </tbody>
                </Table>
              </section>
            </div>
          </>
        );
      }}
    </Page>
  );
}
