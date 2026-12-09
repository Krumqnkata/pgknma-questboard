"""Тестове за нещата, които правят платформата по-привлекателна за учениците."""
import json
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from accounts.testing import AppClientMixin, app, make_mission, make_student, make_teacher
from api.app.common import avatar
from badges.models import StudentBadge
from economy.models import CoinTransaction, GameSettings, Privilege
from economy.services import approve_claim, buy_privilege, streak_weeks, unused_purchases, wear
from missions.models import Claim
from missions.services import GameRuleError, submit_claim

from .avatars import cells_for


def give_coins(student, amount):
    CoinTransaction.objects.create(student=student, amount=amount, kind=CoinTransaction.Kind.EARNED, reason="тест")


def complete(teacher, student, xp=20, title="Мисия"):
    return approve_claim(submit_claim(student, make_mission(teacher, title=title, xp=xp), "Готово, ето доказателството."),
                         teacher)


class AvatarTests(AppClientMixin, TestCase):
    def setUp(self):
        self.student = make_student()

    def test_same_user_same_pattern_and_never_empty(self):
        self.assertEqual(cells_for(self.student), cells_for(self.student))
        self.assertGreaterEqual(len(cells_for(self.student)), 5)

    def test_new_pattern_with_new_seed(self):
        before = cells_for(self.student)
        patterns = set()
        for seed in range(1, 6):
            self.student.avatar_seed = seed
            patterns.add(tuple(cells_for(self.student)))
        self.assertTrue(any(pattern != tuple(before) for pattern in patterns))

    def test_avatar_has_guild_color_and_frame(self):
        data = avatar(self.student, "gold")
        self.assertEqual(data["guild"], self.student.guild_id)
        self.assertEqual(data["frame"], "gold")
        self.assertEqual(data["cells"], cells_for(self.student))

    def test_profile_button_changes_pattern(self):
        self.as_user(self.student)
        self.post_ok("profile/look/", {"action": "avatar"})
        self.student.refresh_from_db()
        self.assertEqual(self.student.avatar_seed, 1)


class GuildAccentTests(AppClientMixin, TestCase):
    """Цветът на сайта: на основната гилдия на ученика или на учителите (frontend/src/styles/tokens.css)."""

    def theme(self):
        user = self.get_ok("session/")["user"]
        return user["theme"] if user else ""

    def test_student_pages_use_guild_color(self):
        student = self.as_user(make_student(guild_name="Артисти"))
        self.assertEqual(self.theme(), f"guild-{student.guild_id}")

    def test_teachers_have_their_own_theme(self):
        self.as_user(make_teacher())
        self.assertEqual(self.theme(), "teacher")

    def test_student_without_a_guild_and_guests_have_no_theme(self):
        student = make_student()
        student.guild = None
        student.save()
        self.assertEqual(self.theme(), "")
        self.as_user(student)
        self.assertEqual(self.theme(), "")

    def test_hand_picked_colors_exist(self):
        """Цветовете, към които сочи accounts/colors.py → TUNED, и цветът на учителите."""
        from django.conf import settings

        from accounts.colors import TUNED

        css = (settings.BASE_DIR.parent / "frontend" / "src" / "styles" / "tokens.css").read_text(encoding="utf-8")
        self.assertIn('[data-accent="teacher"]', css)
        for name in [*TUNED.values(), "teacher"]:
            self.assertIn(f"--{name}:", css)      # наситеният цвят
            self.assertIn(f"--{name}-bg:", css)   # светлият фон


