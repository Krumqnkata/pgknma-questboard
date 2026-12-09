/*
 * Аватарът на ученика: шарка 5×5, огледална отляво надясно (като иконите в GitHub).
 * Кои квадратчета са запълнени, решава сървърът (backend/web/avatars.py), тук само се рисува.
 * Цветът е на основната гилдия (avatar.guild е номерът ѝ), а рамката (ако е купена) е CSS клас.
 */
export default function Avatar({ avatar, size = 40, frame }) {
  if (!avatar) return null;
  const style = frame ?? avatar.frame;
  const classes = ["avatar"];
  if (avatar.guild) classes.push(`guild-${avatar.guild}`);
  if (style) classes.push(`frame-${style}`);
  return (
    <span className={classes.join(" ")} style={{ "--avatar-size": `${size}px` }} aria-hidden="true">
      <svg viewBox="0 0 7 7" fill="currentColor">
        {avatar.cells.map(([x, y]) => (
          <rect key={`${x}-${y}`} x={x + 1} y={y + 1} width="1" height="1" rx="0.18" />
        ))}
      </svg>
    </span>
  );
}

/** Ученик с аватар, псевдоним и титла, както го виждат другите. */
export function Who({ student, size = 32, me = false }) {
  return (
    <span className="who">
      <Avatar avatar={student.avatar} size={size} />
      <span className="who-text">
        <strong>{student.nickname || student.name}</strong>
        {me && <span className="muted small"> (ти)</span>}
        {student.title && <span className="player-title">{student.title}</span>}
      </span>
    </span>
  );
}
