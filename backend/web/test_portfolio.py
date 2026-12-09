"""„Моите постижения“ и сертификатът: само собствените данни на ученика."""
from django.test import TestCase

from accounts.models import User
from accounts.testing import AppClientMixin, make_mission, make_student, make_teacher
from badges.models import Badge, StudentBadge
from economy.services import approve_claim
from missions.services import submit_claim


class PortfolioTests(AppClientMixin, TestCase):
    def setUp(self):
        self.teacher = make_teacher()
        self.student = make_student()
        User.objects.filter(pk=self.student.pk).update(first_name="Калина", last_name="Петкова")
        approve_claim(submit_claim(self.student, make_mission(self.teacher, title="Робот", xp=60), "готово"), self.teacher)
        badge = Badge.objects.create(name="Звезда", description="Браво.", rule=Badge.Rule.MANUAL)
        StudentBadge.objects.create(student=self.student, badge=badge)

    def test_student_sees_own_achievements(self):
        self.as_user(self.student)
        data = self.get_ok("portfolio/")
        self.assertEqual(data["student"]["name"], "Калина Петкова")
        self.assertEqual((data["totals"]["missions"], data["totals"]["xp"]), (1, 60))
        self.assertIn("Звезда", [badge["name"] for badge in data["badges"]])
        self.assertEqual(data["totals"]["badges"], len(data["badges"]))
        self.assertEqual([mission["title"] for mission in data["missions"]], ["Робот"])

    def test_only_for_students(self):
        self.as_user(self.teacher)
        self.assertEqual(self.client.get("/api/app/portfolio/").status_code, 403)