class CosmeticShopTests(AppClientMixin, TestCase):
    def setUp(self):
        self.student = make_student()
        give_coins(self.student, 20)
        self.title = Privilege.objects.get(code="title_legend")
        self.frame = Privilege.objects.get(code="frame_gold")
        # Отключването по ниво се проверява в test_teams_and_rewards.py
        Privilege.objects.update(min_level=1)
        self.title.refresh_from_db()
        self.frame.refresh_from_db()

    def test_buying_a_title_wears_it_and_needs_no_teacher(self):
        purchase = buy_privilege(self.student, self.title)
        self.assertIsNotNone(purchase.used_at)
        self.assertNotIn(purchase, unused_purchases(make_teacher()))
        self.student.refresh_from_db()
        self.assertEqual(self.student.shown_title, self.title)

    def test_cannot_buy_the_same_twice(self):
        buy_privilege(self.student, self.frame)
        with self.assertRaisesMessage(GameRuleError, "Вече имаш"):
            buy_privilege(self.student, self.frame)

    def test_can_wear_only_owned_items(self):
        with self.assertRaises(GameRuleError):
            wear(self.student, self.frame)
        buy_privilege(self.student, self.frame)
        wear(self.student, None, kind=Privilege.Kind.FRAME)  # сваля рамката
        self.student.refresh_from_db()
        self.assertIsNone(self.student.shown_frame)

    def test_profile_choices(self):
        buy_privilege(self.student, self.title)
        self.as_user(self.student)
        self.assertEqual(self.get_ok("profile/")["titles"], [{"id": self.title.pk, "name": self.title.name}])
        self.post_ok("profile/look/", {"action": "title", "id": ""})
        self.student.refresh_from_db()
        self.assertIsNone(self.student.shown_title)
        self.post_ok("profile/look/", {"action": "title", "id": self.title.pk})
        self.student.refresh_from_db()
        self.assertEqual(self.student.shown_title, self.title)

    def test_shop_page_sections(self):
        self.as_user(self.student)
        data = self.get_ok("shop/")
        frame = next(item for item in data["cosmetics"] if item["name"] == "Златна рамка")
        self.assertEqual(frame["frame"], "gold")  # за прегледа на рамката
        self.assertTrue(frame["unlocked"])

    def test_title_is_shown_in_leaderboard(self):
        buy_privilege(self.student, self.title)
        self.as_user(make_teacher())
        rows = self.get_ok("leaderboard/?period=all")["students"]
        self.assertEqual(rows[0]["title"], "Легенда")


class StreakTests(AppClientMixin, TestCase):
    def setUp(self):
        self.teacher, self.student = make_teacher(), make_student()

    def approve_weeks_ago(self, weeks):
        complete(self.teacher, self.student, title=f"Мисия {weeks}")
        Claim.objects.filter(pk=Claim.objects.latest("pk").pk).update(
            reviewed_at=timezone.now() - timedelta(weeks=weeks))

    def test_consecutive_weeks(self):
        self.assertEqual(streak_weeks(self.student), 0)
        for weeks in (0, 1, 2):
            self.approve_weeks_ago(weeks)
        self.assertEqual(streak_weeks(self.student), 3)

    def test_streak_survives_until_the_week_ends(self):
        for weeks in (1, 2):
            self.approve_weeks_ago(weeks)
        self.assertEqual(streak_weeks(self.student), 2)  # тази седмица още няма мисия

    def test_gap_breaks_the_streak(self):
        for weeks in (0, 2, 3):
            self.approve_weeks_ago(weeks)
        self.assertEqual(streak_weeks(self.student), 1)

    def test_streak_badge_and_home_chip(self):
        for weeks in (2, 1):
            self.approve_weeks_ago(weeks)
        complete(self.teacher, self.student, title="Тази седмица")  # третата седмица → значка
        self.assertTrue(StudentBadge.objects.filter(student=self.student, badge__name="Три седмици подред").exists())
        self.as_user(self.student)
        self.assertEqual(self.get_ok("home/")["stats"]["streak"], 3)


class WeeklyLeaderboardTests(AppClientMixin, TestCase):
    def setUp(self):
        self.teacher = make_teacher()
        self.old = make_student("star@example.com", nickname="Звезда")
        self.new = make_student("new@example.com", nickname="Новак")
        complete(self.teacher, self.old, xp=90, title="Стара")
        self.old.xp_transactions.update(created_at=timezone.now() - timedelta(weeks=3))
        complete(self.teacher, self.new, xp=30, title="Нова")

    def names(self, period):
        self.as_user(self.teacher)
        data = self.get_ok(f"leaderboard/?period={period}")
        return [row["name"] for row in data["students"]], data

    def test_week_counts_only_this_week(self):
        names, _ = self.names("week")
        self.assertEqual(names[0], "Новак")
        names, _ = self.names("all")
        self.assertEqual(names[0], "Звезда")

    def test_movement_since_the_start_of_the_week(self):
        complete(self.teacher, self.new, xp=90, title="Още една")  # Новак: 120 > 90
        _, data = self.names("all")
        rows = {row["name"]: row for row in data["students"]}
        self.assertEqual((rows["Новак"]["rank"], rows["Новак"]["movement"]), (1, 1))
        self.assertEqual(rows["Звезда"]["movement"], -1)

    def test_my_row_is_shown_even_outside_the_top_50(self):
        for number in range(50):
            student = make_student(f"s{number}@example.com", nickname=f"Ученик{number}")
            complete(self.teacher, student, xp=95, title=f"М{number}")
        self.as_user(make_student("me@example.com", nickname="Аз"))
        data = self.get_ok("leaderboard/?period=all")
        self.assertEqual(len(data["students"]), 10)
        self.assertEqual(data["my_row"]["name"], "Аз")
        self.assertTrue(data["my_row"]["is_me"])
        self.assertEqual(len(self.get_ok("leaderboard/?top=100")["students"]), 53)  # 50 + Звезда, Новак и Аз

    def test_api_period(self):
        self.client.force_login(self.teacher)
        data = self.client.get("/api/leaderboard/", {"period": "week"}).json()
        self.assertEqual(data["students"][0]["name"], "Новак")
        self.assertIn("movement", data["students"][0])


