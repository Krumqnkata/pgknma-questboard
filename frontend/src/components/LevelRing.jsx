/* Кръгче за нивото: пълни се до следващото ниво (при отваряне на страницата се пълни плавно). */
export default function LevelRing({ level, percent, size = 128 }) {
  const radius = 44;
  const length = 2 * Math.PI * radius;
  return (
    <div className="ring" style={{ width: size, height: size }} role="progressbar" aria-valuenow={percent}
      aria-valuemin="0" aria-valuemax="100" aria-label="Напредък до следващото ниво">
      <svg viewBox="0 0 100 100" aria-hidden="true">
        <circle cx="50" cy="50" r={radius} className="ring-track" />
        <circle cx="50" cy="50" r={radius} className="ring-fill"
          style={{ strokeDasharray: length, "--offset": length * (1 - percent / 100), "--full": length }} />
      </svg>
      <span className="ring-text"><small>ниво</small><b>{level}</b></span>
    </div>
  );
}
