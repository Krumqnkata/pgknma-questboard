/*
 * Цветовете на гилдиите, сменени от администратора.
 *
 * Сървърът праща само сменените (session.guild_colors), вече сметнати за светлия
 * и тъмния вид. Тук те стават CSS променливи (--helpers, --helpers-bg...), които
 * заместват тези от styles/tokens.css. Всичко останало в сайта ползва същите
 * променливи, затова се оцветява само.
 */
const HEX = /^#[0-9a-f]{6}$/i;
const CODE = /^[a-z]+$/;

function variables(code, shade) {
  return `--${code}: ${shade.ink}; --${code}-bg: ${shade.bg};`;
}

export function paintGuildColors(colors) {
  const light = [];
  const dark = [];
  for (const [code, shades] of Object.entries(colors || {})) {
    const valid = CODE.test(code) &&
      [shades?.light?.ink, shades?.light?.bg, shades?.dark?.ink, shades?.dark?.bg].every((color) => HEX.test(color || ""));
    if (!valid) continue;
    light.push(variables(code, shades.light));
    dark.push(variables(code, shades.dark));
  }

  let style = document.getElementById("guild-colors");
  if (!light.length) {
    style?.remove();
    return;
  }
  if (!style) {
    style = document.createElement("style");
    style.id = "guild-colors";
    document.head.append(style); // след tokens.css, затова печели при еднаква тежест на правилата
  }
  style.textContent = `:root { ${light.join(" ")} }\n:root[data-theme="dark"] { ${dark.join(" ")} }`;
}