class MissionCardTests(AppClientMixin, TestCase):
    """Трудността и „остават N дни“ се изчисляват в браузъра (frontend/src/format.js); тук са данните за тях."""

    def test_cards_show_tags_and_how_many_did_it(self):
        teacher, student = make_teacher(), make_student()
        mission = make_mission(teacher, title="Скоро изтича", xp=90, days=1)
        other = make_student("drug@example.com", nickname="Друг")
        approve_claim(submit_claim(other, mission, "Готово, ето доказателството."), teacher)
        self.as_user(student)
        data = self.get_ok("missions/")
        card = data["missions"][0]
        self.assertEqual((card["xp"], data["max_xp"]), (90, 100))  # 90 от 100: трудна, златна карта
        self.assertEqual(card["done_count"], 1)
        self.assertIsNone(card["claim"])
        self.assertTrue(card["created_at"] and card["deadline"])


class CelebrationTests(AppClientMixin, TestCase):
    def test_level_up_is_celebrated_once(self):
        teacher, student = make_teacher(), make_student()
        complete(teacher, student, xp=100)  # ниво 2 и значка „Първа мисия“
        self.as_user(student)
        first = self.get_ok("home/")["celebrations"]
        self.assertTrue(any("Мина на ниво 2" in item["text"] for item in first))
        self.assertEqual(self.get_ok("home/")["celebrations"], [])


class AppTests(TestCase):
    def test_manifest(self):
        response = self.client.get(reverse("manifest"))
        self.assertEqual(response["Content-Type"], "application/manifest+json")
        data = json.loads(response.content)
        self.assertEqual(data["display"], "standalone")
        self.assertTrue(any(icon.get("purpose") == "maskable" for icon in data["icons"]))

    def test_service_worker_and_offline_page(self):
        response = self.client.get("/sw.js")
        self.assertEqual(response["Content-Type"], "application/javascript")
        self.assertContains(response, "/offline/")
        self.assertContains(self.client.get(reverse("offline")), "Няма връзка")

    def test_favicon_everywhere(self):
        self.assertRedirects(self.client.get("/favicon.ico"), "/static/icons/favicon.ico",
                             status_code=301, fetch_redirect_response=False)
        page = self.client.get(reverse("home"))  # страницата на уеб приложението (static/app/index.html)
        self.assertContains(page, "icons/favicon.svg")
        self.assertContains(page, "icons/favicon.ico")
        self.client.force_login(User.objects.create_superuser("a@example.com", "TaynaParola123"))
        self.assertContains(self.client.get("/admin/"), "icons/favicon.svg")

    def test_app_can_be_installed(self):
        self.client.force_login(make_student())
        self.assertContains(self.client.get(reverse("home")), 'rel="manifest"')


class LogoPreviewTests(TestCase):
    def test_logo_url_works_without_media_folder(self):
        rules = GameSettings.load()
        png = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15"
               b"\xc4\x89\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82")
        rules.school_logo = SimpleUploadedFile("logo-test.png", png, content_type="image/png")
        rules.save()
        try:
            self.assertTrue(rules.school_logo.url.startswith("/school-logo/?v="))
            self.client.force_login(User.objects.create_superuser("a@example.com", "TaynaParola123"))
            page = self.client.get(reverse("admin:economy_gamesettings_change", args=[1]))
            self.assertContains(page, "/school-logo/?v=")
            logo = self.client.get(rules.school_logo.url)
            self.assertEqual(logo.status_code, 200)
            logo.close()
        finally:
            rules.school_logo.delete(save=False)
