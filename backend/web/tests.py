"""Тестове на страниците (API-то на уеб приложението): кой какво може да отвори и направи."""
from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Guild
from accounts.testing import AppClientMixin, app, make_mission, make_student, make_teacher
from economy.models import CoinTransaction, Privilege, Purchase
from missions.models import Claim, Mission


class MissionPageTests(AppClientMixin, TestCase):
    def setUp(self):
        self.teacher = make_teacher()
        self.student = make_student()
        self.mission = make_mission(self.teacher, title="Помощ в библиотеката")

    def mission_form_data(self, **fields):
        data = {
            "title": "Нова мисия", "description": "Описание", "criteria": "Критерий",
            "guild": Guild.objects.get(name="Артисти").pk, "xp": 40,
            "deadline": (timezone.localtime() + timedelta(days=5)).strftime("%Y-%m-%dT%H:%M"),
            "hints_allowed": "on",
        }
        data.update(fields)
        return data

    # --- Учител ---

    def test_teacher_creates_mission(self):
        self.as_user(self.teacher)
        result = self.post_ok("missions/new/", self.mission_form_data(), form=True)
        mission = Mission.objects.get(title="Нова мисия")
        self.assertEqual(result["id"], mission.pk)
        self.assertEqual(mission.created_by, self.teacher)

    def test_form_describes_fields(self):
        self.as_user(self.teacher)
        form = self.get_ok("missions/new/")["form"]
        names = [field["name"] for field in form["fields"]]
        self.assertIn("guild", names)
        self.assertIn("title", form["main"])
        guild = next(field for field in form["fields"] if field["name"] == "guild")
        self.assertIn("Артисти", [choice["label"] for choice in guild["choices"]])

    def test_form_shows_error_for_too_much_xp(self):
        self.as_user(self.teacher)
        result = self.post_fails("missions/new/", self.mission_form_data(xp=500), form=True)
        self.assertIn("Най-много 100 XP", " ".join(result["errors"]["xp"]))
        self.assertFalse(Mission.objects.filter(title="Нова мисия").exists())

    def test_teacher_cannot_edit_another_teachers_mission(self):
        self.as_user(make_teacher("drug@example.com"))
        self.assertEqual(self.client.get(app(f"missions/{self.mission.pk}/edit/")).status_code, 404)

    def test_teacher_sees_claims_on_own_mission(self):
        Claim.objects.create(mission=self.mission, student=self.student, evidence="https://example.com")
        self.as_user(self.teacher)
        data = self.get_ok(f"missions/{self.mission.pk}/")
        self.assertEqual(data["claims"][0]["evidence"], "https://example.com")
        self.assertTrue(data["claims"][0]["can_review"])

    # --- Ученик ---

    def test_student_cannot_open_create_page(self):
        self.as_user(self.student)
        self.assertEqual(self.client.get(app("missions/new/")).status_code, 403)

    def test_student_sees_active_missions(self):
        make_mission(self.teacher, title="Спряна мисия", is_active=False)
        self.as_user(self.student)
        titles = [mission["title"] for mission in self.get_ok("missions/")["missions"]]
        self.assertIn("Помощ в библиотеката", titles)
        self.assertNotIn("Спряна мисия", titles)

    def test_student_submits_claim(self):
        self.as_user(self.student)
        result = self.post_ok(f"missions/{self.mission.pk}/claim/", {"evidence": "Помагах 2 часа"}, form=True)
        self.assertIn("Заявката е изпратена", result["message"])
        self.assertTrue(Claim.objects.filter(mission=self.mission, student=self.student).exists())

    def test_second_claim_shows_error(self):
        Claim.objects.create(mission=self.mission, student=self.student, evidence="първи")
        self.as_user(self.student)
        self.post_fails(f"missions/{self.mission.pk}/claim/", {"evidence": "втори"}, form=True, text="Вече имате заявка")

    def test_student_cannot_open_stopped_mission_without_claim(self):
        stopped = make_mission(self.teacher, title="Спряна", is_active=False)
        self.as_user(self.student)
        self.assertEqual(self.client.get(app(f"missions/{stopped.pk}/")).status_code, 404)

    # --- Начална страница ---

    def test_student_home_shows_stats(self):
        self.as_user(self.student)
        data = self.get_ok("home/")
        self.assertEqual(data["stats"]["coins_this_week"], 0)
        self.assertEqual(data["stats"]["weekly_limit"], 5)
        self.assertIn("Помощ в библиотеката", [mission["title"] for mission in data["suggested"]])
        self.assertEqual(self.get_ok("session/")["user"]["nickname"], "Феникс")

    def test_every_page_address_opens_the_web_app(self):
        """Адресите на страниците връщат приложението (React), а данните идват от API-то."""
        self.as_user(self.teacher)
        for name in ("home", "review_list", "mission_list", "leaderboard"):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, '<div id="root"></div>')


