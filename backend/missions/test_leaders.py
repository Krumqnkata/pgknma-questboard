"""
Гилдии „от ученици за ученици“: учениците ръководители управляват гилдията си като
учителя отговорник (мисии, заявки, тестове, описание), но не решават своите заявки
и тестовете на гилдията си и виждат другите ученици само с псевдоними.
"""
import io
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from accounts.models import Guild, User
from accounts.testing import AppClientMixin, make_mission, make_student, make_teacher
from badges.models import StudentBadge
from economy.services import approve_claim, undo_approval, xp_total
from notifications.models import Notification
from quizzes.models import GuildTest, Question
from quizzes.services import why_not

from .models import Claim, Mission
from .services import GameRuleError, submit_claim


def png():
    buffer = io.BytesIO()
    Image.new("RGB", (4, 4), "red").save(buffer, "PNG")
    return SimpleUploadedFile("a.png", buffer.getvalue(), content_type="image/png")


class LeaderBase(AppClientMixin, TestCase):
    def setUp(self):
        self.techies = Guild.objects.get(icon="wrench")
        self.teacher = make_teacher()
        self.techies.leaders.add(self.teacher)
        self.leader = make_student("vodach@example.com", "Водач")      # Техничари
        self.other = make_student("drug@example.com", "Друг")
        User.objects.filter(pk=self.other.pk).update(first_name="Иванка", last_name="Петрова")
        self.techies.student_leaders.add(self.leader)
        self.mission = make_mission(self.teacher, guild=self.techies)
        self.claim = submit_claim(self.other, self.mission, "Направих го: снимка в класа.")


class ReviewTests(LeaderBase):
    def test_leader_approves_and_points_are_given(self):
        self.as_user(self.leader)
        self.post_ok(f"claims/{self.claim.pk}/review/", {"decision": "approve", "comment": "Браво!"})
        self.claim.refresh_from_db()
        self.assertEqual((self.claim.status, self.claim.reviewed_by), (Claim.Status.APPROVED, self.leader))
        self.assertEqual(xp_total(self.other), 50)
        note = Notification.objects.get(user=self.other, kind=Notification.Kind.CLAIM_APPROVED)
        self.assertIn("Водач (ръководител)", note.text)

    def test_own_claim_is_decided_by_someone_else(self):
        own = submit_claim(self.leader, make_mission(self.teacher, title="Друга", guild=self.techies), "моето")
        with self.assertRaisesMessage(GameRuleError, "Своята заявка"):
            approve_claim(own, self.leader)

    def test_other_guilds_are_not_reviewed(self):
        artists = make_mission(self.teacher, title="Рисунка", guild=Guild.objects.get(icon="brush"))
        claim = submit_claim(self.other, artists, "рисунка")
        with self.assertRaises(GameRuleError):
            approve_claim(claim, self.leader)

    def test_ordinary_member_cannot_review(self):
        self.as_user(make_student("chlen@example.com", "Член"))
        response = self.post(f"claims/{self.claim.pk}/review/", {"decision": "approve"})
        self.assertEqual(response.status_code, 403)

    def test_leader_who_left_the_guild_loses_the_rights(self):
        User.objects.filter(pk=self.leader.pk).update(guild=Guild.objects.get(icon="brush"))
        self.leader.refresh_from_db()
        with self.assertRaises(GameRuleError):
            approve_claim(self.claim, self.leader)

    def test_teacher_mentor_can_undo(self):
        approve_claim(self.claim, self.leader)
        self.claim.refresh_from_db()
        undo_approval(self.teacher, self.claim, "Снимката е на друг робот.")
        self.assertEqual(xp_total(self.other), 0)

    def test_leader_sees_evidence_files(self):
        claim = submit_claim(make_student("snimka@example.com", "Снимка"), make_mission(self.teacher, title="Снимай",
                             guild=self.techies), "", files=[png()])
        self.as_user(self.leader)
        self.assertEqual(self.client.get(reverse("evidence_file", args=[claim.files.get().pk])).status_code, 200)


class MissionTests(LeaderBase):
    def test_leader_publishes_a_mission_for_the_guild(self):
        self.as_user(self.leader)
        fields = {field["name"]: field for field in self.get_ok("missions/new/")["form"]["fields"]}
        self.assertNotIn("reviewers", fields)
        self.assertNotIn("reward_item", fields)
        self.assertEqual([choice["value"] for choice in fields["guild"]["choices"] if choice["value"]],
                         [str(self.techies.pk)])
        deadline = (timezone.localtime() + timedelta(days=5)).strftime("%Y-%m-%dT%H:%M")
        result = self.post_ok("missions/new/", {"title": "Ремонт на мишки", "description": "Поправяме мишки.",
                                                "criteria": "Снимка преди и след.", "guild": self.techies.pk,
                                                "xp": 30, "deadline": deadline, "hints_allowed": "on",
                                                "extensions_allowed": "on"}, form=True)
        mission = Mission.objects.get(title="Ремонт на мишки")
        self.assertEqual((mission.created_by, mission.guild), (self.leader, self.techies))
        with self.assertRaisesMessage(GameRuleError, "сам си пуснал"):
            submit_claim(self.leader, mission, "готово")
        self.assertTrue(result)

    def test_no_homework_for_leaders(self):
        self.as_user(self.leader)
        self.assertEqual(self.client.get("/api/app/missions/new/?kind=homework").status_code, 403)

    def test_ordinary_member_cannot_publish(self):
        self.as_user(make_student("chlen@example.com", "Член"))
        self.assertEqual(self.client.get("/api/app/missions/new/").status_code, 403)

    def test_teacher_mentor_reviews_missions_of_students(self):
        mission = make_mission(self.leader, title="От ученик", guild=self.techies)
        claim = submit_claim(self.other, mission, "готово")
        approve_claim(claim, self.teacher)
        self.assertEqual(xp_total(self.other), 50)


