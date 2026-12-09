/*
 * Профилът: данните на човека, смяна на паролата, а за ученика и как изглежда
 * в класацията (аватар, титла, рамка), смяна на псевдонима и получените значки.
 */
import { useState } from "react";
import { Link } from "react-router-dom";
import { api, app } from "../api";
import { day } from "../format";
import { useAction, useData, useTitle } from "../hooks";
import { Who } from "../components/Avatar";
import { Badges } from "../components/parts";
import { GuildChip, Page, PageHead } from "../components/ui";
import { useSession } from "../session";

function Look({ data, reload }) {
  const { run, busy } = useAction(reload);
  const look = (body) => run(() => api.post(app("profile/look/"), body));
  return (
    <section className="panel section" aria-labelledby="look-title">
      <h2 id="look-title">Как изглеждаш в класацията</h2>
      <div className="look">
        <Who student={data.card} size={64} />
        <button type="button" className="btn btn-outline btn-small" disabled={busy} onClick={() => look({ action: "avatar" })}>
          Нова шарка на аватара</button>
      </div>
      {data.titles.length || data.frames.length ? (
        <div className="look-choices">
          {data.titles.length > 0 && (
            <div className="field">
              <label htmlFor="title">Титла</label>
              <select id="title" value={data.title_id || ""} disabled={busy}
                onChange={(e) => look({ action: "title", id: e.target.value })}>
                <option value="">Без титла</option>
                {data.titles.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
              </select>
            </div>
          )}
          {data.frames.length > 0 && (
            <div className="field">
              <label htmlFor="frame">Рамка на аватара</label>
              <select id="frame" value={data.frame_id || ""} disabled={busy}
                onChange={(e) => look({ action: "frame", id: e.target.value })}>
                <option value="">Без рамка</option>
                {data.frames.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
              </select>
            </div>
          )}
        </div>
      ) : <p className="muted small">Титли и рамки за аватара се купуват с монети в <Link to="/shop/">магазина</Link>.</p>}
    </section>
  );
}

function Nickname({ data, reload }) {
  const [nickname, setNickname] = useState(data.nickname);
  const { run, busy } = useAction(reload);
  return (
    <section className="panel section" aria-labelledby="nickname-title">
      <h2 id="nickname-title">Смяна на псевдонима</h2>
      <p className="muted small">В класациите другите виждат само псевдонима ти. Той трябва да е от 3 до 20 знака (букви, цифри,
        интервал, „-“ и „_“), да не е зает и да не съдържа истинското ти име.
        {data.nickname_change_days > 0 && ` Можеш да го сменяш веднъж на ${data.nickname_change_days} дни.`}</p>
      {data.next_nickname_change ? (
        <p className="note">Следващата смяна е възможна от {day(data.next_nickname_change)}.</p>
      ) : (
        <form className="inline-form" onSubmit={(e) => { e.preventDefault(); run(() => api.post(app("profile/nickname/"), { nickname })); }}>
          <div className="field">
            <label htmlFor="nickname">Нов псевдоним</label>
            <input id="nickname" value={nickname} maxLength={20} onChange={(e) => setNickname(e.target.value)} />
          </div>
          <button type="submit" className="btn" disabled={busy || nickname === data.nickname}>Смени псевдонима</button>
        </form>
      )}
    </section>
  );
}

export default function Profile() {
  const { user } = useSession();
  useTitle("Профил");
  const state = useData(app("profile/"));
  return (
    <Page state={state}>
      {(data) => (
        <div className="narrow">
          <PageHead title={data.nickname || data.name || data.email} text={data.role_label}>
            {user?.role === "student" && <Link className="btn" to="/portfolio/">Моите постижения</Link>}
          </PageHead>
          <section className="panel">
            <dl className="facts">
              <dt>Име</dt><dd>{data.name || "няма"}</dd>
              <dt>Имейл</dt><dd>{data.email}</dd>
              {data.nickname !== undefined && (
                <>
                  <dt>Клас</dt><dd>{data.school_class}</dd>
                  <dt>Гилдии</dt>
                  <dd className="tags">{data.guilds.map((guild) => <GuildChip key={guild.id} guild={guild} />)}
                    <Link className="small" to="/guilds/">{data.guilds.length ? "Управление" : "Избери гилдия"}</Link></dd>
                </>
              )}
              {data.led_guilds?.length > 0 && (
                <><dt>Отговаря за</dt><dd className="tags">{data.led_guilds.map((guild) => <GuildChip key={guild.id} guild={guild} />)}</dd></>
              )}
            </dl>
            <Link className="btn btn-outline btn-small" to="/password/">Смени паролата</Link>
          </section>
          {data.nickname !== undefined && (
            <>
              <Look data={data} reload={state.reload} />
              <Nickname data={data} reload={state.reload} />
              {data.badges.length > 0 && (
                <section className="section"><h2>Значки</h2><Badges badges={data.badges} /></section>
              )}
            </>
          )}
        </div>
      )}
    </Page>
  );
}
