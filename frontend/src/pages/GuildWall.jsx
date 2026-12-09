/*
 * Стената на гилдията: потвърдените мисии, които учениците сами са избрали да покажат.
 * Съгилдийците реагират, а ръководителите и учителите могат да скрият публикация с причина
 * (backend/missions/wall.py). Учениците се виждат само с псевдоними.
 */
import { Link, useParams } from "react-router-dom";
import { api, app } from "../api";
import { dayTime } from "../format";
import { useAction, useData, useTitle } from "../hooks";
import Avatar from "../components/Avatar";
import Icon from "../components/Icon";
import { Files, Linkify, ReasonForm } from "../components/parts";
import { Empty, Page, PageHead } from "../components/ui";

const REACTION_ICONS = { bravo: "star", fire: "flame", idea: "sparkle" };

function Post({ post, canReact, canModerate, run }) {
  const react = (kind) => run(() => api.post(app(`wall/${post.id}/react/`), { kind }), { quiet: true });
  return (
    <article className="tile wall-post">
      <header className="wall-head">
        <Avatar avatar={post.student.avatar} size={40} />
        <div>
          <strong>{post.student.nickname}</strong>{post.team.length > 0 && <span className="muted"> с {post.team.join(", ")}</span>}
          <p className="muted small">изпълни <Link to={`/missions/${post.mission.id}/`}>„{post.mission.title}“</Link>, {dayTime(post.at)}</p>
        </div>
        <span className="xp-pill">+{post.mission.xp} XP</span>
      </header>
      {post.evidence && <p className="evidence"><Linkify text={post.evidence} /></p>}
      <Files files={post.files} />
      <footer className="wall-foot">
        <div className="wall-reactions" role="group" aria-label="Реакции">
          {post.reactions.map((reaction) => (
            <button key={reaction.kind} type="button" aria-pressed={reaction.mine} disabled={!canReact || post.is_mine}
              onClick={() => react(reaction.kind)} aria-label={`${reaction.label}: ${reaction.count}`} title={reaction.label}>
              <Icon name={REACTION_ICONS[reaction.kind]} size={16} />{reaction.label}
              {reaction.count > 0 && <b>{reaction.count}</b>}
            </button>
          ))}
        </div>
        {post.is_mine && (
          <button type="button" className="link-button" onClick={() => run(() => api.post(app(`wall/${post.id}/remove/`)))}>
            Махни от стената</button>
        )}
        {canModerate && !post.is_mine && (
          <ReasonForm label="Скрий" placeholder="Защо? Ученикът ще го види"
            onSubmit={(reason) => run(() => api.post(app(`wall/${post.id}/hide/`), { reason }))} />
        )}
      </footer>
    </article>
  );
}

export default function GuildWall() {
  const { id } = useParams();
  const state = useData(app(`guilds/${id}/wall/`));
  const { run } = useAction(state.reload);
  useTitle(state.data ? `Стена: ${state.data.guild.name}` : "Стена");
  return (
    <Page state={state}>
      {(data) => (
        <div className={`guild-${data.guild.id}`}>
          <PageHead title={`Стена: ${data.guild.name}`} back={{ to: "/guilds/", label: "Гилдии" }}
            text="Изпълнените мисии, които съгилдийците ти сами са решили да покажат." />
          {data.posts.length ? (
            <div className="wall">
              {data.posts.map((post) => (
                <Post key={post.id} post={post} canReact={data.can_react} canModerate={data.can_moderate} run={run} />
              ))}
            </div>
          ) : (
            <Empty title="Стената е празна">
              <p>Когато заявяваш мисия на гилдията, отбележи „Покажи на стената“. След потвърждение тя ще е тук.</p>
            </Empty>
          )}
        </div>
      )}
    </Page>
  );
}
