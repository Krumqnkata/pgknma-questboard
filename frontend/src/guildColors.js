/*
 * Цветовете на гилдиите от администрацията.
 *
 * Сървърът праща за всяка гилдия (session.guild_styles) или името на подбраните
 * на ръка цветове от styles/tokens.css ({id: 1, tuned: "helpers"}), или вече
 * сметнатите оттенъци за светлия и тъмния вид. Тук те стават CSS правила:
 *   .guild-<номер>                 --g и --g-bg за картите, чиповете и аватарите
 *   :root[data-accent="guild-<номер>"]  --accent за целия сайт на ученика от гилдията
 * Цветът е по гилдия, а не по икона, затова две гилдии с една икона се различават.
 */
const HEX = /^#[0-9a-f]{6}$/i;
const NAME = /^[a-z]+$/;

function rulesFor(style) {
  const name = `guild-${style.id}`;
  const accent = `:root[data-accent="${name}"]`;
  if (NAME.test(style.tuned || "")) {
    const tuned = style.tuned;
    return [
      `.${name} { --g: var(--${tuned}); --g-bg: var(--${tuned}-bg); }`,
      `${accent} { --accent: var(--${tuned}); --accent-bg: var(--${tuned}-bg); }`,
    ];
  }
  const { light, dark } = style;
  if (![light?.ink, light?.bg, dark?.ink, dark?.bg].every((color) => HEX.test(color || ""))) return [];
  return [
    `.${name} { --g: ${light.ink}; --g-bg: ${light.bg}; }`,
    `:root[data-theme="dark"] .${name} { --g: ${dark.ink}; --g-bg: ${dark.bg}; }`,
    `${accent} { --accent: ${light.ink}; --accent-bg: ${light.bg}; }`,
    `:root[data-theme="dark"]${accent.slice(5)} { --accent: ${dark.ink}; --accent-bg: ${dark.bg}; }`,
  ];
}

export function paintGuildColors(styles) {
  const rules = (styles || []).filter((style) => Number.isInteger(style?.id)).flatMap(rulesFor);
  let element = document.getElementById("guild-colors");
  if (!element) {
    element = document.createElement("style");
    element.id = "guild-colors";
    document.head.append(element); // след tokens.css, затова печели при еднаква тежест на правилата
  }
  element.textContent = rules.join("\n");
}
