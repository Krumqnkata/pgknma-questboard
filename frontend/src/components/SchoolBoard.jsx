/*
 * „От блога на училището“: новини, предстоящи събития и песни за звънеца.
 * Данните идват от нашия сървър (/api/app/blog/), който ги взима от API-то на блога
 * (backend/web/blog.py). Адресът на блога се сменя от администрацията.
 * Ако блогът не отговори или е изключен, този раздел просто не се показва.
 *
 *   <SchoolBoard />                   : всичко
 *   <SchoolBoard parts={["events"]} />: само събитията (напр. за учителя)
 */
import { app } from "../api";
import { day } from "../format";
import { useData } from "../hooks";
import Icon from "./Icon";

function sameDay(a, b) {
  return day(a) === day(b);
}

function Posts({ posts, url }) {
  return (
    <div>
      <div className="section-head">
        <h2>Новини от училището</h2>
        <a href={url} target="_blank" rel="noopener noreferrer">Към блога</a>
      </div>
      <div className="news">
        {posts.map((post) => (
          <a key={post.id} className="news-item" href={post.url} target="_blank" rel="noopener noreferrer">
            {post.image && <img src={post.image} alt="" loading="lazy" referrerPolicy="no-referrer" />}
            <div className="news-body">
              <span className="news-meta">{[post.category, day(post.published_at)].filter(Boolean).join(", ")}</span>
              <h3>{post.title}</h3>
              {post.text && <p className="news-hook">{post.text}</p>}
            </div>
          </a>
        ))}
      </div>
    </div>
  );
}

function Events({ events }) {
  return (
    <section className="panel">
      <h2>Предстои</h2>
      <ol className="events">
        {events.map((event) => (
          <li key={event.id} className={`event event-${event.kind.toLowerCase()}`}>
            <span className="event-date">
              {day(event.start)}{!sameDay(event.start, event.end) && <small>до {day(event.end)}</small>}
            </span>
            <span>
              <strong>{event.title}</strong>
              <span className="muted small">{event.kind_label}{event.place && `, ${event.place}`}</span>
            </span>
          </li>
        ))}
      </ol>
    </section>
  );
}

function Songs({ songs, url }) {
  return (
    <section className="panel">
      <h2>Песни за звънеца</h2>
      <p className="muted small">Одобрени в блога. Гласува се там.</p>
      <ol className="songs">
        {songs.map((song) => (
          <li key={song.id}>
            <Icon name="bell" size={18} />
            <span>
              {song.url ? <a href={song.url} target="_blank" rel="noopener noreferrer">{song.title}</a> : <strong>{song.title}</strong>}
              <span className="muted small">{song.slot}</span>
            </span>
            <span className="song-votes" title="гласове">{song.votes}</span>
          </li>
        ))}
      </ol>
      <a className="small" href={url} target="_blank" rel="noopener noreferrer">Предложи песен в блога</a>
    </section>
  );
}

export default function SchoolBoard({ parts = ["posts", "events", "songs"] }) {
  const { data } = useData(app("blog/"));
  if (!data?.url) return null;
  const posts = parts.includes("posts") ? data.posts : [];
  const events = parts.includes("events") ? data.events : [];
  const songs = parts.includes("songs") ? data.songs : [];
  if (!posts.length && !events.length && !songs.length) return null;

  return (
    <section className="section school-board" aria-label="От блога на училището">
      {posts.length > 0 && <Posts posts={posts} url={data.url} />}
      {(events.length > 0 || songs.length > 0) && (
        <div className={`columns${posts.length ? " section" : ""}`}>
          {events.length > 0 && <Events events={events} />}
          {songs.length > 0 && <Songs songs={songs} url={data.url} />}
        </div>
      )}
    </section>
  );
}
