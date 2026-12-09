"""Предизвикателства между гилдиите: напредък по гилдия и награда за успелите след края."""
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from accounts.models import Guild
from accounts.testing import AppClientMixin, make_mission, make_student, make_teacher
from economy.services import approve_claim, award_xp, xp_total
from notifications.models import Notification

from .challenges import settle, settle_finished, values
from .models import ChallengeResult, GuildChallenge
from .services import submit_claim


class ChallengeBase(AppClientMixin, TestCase):
    def setUp(self):
        self.teacher = make_teacher()
        self.techies = Guild.objects.get(icon="wrench")
        self.artists = Guild.objects.get(icon="brush")
        self.tech = [make_student(f"t{n}@example.com", f"Тех{n}") for n in range(2)]
        self.art = make_student("a@example.com", "Арт", guild_name="Артисти")
        today = timezone.localdate()
        self.challenge = GuildChallenge.objects.create(
            title="Седмица на действието", goal=GuildChallenge.Goal.MISSIONS, target=2, starts_on=today,
            ends_on=today, reward_xp=15, created_by=self.teacher)

    def done(self, student, title):
        claim = submit_claim(student, make_mission(self.teacher, title=title), "готово")
        approve_claim(claim, self.teacher)


class ProgressTests(ChallengeBase):
    def test_counts_approved_missions_of_members(self):
        self.done(self.tech[0], "Едно")
        self.done(self.tech[1], "Две")
        self.done(self.art, "Три")
        self.assertEqual((values(self.challenge)[self.techies], values(self.challenge)[self.artists]), (2, 1))

    def test_xp_goal(self):
        self.challenge.goal, self.challenge.target = GuildChallenge.Goal.XP, 100
        award_xp(self.tech[0], 70, "тест")
        self.assertEqual(values(self.challenge)[self.techies], 70)


class SettleTests(ChallengeBase):
    def test_members_of_successful_guilds_get_the_reward_once(self):
        self.done(self.tech[0], "Едно")
        self.done(self.tech[1], "Две")
        before = [xp_total(student) for student in self.tech]
        self.assertEqual(settle(self.challenge), 2)
        self.assertEqual([xp_total(student) for student in self.tech], [xp + 15 for xp in before])
        self.assertEqual(xp_total(self.art), 0)
        self.assertTrue(ChallengeResult.objects.get(guild=self.techies).succeeded)
        self.assertFalse(ChallengeResult.objects.get(guild=self.artists).succeeded)
        self.assertEqual(Notification.objects.filter(kind=Notification.Kind.CHALLENGE).count(), 2)
        self.assertEqual(settle(self.challenge), 0)

    def test_only_finished_challenges_are_settled(self):
        self.assertEqual(settle_finished(), 0)  # днес още тече
        GuildChallenge.objects.filter(pk=self.challenge.pk).update(ends_on=timezone.localdate() - timedelta(days=1))
        settle_finished()
        self.challenge.refresh_from_db()
        self.assertIsNotNone(self.challenge.settled_at)


class ChallengePagesTests(ChallengeBase):
    def test_list_shows_a_row_per_guild(self):
        self.done(self.tech[0], "Едно")
        self.as_user(self.art)
        [current] = self.get_ok("challenges/")["current"]
        rows = {row["guild"]["id"]: row["value"] for row in current["rows"]}
        self.assertEqual((rows[self.techies.pk], rows[self.artists.pk]), (1, 0))

    def test_reward_is_capped(self):
        self.as_user(self.teacher)
        response = self.post("challenges/new/", {"title": "Голяма награда", "goal": "missions", "target": 5,
                                                 "starts_on": "2026-12-14", "ends_on": "2026-12-20", "reward_xp": 9999},
                             form=True)
        self.assertEqual(response.status_code, 400)

    def test_leader_sets_challenges_only_for_own_guild(self):
        self.techies.student_leaders.add(self.tech[0])
        self.as_user(self.tech[0])
        fields = {field["name"]: field for field in self.get_ok("challenges/new/")["form"]["fields"]}
        self.assertEqual([choice["value"] for choice in fields["guild"]["choices"] if choice["value"]],
                         [str(self.techies.pk)])

    def test_author_cancels_before_the_end(self):
        self.as_user(self.teacher)
        self.post_ok(f"challenges/{self.challenge.pk}/cancel/")
        self.assertFalse(GuildChallenge.objects.exists())
