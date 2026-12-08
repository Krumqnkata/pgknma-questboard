"""Новини, събития и песни от блога на училището (web/blog.py). Блогът е подменен: тестовете не излизат в интернет."""
from datetime import timedelta
from unittest.mock import patch

import httpx
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from accounts.testing import app
from economy.models import GameSettings

NOW = timezone.now()

POSTS = [
    {"id": 2, "title": "Сребро на футбол", "hook": "Финалът беше 1:2.", "category_name": "СПОРТ",
     "banner": "/files/posts/2/banner.jpg", "published": True, "allowed": True,
     "published_at": (NOW - timedelta(days=1)).isoformat(), "author_username": "nyakoy"},
    {"id": 1, "title": "По-стара новина", "hook": "", "ai_summary": "Кратко резюме.", "category_name": "Общи",
     "banner": "javascript:alert(1)", "published": True, "allowed": True, "published_at": (NOW - timedelta(days=9)).isoformat()},
    {"id": 3, "title": "Чернова", "published": False, "published_at": NOW.isoformat()},
    {"id": 4, "title": "Още не е одобрена", "published": True, "allowed": False, "published_at": NOW.isoformat()},
    {"id": 5, "title": "Насрочена за утре", "published": True, "allowed": True,
     "published_at": (NOW + timedelta(days=1)).isoformat()},
]
EVENTS = [
    {"id": 1, "title": "Минало събитие", "category": "Academic", "published": True,
     "start_datetime": (NOW - timedelta(days=5)).isoformat(), "end_datetime": (NOW - timedelta(days=4)).isoformat()},
    {"id": 2, "title": "Коледна ваканция", "category": "Holiday", "location": "Цялата страна", "published": True,
     "start_datetime": (NOW + timedelta(days=10)).isoformat(), "end_datetime": (NOW + timedelta(days=20)).isoformat()},
    {"id": 3, "title": "Ден на програмиста", "category": "Academic", "location": "Училище", "published": True,
     "start_datetime": (NOW + timedelta(days=2)).isoformat(), "end_datetime": (NOW + timedelta(days=2)).isoformat()},
]
SONGS = [
    {"id": 1, "title": "Тиха песен", "slot": "morning", "votes": 1, "link": "https://youtu.be/a", "status": "approved",
     "user_username": "ученик1"},
    {"id": 2, "title": "Хит", "slot": "startClass", "votes": 7, "link": "https://youtu.be/b", "status": "approved",
     "user_username": "ученик2"},
]


def fake_get(url, **kwargs):
    """Отговаря като API-то на блога според адреса."""
    data = {"posts": POSTS, "events": EVENTS, "approved-songs": SONGS}
    part = url.rstrip("/").rsplit("/", 1)[-1]
    return httpx.Response(200, json=data[part], request=httpx.Request("GET", url))


class BlogTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def board(self):
        with patch("web.blog.httpx.get", side_effect=fake_get) as get:
            data = self.client.get(app("blog/")).json()
        return data, get

    def test_news_events_and_songs(self):
        data, get = self.board()
        self.assertEqual(data["url"], "https://pgknma.space/")
        self.assertEqual([post["title"] for post in data["posts"]], ["Сребро на футбол", "По-стара новина"])
        first = data["posts"][0]
        self.assertEqual(first["category"], "Спорт")  # без главните букви от блога
        self.assertEqual(first["image"], "https://pgknma.space/files/posts/2/banner.jpg")
        self.assertEqual(first["url"], "https://pgknma.space/post/2")
        self.assertEqual(data["posts"][1]["text"], "Кратко резюме.")
        self.assertIsNone(data["posts"][1]["image"])  # само http и https
        self.assertEqual([event["title"] for event in data["events"]], ["Ден на програмиста", "Коледна ваканция"])
        self.assertEqual(data["events"][1]["kind_label"], "Празник или почивка")
        self.assertEqual([song["title"] for song in data["songs"]], ["Хит", "Тиха песен"])
        self.assertEqual(data["songs"][0]["slot"], "Начало на час")
        self.assertEqual(get.call_args_list[0].args[0], "https://pgknma.space/api/posts/")

    def test_usernames_from_the_blog_are_not_passed_on(self):
        with patch("web.blog.httpx.get", side_effect=fake_get):
            response = self.client.get(app("blog/"))
        for name in ("nyakoy", "ученик1", "ученик2"):
            self.assertNotContains(response, name)

    def test_answers_are_kept_for_a_while(self):
        _, get = self.board()
        _, again = self.board()
        self.assertEqual(get.call_count, 3)
        self.assertEqual(again.call_count, 0)  # от паметта, блогът не се пита пак

    def test_address_and_parts_come_from_the_admin(self):
        rules = GameSettings.load()
        rules.blog_url, rules.blog_news, rules.blog_songs = "https://blog.example.bg", 1, False
        rules.save()
        data, get = self.board()
        self.assertEqual(data["url"], "https://blog.example.bg/")
        self.assertEqual(len(data["posts"]), 1)
        self.assertEqual(data["songs"], [])
        self.assertEqual(get.call_args_list[0].args[0], "https://blog.example.bg/api/posts/")

    def test_internal_address_for_a_blog_on_the_same_server(self):
        """Cloudflare спира заявките от сървъра: четем от блога направо, а връзките остават публични."""
        rules = GameSettings.load()
        rules.blog_api_url = "http://127.0.0.1:8000"
        rules.save()
        data, get = self.board()
        first = get.call_args_list[0]
        self.assertEqual(first.args[0], "http://127.0.0.1:8000/api/posts/")
        self.assertEqual(first.kwargs["headers"]["Host"], "pgknma.space")
        self.assertEqual(data["posts"][0]["url"], "https://pgknma.space/post/2")
        self.assertTrue(data["posts"][0]["image"].startswith("https://pgknma.space/"))

    def test_empty_address_turns_it_off(self):
        rules = GameSettings.load()
        rules.blog_url = ""
        rules.save()
        data, get = self.board()
        self.assertEqual(data, {"message": "", "url": None, "posts": [], "events": [], "songs": []})
        get.assert_not_called()

    def test_blog_that_does_not_answer(self):
        with self.assertLogs("questboard.blog", "WARNING"), \
                patch("web.blog.httpx.get", side_effect=httpx.ConnectError("няма връзка")):
            data = self.client.get(app("blog/")).json()
        self.assertEqual((data["posts"], data["events"], data["songs"]), ([], [], []))

    def test_strange_answer_is_ignored(self):
        def broken(url, **kwargs):
            return httpx.Response(200, json={"results": ["не е обект", {"title": None}]}, request=httpx.Request("GET", url))

        with patch("web.blog.httpx.get", side_effect=broken):
            data = self.client.get(app("blog/")).json()
        self.assertEqual(data["posts"], [])
