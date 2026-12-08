from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from economy.models import GameSettings

from accounts.testing import app

from .models import SitePage
from .page_text import page_blocks


class PageTextTests(TestCase):
    """Простият формат на страниците от администрацията."""

    def test_headings_paragraphs_and_lists(self):
        blocks = page_blocks("## Заглавие\nПърви ред\nвтори ред\n\n- точка 1\n- точка 2\nСлед списъка")
        self.assertEqual(blocks, [
            {"type": "h2", "text": "Заглавие", "id": ""},
            {"type": "p", "text": "Първи ред втори ред"},
            {"type": "ul", "items": ["точка 1", "точка 2"]},
            {"type": "p", "text": "След списъка"},
        ])

    def test_html_stays_plain_text(self):
        """Браузърът показва частите като текст, затова HTML от администрацията не се изпълнява."""
        blocks = page_blocks('<script>alert(1)</script>\n## <img src=x onerror="alert(1)">')
        self.assertEqual(blocks[0], {"type": "p", "text": "<script>alert(1)</script>"})
        self.assertEqual(blocks[1]["type"], "h2")

    def test_placeholders(self):
        blocks = page_blocks("[училище] и [имейл]", {"name": "ПГ „Пример“", "email": "info@example.bg"})
        self.assertEqual(blocks[0]["text"], "ПГ „Пример“ и info@example.bg")
        self.assertIn("училището", page_blocks("[училище]")[0]["text"])  # без попълнено име

    def test_cookies_heading_gets_an_anchor(self):
        self.assertEqual(page_blocks("## Бисквитки")[0]["id"], "cookies")


def page_text(client, slug):
    """Целият текст на страницата, слепен в едно, за по-лесна проверка."""
    data = client.get(app(f"pages/{slug}/")).json()
    return " ".join(block.get("text", "") + " ".join(block.get("items", [])) for block in data["blocks"])


class SitePageTests(TestCase):
    def test_both_pages_exist_and_are_public(self):
        for slug, title in (("terms", "Условия за ползване"), ("privacy", "Политика за поверителност")):
            with self.subTest(page=slug):
                data = self.client.get(app(f"pages/{slug}/")).json()
                self.assertEqual(data["title"], title)
                self.assertTrue(data["updated_at"])
                self.assertEqual(self.client.get(reverse(slug)).status_code, 200)

    def test_privacy_page_describes_the_assistant(self):
        self.assertIn("Към модела не се изпращат имена", page_text(self.client, "privacy"))

    def test_school_name_and_email_from_settings(self):
        rules = GameSettings.load()
        rules.school_name, rules.contact_email = "ПГ „Пример“", "info@example.bg"
        rules.save()
        text = page_text(self.client, "privacy")
        self.assertIn("ПГ „Пример“", text)
        self.assertIn("info@example.bg", text)

    def test_unknown_page_is_404(self):
        self.assertEqual(self.client.get(app("pages/nyama/")).status_code, 404)

    def test_readable_with_temporary_password(self):
        user = User.objects.create_user("t@example.com", "VremennaParola1", role=User.Role.TEACHER,
                                        must_change_password=True)
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("terms")).status_code, 200)
        self.assertEqual(self.client.get(app("pages/terms/")).status_code, 200)


class SitePageAdminTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser("a@example.com", "TaynaParola123"))
        self.page = SitePage.objects.get(slug="terms")

    def test_admin_edits_the_text(self):
        url = reverse("admin:web_sitepage_change", args=[self.page.pk])
        response = self.client.post(url, {"title": "Правила", "content": "## Ново\nНов текст."})
        self.assertEqual(response.status_code, 302)
        blocks = self.client.get(app("pages/terms/")).json()["blocks"]
        self.assertEqual(blocks[0], {"type": "h2", "text": "Ново", "id": ""})
        self.assertEqual(blocks[1]["text"], "Нов текст.")

    def test_restore_default_text(self):
        SitePage.objects.filter(pk=self.page.pk).update(content="развалено")
        self.client.post(reverse("admin:web_sitepage_changelist"),
                         {"action": "restore_default", "_selected_action": [self.page.pk]})
        self.page.refresh_from_db()
        self.assertIn("## За платформата", self.page.content)

    def test_pages_cannot_be_added_or_deleted(self):
        self.assertEqual(self.client.get(reverse("admin:web_sitepage_add")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin:web_sitepage_delete", args=[self.page.pk])).status_code, 403)
