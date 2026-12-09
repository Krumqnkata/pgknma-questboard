"""
Правилата и текстовете, които преди бяха в кода, а сега са в „Настройки на играта“.
Всеки тест сменя настройката и проверява, че сайтът я следва.
"""
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from accounts.guilds import next_main_change
from accounts.models import Guild
from accounts.testing import AppClientMixin, make_mission, make_student, make_teacher
from assistant_bridge.llm import prompts
from missions.models import Mission
from missions.services import GameRuleError, submit_claim
from questboard.diagnostics import find_problems
from quizzes.models import GuildTest, Question
from quizzes.services import open_session
from web.forms import ClaimForm, MissionForm

from .models import GameSettings


def change(**values):
    rules = GameSettings.load()
    for name, value in values.items():
        setattr(rules, name, value)
    rules.save()


class RuleSettingsTests(TestCase):
    def setUp(self):
        self.teacher = make_teacher()
        self.student = make_student()

    def test_guild_change_days(self):
        self.student.main_guild_changed_at = timezone.now() - timedelta(days=5)
        change(guild_change_days=10)
        self.assertIsNotNone(next_main_change(self.student))
        change(guild_change_days=0)  # без ограничение
        self.assertIsNone(next_main_change(self.student))

    def test_team_size(self):
        change(team_max_size=4)
        mission = Mission(title="Отбор", description="о", criteria="к", guild=Guild.objects.first(), xp=10,
                          deadline=timezone.now() + timedelta(days=3), created_by=self.teacher,
                          is_group=True, team_min=2, team_max=5)
        with self.assertRaisesMessage(ValidationError, "Най-много 4"):
            mission.full_clean()
        self.assertEqual(MissionForm().fields["team_max"].widget.attrs["max"], 4)

    def test_evidence_length(self):
        change(evidence_max_length=100)
        with self.assertRaisesMessage(GameRuleError, "100"):
            submit_claim(self.student, make_mission(self.teacher), "а" * 101)
        form = ClaimForm(data={"evidence": "а" * 101})
        self.assertFalse(form.is_valid())

    def test_quiz_limits(self):
        change(quiz_min_questions=4, quiz_min_minutes=10, quiz_max_minutes=20)
        test = GuildTest.objects.create(guild=Guild.objects.first(), title="Тест", created_by=self.teacher)
        for i in range(3):
            Question.objects.create(test=test, text=f"Въпрос {i}?", answers="*да\nне", is_approved=True)
        with self.assertRaisesMessage(GameRuleError, "поне 4"):
            open_session(self.teacher, test, 15)
        Question.objects.create(test=test, text="Още?", answers="*да\nне", is_approved=True)
        session = open_session(self.teacher, test, 60)
        self.assertLessEqual(session.expires_at - session.opened_at, timedelta(minutes=20, seconds=5))

    def test_shortest_cannot_be_longer_than_longest(self):
        rules = GameSettings.load()
        rules.quiz_min_minutes, rules.quiz_max_minutes = 30, 20
        with self.assertRaises(ValidationError):
            rules.full_clean()

    def test_waiting_days_in_system_check(self):
        change(claim_waiting_days=7)
        claim = submit_claim(self.student, make_mission(self.teacher), "готово")
        type(claim).objects.filter(pk=claim.pk).update(submitted_at=timezone.now() - timedelta(days=5))
        self.assertNotIn("late_claims", [problem.code for problem in find_problems()])
        change(claim_waiting_days=3)
        late = next(problem for problem in find_problems() if problem.code == "late_claims")
        self.assertIn("3 дни", late.title)


class TextSettingsTests(AppClientMixin, TestCase):
    def test_review_comments_for_teachers_only(self):
        change(review_comments="Супер!\n\n  Още малко.  ")
        self.as_user(make_teacher())
        self.assertEqual(self.get_ok("session/")["review_comments"], ["Супер!", "Още малко."])
        self.as_user(make_student())
        self.assertNotIn("review_comments", self.get_ok("session/"))

    def test_landing_texts(self):
        change(landing_title="Добре дошли", step2_text="Втората стъпка.")
        texts = self.get_ok("landing/")["texts"]
        self.assertEqual(texts["title"], "Добре дошли")
        self.assertEqual(texts["steps"][1]["text"], "Втората стъпка.")
        self.assertEqual(len(texts["steps"]), 3)

    def test_assistant_notes(self):
        change(assistant_notes="  Обръщай се на ти.  ")
        self.assertEqual(GameSettings.load().assistant_model()["notes"], "Обръщай се на ти.")
        system = prompts.with_notes(prompts.HINT, "Обръщай се на ти.")
        self.assertTrue(system.startswith(prompts.HINT))
        self.assertTrue(system.endswith("Обръщай се на ти."))
        self.assertEqual(prompts.with_notes(prompts.HINT, "  "), prompts.HINT)


class EmailDomainTests(AppClientMixin, TestCase):
    def test_guests_get_the_domains_for_the_login_form(self):
        change(email_domains="@Gmail.com\n\n abv.bg \ngmail.com")
        self.assertEqual(self.get_ok("session/")["email_domains"], ["gmail.com", "abv.bg"])

    def test_signed_in_users_do_not_need_them(self):
        self.as_user(make_student())
        self.assertEqual(self.get_ok("session/")["email_domains"], [])

    def test_only_real_domains_are_accepted(self):
        rules = GameSettings.load()
        rules.email_domains = "gmail.com\nне е домейн\nabv"
        with self.assertRaisesMessage(ValidationError, "не е домейн, abv"):
            rules.full_clean()
        rules.email_domains = "pgknma.space\nmail.bg"
        rules.full_clean()
