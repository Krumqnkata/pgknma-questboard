"""Цветовете на гилдиите: избират се в администрацията и стигат до сайта."""
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .colors import DEFAULT_COLORS, color_problem, contrast, custom_colors, shades
from .models import Guild, User
from .testing import AppClientMixin


class ColorRulesTests(TestCase):
    def test_every_default_color_is_readable(self):
        for color in DEFAULT_COLORS.values():
            self.assertIsNone(color_problem(color), color)

    def test_too_light_color_is_refused(self):
        self.assertIn("твърде светъл", color_problem("#ffd700"))

    def test_wrong_format_is_refused(self):
        self.assertIn("#rrggbb", color_problem("син"))

    def test_shades_keep_text_readable(self):
        for theme in shades("#00796b").values():
            self.assertGreaterEqual(contrast(theme["ink"], theme["bg"]), 4.5)

    def test_guild_clean_checks_the_color(self):
        guild = Guild.objects.get(code="helpers")
        guild.color = "#FFFF00"
        with self.assertRaises(ValidationError):
            guild.full_clean()
        guild.color = "#00796B"
        guild.full_clean()
        self.assertEqual(guild.color, "#00796b")


class GuildColorsInSiteTests(AppClientMixin, TestCase):
    def test_guilds_start_with_their_own_colors(self):
        for guild in Guild.objects.all():
            self.assertEqual(guild.color, DEFAULT_COLORS[guild.code])
        self.assertEqual(custom_colors(Guild.objects.all()), {})

    def test_only_changed_colors_go_to_the_site(self):
        Guild.objects.filter(code="techies").update(color="#00796b")
        colors = self.get_ok("session/")["guild_colors"]
        self.assertEqual(list(colors), ["techies"])
        self.assertEqual(colors["techies"]["light"]["ink"], "#00796b")


class GuildColorAdminTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser("admin@example.com", "парола-за-теста"))
        self.guild = Guild.objects.get(code="artists")

    def test_admin_has_a_color_picker(self):
        page = self.client.get(reverse("admin:accounts_guild_change", args=[self.guild.pk]))
        self.assertContains(page, 'type="color"')

    def test_default_color_comes_back(self):
        Guild.objects.filter(pk=self.guild.pk).update(color="#00796b")
        self.client.post(reverse("admin:accounts_guild_changelist"),
                         {"action": "default_colors", "_selected_action": [self.guild.pk]})
        self.guild.refresh_from_db()
        self.assertEqual(self.guild.color, DEFAULT_COLORS["artists"])
