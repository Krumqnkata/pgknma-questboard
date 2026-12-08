"""
Новини, събития и песни за звънеца от блога на училището (например https://pgknma.space).

Адресът на блога се сменя от администрацията: „Настройки на играта“ → „Блог на училището“.
Django (не браузърът) пита API-то на блога, взима само нужните полета и ги пази
10 минути в паметта. Така сайтът не чака блога при всяко отваряне, а ако блогът
не отговори, просто няма новини: останалата част от Questboard работи.

Взимаме само общи данни. Потребителските имена от блога (авторите на песните,
класациите и анкетите) не се взимат.

Вътрешен адрес (по желание): ако блогът е на същия сървър и Cloudflare спира
заявките от сървъра, Django чете от вътрешния адрес (напр. http://127.0.0.1:8000/)
и казва на блога кой домейн иска (заглавката Host). Връзките и снимките в сайта
остават с публичния адрес на блога.
"""
import logging
from datetime import datetime
from urllib.parse import urljoin, urlsplit

import httpx
from django.core.cache import cache
from django.utils import timezone
from django.utils.dateparse import parse_datetime

logger = logging.getLogger("questboard.blog")

# Секунди: до 4 за свързване, до 12 за самия отговор (публикациите са около 1 MB).
# Страницата не чака: браузърът взима новините с отделна заявка, а после са в паметта.
TIMEOUT = httpx.Timeout(12, connect=4)
KEEP = 10 * 60       # колко секунди пазим отговора
KEEP_FAILED = 60     # след грешка пробваме пак след минута, а не при всяко отваряне

PATHS = {"posts": "api/posts/", "events": "api/events/", "songs": "api/approved-songs/"}

EVENT_KINDS = {"Holiday": "Празник или почивка", "Academic": "Училище", "Community": "Общност"}
SONG_SLOTS = {"morning": "Сутрин", "startClass": "Начало на час", "endClass": "Край на час",
              "beforeLunch": "Преди обяд", "special": "Специален повод"}


def _absolute(base, value):
    """Пълен адрес (снимка, връзка). Приемаме само http и https: без javascript: и подобни."""
    if not value or not isinstance(value, str):
        return None
    url = urljoin(base, value)
    return url if urlsplit(url).scheme in ("http", "https") else None


def _when(value):
    moment = parse_datetime(value) if isinstance(value, str) else None
    if moment and timezone.is_naive(moment):
        moment = timezone.make_aware(moment)
    return moment


def _download(base, part, read_from=None):
    """Списъкът от API-то на блога. При грешка: празен списък и запис в журнала."""
    url = urljoin(read_from or base, PATHS[part])
    headers = {"Accept": "application/json", "User-Agent": "Questboard"}
    if read_from:
        headers["Host"] = urlsplit(base).netloc  # блогът на същия сървър: казваме кой домейн искаме
    try:
        response = httpx.get(url, timeout=TIMEOUT, follow_redirects=True, headers=headers)
        response.raise_for_status()
        data = response.json()
    except (httpx.HTTPError, ValueError) as error:
        logger.warning("Блогът не отговори (%s): %s", url, error)
        return None
    if isinstance(data, dict):  # API със страници: {"results": [...]}
        data = data.get("results", [])
    return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []


def _cached(base, part, convert, read_from=None):
    """Взима част от блога (новини, събития, песни) от паметта или от блога."""
    key = f"blog:{part}:{base}:{read_from or ''}"
    items = cache.get(key)
    if items is None:
        raw = _download(base, part, read_from)
        items = [] if raw is None else [item for item in (convert(base, entry) for entry in raw) if item]
        cache.set(key, items, KEEP_FAILED if raw is None else KEEP)
    return items


# ---------- Превръщане в наш вид ----------

def _post(base, entry):
    if entry.get("published") is False or entry.get("allowed") is False or not entry.get("title"):
        return None
    published = _when(entry.get("published_at") or entry.get("created_at"))
    if published and published > timezone.now():  # насрочена за по-късно
        return None
    category = str(entry.get("category_name") or "")
    hook = entry.get("hook") or entry.get("ai_summary") or ""
    return {
        "id": entry.get("id"),
        "title": str(entry["title"])[:200],
        "text": str(hook)[:300],
        # Категориите в блога са с главни букви („СПОРТ“); показваме ги като „Спорт“.
        "category": category[:1].upper() + category[1:].lower(),
        "image": _absolute(base, entry.get("banner")),
        "url": _absolute(base, entry.get("url") or f"/post/{entry.get('id')}"),
        "published_at": published.isoformat() if published else None,
    }


def _event(base, entry):
    if entry.get("published") is False or not entry.get("title"):
        return None
    start, end = _when(entry.get("start_datetime")), _when(entry.get("end_datetime"))
    if start is None:
        return None
    return {
        "id": entry.get("id"),
        "title": str(entry["title"])[:200],
        "text": str(entry.get("description") or "")[:300],
        "kind": entry.get("category") or "",
        "kind_label": EVENT_KINDS.get(entry.get("category"), "Събитие"),
        "place": str(entry.get("location") or "")[:120],
        "start": start.isoformat(),
        "end": (end or start).isoformat(),
    }


def _song(base, entry):
    if entry.get("status") not in (None, "approved") or not entry.get("title"):
        return None
    return {
        "id": entry.get("id"),
        "title": str(entry["title"])[:150],
        "slot": SONG_SLOTS.get(entry.get("slot"), "Звънец"),
        "votes": int(entry.get("votes") or 0),
        "url": _absolute(base, entry.get("link")),
    }


# ---------- За API-то ----------

def news(base, limit, read_from=None):
    posts = _cached(base, "posts", _post, read_from)
    return sorted(posts, key=lambda post: post["published_at"] or "", reverse=True)[:limit]


def upcoming_events(base, limit=4, now=None, read_from=None):
    """Събитията, които още не са свършили, най-близките първи."""
    now = now or timezone.now()
    events = [event for event in _cached(base, "events", _event, read_from)
              if datetime.fromisoformat(event["end"]) >= now]
    return sorted(events, key=lambda event: event["start"])[:limit]


def bell_songs(base, limit=5, read_from=None):
    """Песните за звънеца с най-много гласове."""
    return sorted(_cached(base, "songs", _song, read_from), key=lambda song: -song["votes"])[:limit]


def _folder(address):
    """Адресът винаги завършва с „/“, за да се добавят правилно api/posts/ и т.н."""
    address = (address or "").strip()
    return address if not address or address.endswith("/") else address + "/"


def school_board(rules):
    """Всичко от блога според „Настройки на играта“. Празен адрес: празен отговор."""
    base = _folder(rules.blog_url)
    if not base:
        return {"url": None, "posts": [], "events": [], "songs": []}
    read_from = _folder(rules.blog_api_url) or None
    return {
        "url": base,
        "posts": news(base, rules.blog_news, read_from) if rules.blog_news else [],
        "events": upcoming_events(base, read_from=read_from) if rules.blog_events else [],
        "songs": bell_songs(base, read_from=read_from) if rules.blog_songs else [],
    }
