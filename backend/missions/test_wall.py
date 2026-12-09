"""Стената на гилдията: само по избор на ученика, след потвърждение, за съгилдийците."""
import io

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from accounts.models import Guild
from accounts.testing import AppClientMixin, make_mission, make_student, make_teacher
from economy.services import approve_claim
from notifications.models import Notification

from .models import WallReaction
from .services import submit_claim


def png():
    buffer = io.BytesIO()
    Image.new("RGB", (4, 4), "red").save(buffer, "PNG")
    return SimpleUploadedFile("a.png", buffer.getvalue(), content_type="image/png")


class WallTests(AppClientMixin, TestCase):
    def setUp(self):
        self.teacher = make_teacher()
        self.techies = Guild.objects.get(icon="wrench")
        self.author = make_student("avtor@example.com", "Автор")      # Техничари
        self.mate = make_student("drug@example.com", "Друг")          # Техничари
        self.outsider = make_student("art@example.com", "Арт", guild_name="Артисти")
        self.claim = submit_claim(self.author, make_mission(self.teacher, title="Робот"), "Ето го!",
                                  files=[png()], on_wall=True)

    def wall(self, user):
        self.as_user(user)
        return self.get_ok(f"guilds/{self.techies.pk}/wall/")["posts"]

    def test_post_appears_only_after_approval(self):
        self.assertEqual(self.wall(self.mate), [])
        approve_claim(self.claim, self.teacher)
        self.assertEqual([post["mission"]["title"] for post in self.wall(self.mate)], ["Робот"])

    def test_without_consent_nothing_is_shown(self):
        quiet = submit_claim(self.mate, make_mission(self.teacher, title="Тихо"), "без стена")
        approve_claim(quiet, self.teacher)
        self.assertNotIn("Тихо", [post["mission"]["title"] for post in self.wall(self.author)])

    def test_only_members_and_teachers_see_the_wall(self):
        self.as_user(self.outsider)
        self.assertEqual(self.client.get(f"/api/app/guilds/{self.techies.pk}/wall/").status_code, 403)
        self.wall(self.teacher)

    def test_reactions_toggle_and_not_on_own_post(self):
        approve_claim(self.claim, self.teacher)
        self.as_user(self.mate)
        self.post_ok(f"wall/{self.claim.pk}/react/", {"kind": "bravo"})
        self.assertEqual(WallReaction.objects.count(), 1)
        self.post_ok(f"wall/{self.claim.pk}/react/", {"kind": "bravo"})
        self.assertEqual(WallReaction.objects.count(), 0)
        self.as_user(self.author)
        self.post_fails(f"wall/{self.claim.pk}/react/", {"kind": "bravo"}, text="своята")

    def test_leader_hides_with_a_reason(self):
        approve_claim(self.claim, self.teacher)
        self.as_user(self.mate)
        self.post_fails(f"wall/{self.claim.pk}/hide/", {"reason": "Не става."}, text="ръководителите")
        self.techies.student_leaders.add(self.mate)
        self.post_ok(f"wall/{self.claim.pk}/hide/", {"reason": "Снимката е на друг."})
        self.assertEqual(self.wall(self.teacher), [])
        self.assertTrue(Notification.objects.filter(user=self.author, text__contains="скрита от стената").exists())

    def test_author_removes_own_post(self):
        approve_claim(self.claim, self.teacher)
        self.as_user(self.author)
        self.post_ok(f"wall/{self.claim.pk}/remove/")
        self.assertEqual(self.wall(self.mate), [])

    def test_guild_members_see_the_pictures(self):
        approve_claim(self.claim, self.teacher)
        url = reverse("evidence_file", args=[self.claim.files.get().pk])
        self.as_user(self.mate)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.as_user(self.outsider)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_no_wall_choice_for_homework(self):
        from web.forms import ClaimForm

        homework = make_mission(self.teacher, title="Домашна", kind="homework", guild=None, subject="Математика")
        self.assertNotIn("on_wall", ClaimForm(mission=homework).fields)
        self.assertIn("on_wall", ClaimForm(mission=self.claim.mission).fields)