class TestsOfTheGuild(LeaderBase):
    def make_test(self, guild=None):
        test = GuildTest.objects.create(guild=guild or self.techies, kind=GuildTest.Kind.MONTHLY, title="Месечен",
                                        created_by=self.leader, xp=20)
        for i in range(3):
            Question.objects.create(test=test, text=f"Въпрос {i}?", answers="*да\nне", is_approved=True)
        return test

    def test_leader_makes_and_opens_a_test(self):
        self.as_user(self.leader)
        test = self.make_test()
        self.assertEqual([item["id"] for item in self.get_ok("tests/")["tests"]], [test.pk])
        session_id = self.post_ok(f"tests/{test.pk}/open/", {"minutes": 15})
        self.assertTrue(session_id)

    def test_only_own_guild_in_the_test_form(self):
        self.as_user(self.leader)
        fields = {field["name"]: field for field in self.get_ok("tests/new/")["form"]["fields"]}
        self.assertEqual([choice["value"] for choice in fields["guild"]["choices"] if choice["value"]],
                         [str(self.techies.pk)])
        foreign = self.make_test(Guild.objects.get(icon="brush"))
        self.assertEqual(self.client.get(f"/api/app/tests/{foreign.pk}/").status_code, 404)

    def test_leaders_do_not_take_their_guild_tests(self):
        self.assertIn("виждат въпросите", why_not(self.leader, self.make_test()))
        self.assertEqual(why_not(self.other, self.make_test()), "")


class LeadPageTests(LeaderBase):
    def test_page_uses_nicknames_only(self):
        self.as_user(self.leader)
        data = self.get_ok(f"guilds/{self.techies.pk}/lead/")
        self.assertEqual([claim["student"] for claim in data["claims"]], ["Друг"])
        self.assertEqual([mission["id"] for mission in data["missions"]], [self.mission.pk])
        text = str(data)
        for secret in ("Иванка", "Петрова", self.other.email):
            self.assertNotIn(secret, text)

    def test_session_tells_the_site_who_leads(self):
        self.as_user(self.leader)
        data = self.get_ok("session/")
        self.assertEqual((data["user"]["leads"], data["counts"]["lead"]), ([self.techies.pk], 1))

    def test_others_cannot_open_the_page(self):
        self.as_user(self.other)
        self.assertEqual(self.client.get(f"/api/app/guilds/{self.techies.pk}/lead/").status_code, 403)

    def test_leader_changes_the_description(self):
        self.as_user(self.leader)
        self.post_ok(f"guilds/{self.techies.pk}/description/", {"description": "Роботи, код и поправки за всички."})
        self.techies.refresh_from_db()
        self.assertEqual(self.techies.description, "Роботи, код и поправки за всички.")
        self.as_user(self.other)
        self.assertEqual(self.post(f"guilds/{self.techies.pk}/description/", {"description": "Нещо друго тук."})
                         .status_code, 403)


class LeaderAdminTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser("admin@example.com", "парола-за-теста"))
        self.techies = Guild.objects.get(icon="wrench")

    def save(self, leaders):
        return self.client.post(reverse("admin:accounts_guild_change", args=[self.techies.pk]), {
            "name": self.techies.name, "icon": self.techies.icon, "color": self.techies.color,
            "description": self.techies.description, "student_leaders": [user.pk for user in leaders],
        })

    def test_member_becomes_leader_and_gets_the_badge(self):
        student = make_student()  # Техничари
        self.save([student])
        self.assertEqual(list(self.techies.student_leaders.all()), [student])
        self.assertTrue(StudentBadge.objects.filter(student=student, badge__rule="leader").exists())

    def test_only_members_can_lead(self):
        outsider = make_student(guild_name="Артисти")
        response = self.save([outsider])
        self.assertContains(response, "Не са членове на гилдията")
        self.assertFalse(self.techies.student_leaders.exists())


class OwnMissionPageTests(LeaderBase):
    def test_leader_does_not_claim_own_mission_and_sees_who_reviewed(self):
        mission = make_mission(self.leader, title="Моя мисия", guild=self.techies)
        self.as_user(self.leader)
        data = self.get_ok(f"missions/{mission.pk}/")
        self.assertEqual((data["is_mine"], data["can_claim"]), (True, False))
        approve_claim(self.claim, self.leader, "Браво!")
        self.as_user(self.other)
        claim = self.get_ok(f"missions/{self.mission.pk}/")["claim"]
        self.assertEqual(claim["reviewer"], "Водач (ръководител)")