class GamePageTests(AppClientMixin, TestCase):
    """Проверка на заявки, магазин, привилегии и класация през API-то."""

    def setUp(self):
        self.teacher = make_teacher()
        self.student = make_student()
        self.mission = make_mission(self.teacher, title="Репортаж", xp=60)
        self.claim = Claim.objects.create(mission=self.mission, student=self.student, evidence="връзка")

    def review(self, decision, user=None, comment=""):
        self.as_user(user or self.teacher)
        return self.post(f"claims/{self.claim.pk}/review/", {"decision": decision, "comment": comment})

    def test_teacher_sees_pending_claim(self):
        self.as_user(self.teacher)
        claims = self.get_ok("review/")["claims"]
        self.assertEqual(claims[0]["mission"]["title"], "Репортаж")
        self.assertEqual(self.get_ok("session/")["counts"]["review"], 1)

    def test_teacher_approves_claim(self):
        response = self.review("approve")
        self.assertIn("Феникс получава 60 XP и 1 монета.", response.json()["message"])
        self.claim.refresh_from_db()
        self.assertEqual(self.claim.status, Claim.Status.APPROVED)

    def test_double_click_on_approve_shows_error(self):
        self.review("approve")
        response = self.review("approve")
        self.assertEqual(response.status_code, 400)
        self.assertIn("вече е проверена", response.json()["detail"])

    def test_teacher_rejects_with_comment(self):
        self.review("reject", comment="Липсва снимка")
        self.claim.refresh_from_db()
        self.assertEqual(self.claim.status, Claim.Status.REJECTED)
        self.assertEqual(self.claim.review_comment, "Липсва снимка")

    def test_student_cannot_review(self):
        self.assertEqual(self.review("approve", user=self.student).status_code, 403)

    def test_bulk_approve(self):
        other = make_student("drug@example.com", nickname="Сокол")
        second = Claim.objects.create(mission=self.mission, student=other, evidence="и аз")
        self.as_user(self.teacher)
        result = self.post_ok("review/bulk/", {"claims": [self.claim.pk, second.pk]})
        self.assertIn("Потвърдени: 2", result["message"])

    def test_student_buys_in_shop(self):
        self.review("approve")  # 60 XP → 1 монета
        CoinTransaction.objects.create(student=self.student, amount=1, kind="correction", reason="тест")
        self.as_user(self.student)
        hint = Privilege.objects.get(code="hint_token")
        self.assertIn("Купено: Подсказка", self.post_ok(f"shop/{hint.pk}/buy/")["message"])

    def test_shop_refuses_without_coins(self):
        self.as_user(self.student)
        hint = Privilege.objects.get(code="hint_token")
        self.post_fails(f"shop/{hint.pk}/buy/", text="Нямаш достатъчно монети")

    def test_teacher_marks_purchase_used(self):
        CoinTransaction.objects.create(student=self.student, amount=5, kind="correction", reason="тест")
        privilege = Privilege.objects.create(code="first_choice", name="Избор на тема", price=3)
        purchase = Purchase.objects.create(student=self.student, privilege=privilege, price_paid=3)
        self.as_user(self.teacher)
        self.assertEqual(self.get_ok("purchases/")["purchases"][0]["name"], "Избор на тема")
        self.post_ok(f"purchases/{purchase.pk}/use/")
        purchase.refresh_from_db()
        self.assertTrue(purchase.is_used)

    def test_leaderboard_shows_nicknames_not_real_names(self):
        self.student.first_name, self.student.last_name = "Калина", "Петкова"
        self.student.save()
        self.review("approve")
        self.as_user(make_student("drug@example.com", nickname="Сокол"))
        response = self.client.get(app("leaderboard/"))
        self.assertContains(response, "Феникс")
        self.assertNotContains(response, "Калина")
        self.assertNotContains(response, "Петкова")


class ErrorPageTests(TestCase):
    def test_404_page_is_in_bulgarian(self):
        response = self.client.get("/няма-такава-страница/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Страницата не е намерена", status_code=404)


class SchoolBrandingTests(TestCase):
    """Името и логото на училището – качват се от администрацията."""

    def setUp(self):
        import tempfile

        from django.test import override_settings

        self.media = tempfile.TemporaryDirectory()
        self.override = override_settings(MEDIA_ROOT=self.media.name)
        self.override.enable()

    def tearDown(self):
        self.override.disable()
        self.media.cleanup()

    @staticmethod
    def png(size=(8, 8)):
        import io

        from django.core.files.uploadedfile import SimpleUploadedFile
        from PIL import Image

        buffer = io.BytesIO()
        Image.new("RGB", size, "red").save(buffer, "PNG")
        return SimpleUploadedFile("logo.png", buffer.getvalue(), content_type="image/png")

    @staticmethod
    def form(files, name="ПГ по компютърни науки"):
        from django.forms import modelform_factory

        from economy.models import GameSettings

        form_class = modelform_factory(GameSettings, fields=["school_name", "school_logo"])
        return form_class(data={"school_name": name}, files=files, instance=GameSettings.load())

    def test_without_logo_nothing_is_shown(self):
        self.assertEqual(self.client.get(reverse("school_logo")).status_code, 404)
        self.assertIsNone(self.client.get(app("session/")).json()["school"]["logo_url"])

    def test_uploaded_logo_is_shown_and_served(self):
        form = self.form({"school_logo": self.png()})
        self.assertTrue(form.is_valid(), form.errors)
        form.save()

        school = self.client.get(app("session/")).json()["school"]
        self.assertTrue(school["logo_url"].startswith(reverse("school_logo")))
        self.assertEqual(school["name"], "ПГ по компютърни науки")

        logo = self.client.get(reverse("school_logo"))
        self.assertEqual(logo.status_code, 200)
        self.assertEqual(logo["Content-Type"], "image/png")
        logo.close()  # FileResponse държи файла отворен, докато отговорът не се затвори

    def test_svg_is_rejected(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        svg = SimpleUploadedFile("logo.svg", b"<svg><script>alert(1)</script></svg>", content_type="image/svg+xml")
        self.assertFalse(self.form({"school_logo": svg}).is_valid())

    def test_file_that_is_not_an_image_is_rejected(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        fake = SimpleUploadedFile("logo.png", b"not really a picture", content_type="image/png")
        self.assertFalse(self.form({"school_logo": fake}).is_valid())

    def test_too_big_logo_is_rejected(self):
        from unittest.mock import patch

        with patch("economy.models.LOGO_MAX_BYTES", 10):
            self.assertFalse(self.form({"school_logo": self.png()}).is_valid())
