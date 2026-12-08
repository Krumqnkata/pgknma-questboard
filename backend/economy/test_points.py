"""
Готовият сбор User.xp и User.coins: трябва винаги да е равен на сбора на
движенията в дневника, каквото и да се случи с ученика.
"""
from io import StringIO

from django.core.management import CommandError, call_command
from django.db.models import Sum
from django.test import TestCase

from accounts.models import User
from accounts.testing import make_student, make_teacher
from questboard.diagnostics import FIXES, find_problems

from .models import CoinTransaction, Privilege, XPTransaction
from .services import award_xp, buy_privilege, give_bonus, points_out_of_step, recount_points, undo_bonus


class PointsMatchLedgerTests(TestCase):
    def setUp(self):
        self.student = make_student()
        self.teacher = make_teacher()

    def assert_matches_ledger(self):
        student = User.objects.get(pk=self.student.pk)
        self.assertEqual(student.xp, XPTransaction.objects.filter(student=student).aggregate(t=Sum("amount"))["t"] or 0)
        self.assertEqual(student.coins,
                         CoinTransaction.objects.filter(student=student).aggregate(t=Sum("amount"))["t"] or 0)
        return student

    def test_new_student_has_nothing(self):
        student = self.assert_matches_ledger()
        self.assertEqual((student.xp, student.coins), (0, 0))

    def test_award_adds_xp_and_coins(self):
        award_xp(self.student, 120, reason="тест")
        student = self.assert_matches_ledger()
        self.assertEqual((student.xp, student.coins), (120, 2))

    def test_undo_takes_them_back(self):
        give_bonus(self.teacher, self.student, 50, "помощ при концерта")  # 50 XP = 1 монета
        undo_bonus(self.teacher, XPTransaction.objects.get(is_bonus=True), "грешен ученик")
        student = self.assert_matches_ledger()
        self.assertEqual((student.xp, student.coins), (0, 0))

    def test_purchase_spends_coins(self):
        award_xp(self.student, 250, reason="тест")
        item = Privilege.objects.filter(is_active=True, only_from_mission=False, min_level__lte=1).order_by("price").first()
        buy_privilege(self.student, item)
        student = self.assert_matches_ledger()
        self.assertEqual(student.coins, 5 - item.price)

    def test_saving_an_old_copy_does_not_lose_points(self):
        old_copy = User.objects.get(pk=self.student.pk)  # зареден преди наградата
        award_xp(self.student, 100, reason="тест")
        old_copy.first_name = "Ново име"
        old_copy.save()
        student = self.assert_matches_ledger()
        self.assertEqual((student.first_name, student.xp), ("Ново име", 100))

    def test_points_cannot_be_set_by_hand(self):
        self.student.xp = 9999
        self.student.save()
        self.assertEqual(User.objects.get(pk=self.student.pk).xp, 0)


class RecountTests(TestCase):
    def setUp(self):
        self.student = make_student()
        award_xp(self.student, 120, reason="тест")
        User.objects.filter(pk=self.student.pk).update(xp=5, coins=40)  # като пипане на базата на ръка

    def test_mismatch_is_found_and_fixed(self):
        self.assertEqual(list(points_out_of_step()), [self.student])
        self.assertEqual(recount_points(), 1)
        self.assertFalse(points_out_of_step().exists())
        student = User.objects.get(pk=self.student.pk)
        self.assertEqual((student.xp, student.coins), (120, 2))

    def test_system_check_offers_the_fix(self):
        problem = next(p for p in find_problems() if p.code == "points_out_of_step")
        self.assertEqual(problem.count, 1)
        self.assertEqual(FIXES["points_out_of_step"](), 1)
        self.assertNotIn("points_out_of_step", [p.code for p in find_problems()])

    def test_command_checks_and_fixes(self):
        with self.assertRaises(CommandError):
            call_command("recount_points", "--check", stdout=StringIO())
        call_command("recount_points", stdout=StringIO())
        call_command("recount_points", "--check", stdout=StringIO())
