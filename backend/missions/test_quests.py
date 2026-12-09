"""Куестове: стъпките се отключват една след друга, а след последната идва бонусът."""
from django.test import TestCase

from accounts.models import Guild
from accounts.testing import AppClientMixin, make_mission, make_student, make_teacher
from badges.models import Badge, StudentBadge
from economy.services import approve_claim, undo_approval, xp_total
from notifications.models import Notification

from .models import Quest, QuestCompletion
from .services import GameRuleError, missions_for_student, submit_claim


class QuestBase(AppClientMixin, TestCase):
    def setUp(self):
        self.teacher = make_teacher()
        self.student = make_student()  # Техничари
        self.techies = Guild.objects.get(icon="wrench")
        self.badge = Badge.objects.create(name="Програмист", description="Мина куеста.", rule=Badge.Rule.MISSION)
        self.quest = Quest.objects.create(title="Програмист", description="Пет стъпки.", guild=self.techies,
                                          reward_xp=40, reward_badge=self.badge, created_by=self.teacher)
        self.steps = [make_mission(self.teacher, title=f"Стъпка {n}", xp=10, guild=self.techies, quest=self.quest,
                                   quest_step=n) for n in (1, 2, 3)]

    def pass_step(self, number):
        claim = submit_claim(self.student, self.steps[number - 1], "готово")
        approve_claim(claim, self.teacher)
        return claim


class LockTests(QuestBase):
    def test_only_the_current_step_is_listed(self):
        titles = [mission.title for mission in missions_for_student(self.student)]
        self.assertIn("Стъпка 1", titles)
        self.assertNotIn("Стъпка 2", titles)

    def test_locked_step_cannot_be_claimed(self):
        with self.assertRaisesMessage(GameRuleError, "Първо завърши стъпка 1"):
            submit_claim(self.student, self.steps[1], "опит")

    def test_passing_a_step_unlocks_the_next(self):
        self.pass_step(1)
        self.assertIn("Стъпка 2", [mission.title for mission in missions_for_student(self.student)])


class RewardTests(QuestBase):
    def test_last_step_gives_the_bonus_and_badge_once(self):
        for number in (1, 2, 3):
            self.pass_step(number)
        self.assertEqual(xp_total(self.student), 30 + 40)
        self.assertTrue(StudentBadge.objects.filter(student=self.student, badge=self.badge).exists())
        self.assertTrue(Notification.objects.filter(user=self.student, kind=Notification.Kind.QUEST).exists())
        self.assertEqual(QuestCompletion.objects.count(), 1)

    def test_undo_takes_the_bonus_back(self):
        self.pass_step(1)
        self.pass_step(2)
        last = self.pass_step(3)
        last.refresh_from_db()
        undo_approval(self.teacher, last, "Грешна снимка.")
        self.assertEqual(xp_total(self.student), 20)
        self.assertFalse(QuestCompletion.objects.exists())
        self.assertFalse(StudentBadge.objects.filter(student=self.student, badge=self.badge).exists())


class QuestPagesTests(QuestBase):
    def test_student_sees_progress(self):
        self.pass_step(1)
        self.as_user(self.student)
        card = next(item for item in self.get_ok("quests/")["quests"] if item["id"] == self.quest.pk)
        self.assertEqual((card["done"], card["steps"], card["current"]["step"]), (1, 3, 2))
        states = [step["state"] for step in self.get_ok(f"quests/{self.quest.pk}/")["steps"]]
        self.assertEqual(states, ["done", "open", "locked"])

    def test_locked_step_page_explains_why(self):
        self.as_user(self.student)
        data = self.get_ok(f"missions/{self.steps[2].pk}/")
        self.assertFalse(data["can_claim"])
        self.assertIn("стъпка 1", data["locked"])

    def test_teacher_creates_a_quest_and_adds_the_next_step(self):
        self.as_user(self.teacher)
        result = self.post_ok("quests/new/", {"title": "Фотограф", "description": "Три снимки.",
                                              "guild": self.techies.pk, "reward_xp": 30}, form=True)
        self.assertTrue(result)
        fields = {field["name"]: field["value"] for field in self.get_ok(f"missions/new/?quest={self.quest.pk}")["form"]["fields"]}
        self.assertEqual((fields["quest"], fields["quest_step"]), (str(self.quest.pk), "4"))

    def test_leader_makes_quests_only_for_own_guild(self):
        self.techies.student_leaders.add(self.student)
        self.as_user(self.student)
        fields = {field["name"]: field for field in self.get_ok("quests/new/")["form"]["fields"]}
        self.assertEqual([choice["value"] for choice in fields["guild"]["choices"] if choice["value"]],
                         [str(self.techies.pk)])
