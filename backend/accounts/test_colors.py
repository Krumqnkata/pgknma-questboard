"""Цветовете и иконите на гилдиите: избират се в администрацията и стигат до сайта."""
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .colors import DEFAULT_COLORS, color_problem, contrast, guild_style, shades
from .models import Guild, User
from .testing import AppClientMixin, make_student


class ColorRulesTests(TestCase):
    def test_every_default_color_is_readable(self):
        for icon, color in DEFAULT_COLORS.items():
            self.assertIsNone(color_problem(color), icon)

    def test_every_icon_has_a_default_color(self):
        self.assertEqual(set(DEFAULT_COLORS), set(Guild.Icon.values))

    def test_too_light_color_is_refused(self):
        self.assertIn("твърде светъл", color_problem("#ffd700"))

    def test_wrong_format_is_refused(self):
        self.assertIn("#rrggbb", color_problem("син"))

    def test_shades_keep_text_readable(self):
        for theme in shades("#00796b").values():
            self.assertGreaterEqual(contrast(theme["ink"], theme["bg"]), 4.5)

    def test_guild_clean_checks_the_color(self):
        guild = Guild.objects.get(icon="shield")
        guild.color = "#FFFF00"
        with self.assertRaises(ValidationError):
            guild.full_clean()
        guild.color = "#00796B"
        guild.full_clean()
        self.assertEqual(guild.color, "#00796b")

    def test_two_guilds_cannot_share_a_color(self):
        guild = Guild(name="Еколози", icon="leaf", color=Guild.objects.get(icon="brush").color)
        with self.assertRaisesMessage(ValidationError, "Артисти"):
            guild.full_clean()


class GuildStyleTests(TestCase):
    def test_first_guilds_keep_the_hand_picked_colors(self):
        helpers = Guild.objects.get(icon="shield")
        self.assertEqual(guild_style(helpers), {"id": helpers.pk, "tuned": "helpers"})

    def test_changed_color_is_computed(self):
        helpers = Guild.objects.get(icon="shield")
        helpers.color = "#00796b"
        style = guild_style(helpers)
        self.assertEqual(style["light"]["ink"], "#00796b")
        self.assertNotIn("tuned", style)

    def test_same_icon_different_colors(self):
        helpers = Guild.objects.get(icon="shield")
        guards = Guild.objects.create(name="Пазители", icon="shield", color="#2e7d32")
        self.assertEqual(guild_style(helpers)["tuned"], "helpers")
        self.assertEqual(guild_style(guards)["light"]["ink"], "#2e7d32")


class GuildColorsInSiteTests(AppClientMixin, TestCase):
    def test_every_guild_gets_a_style(self):
        Guild.objects.create(name="Еколози", icon="leaf", color="#2e7d32")
        styles = {style["id"]: style for style in self.get_ok("session/")["guild_styles"]}
        self.assertEqual(set(styles), set(Guild.objects.values_list("pk", flat=True)))

    def test_student_in_a_new_guild_gets_its_color(self):
        ecologists = Guild.objects.create(name="Еколози", icon="leaf", color="#2e7d32")
        student = make_student()
        User.objects.filter(pk=student.pk).update(guild=ecologists, second_guild=None)
        self.as_user(student)
        data = self.get_ok("session/")
        self.assertEqual(data["user"]["theme"], f"guild-{ecologists.pk}")
        self.assertEqual(data["user"]["guilds"][0]["icon"], "leaf")


class GuildColorAdminTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser("admin@example.com", "парола-за-теста"))
        self.guild = Guild.objects.get(icon="brush")

    def test_admin_has_a_color_picker(self):
        page = self.client.get(reverse("admin:accounts_guild_change", args=[self.guild.pk]))
        self.assertContains(page, 'type="color"')

    def test_admin_can_add_a_guild(self):
        self.client.post(reverse("admin:accounts_guild_add"),
                         {"name": "Еколози", "icon": "leaf", "color": "#2e7d32", "description": ""})
        self.assertTrue(Guild.objects.filter(name="Еколози", icon="leaf").exists())

    def test_default_color_comes_back(self):
        Guild.objects.filter(pk=self.guild.pk).update(color="#00796b")
        self.client.post(reverse("admin:accounts_guild_changelist"),
                         {"action": "default_colors", "_selected_action": [self.guild.pk]})
        self.guild.refresh_from_db()
        self.assertEqual(self.guild.color, DEFAULT_COLORS["brush"])
