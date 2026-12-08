"""
Текстът на страниците „Условия“ и „Поверителност“ от администрацията → части за показване.

Форматът е прост (web/models.py → PAGE_FORMAT_HELP): празен ред започва нов абзац,
„## “ е заглавие, а „- “ е точка от списък. Връщаме списък от части
({"type": "h2" | "p" | "ul", ...}), а браузърът ги показва като обикновен текст.
Затова в текста не може да се вмъкне HTML или скрипт.
„[училище]“ и „[имейл]“ се заменят с данните от „Настройки на играта“.
"""


def page_blocks(text, school=None):
    school = school or {}
    replacements = {
        "[училище]": school.get("name") or "училището",
        "[имейл]": school.get("email") or "администратора на платформата",
    }
    blocks, paragraph, items = [], [], []

    def flush():
        if paragraph:
            blocks.append({"type": "p", "text": " ".join(paragraph)})
            paragraph.clear()
        if items:
            blocks.append({"type": "ul", "items": list(items)})
            items.clear()

    for raw in (text or "").splitlines():
        line = raw.strip()
        for placeholder, value in replacements.items():
            line = line.replace(placeholder, value)
        if not line:
            flush()
        elif line.startswith("## "):
            flush()
            # Съобщението за бисквитките води направо до този раздел (/privacy/#cookies).
            blocks.append({"type": "h2", "text": line[3:], "id": "cookies" if line[3:].startswith("Бисквитки") else ""})
        elif line.startswith("- "):
            if paragraph:
                flush()
            items.append(line[2:])
        else:
            if items:
                flush()
            paragraph.append(line)
    flush()
    return blocks
