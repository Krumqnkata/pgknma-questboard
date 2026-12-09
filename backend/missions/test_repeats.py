"""Копиране на мисия и повтарящи се мисии (missions/repeats.py)."""
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from accounts.testing import AppClientMixin, make_mission, make_teacher

from .models import Mission
from .repeats import renew_repeating


class RepeatTests(TestCase):
    def setUp(self):
        self.teacher = make_teacher()
        self.deputy = make_teacher("zamestnik@example.com")

    def weekly(self, days_ago=1, **fields):
        mission = make_mission(self.teacher, title="Дежурство", repeat_weeks=Mission.Repeat.WEEKLY, **fields)
        Mission.objects.filter(pk=mission.pk).update(deadline=timezone.now() - timedelta(days=days_ago))
        mission.refresh_from_db()
        mission.reviewers.add(self.deputy)
        return mission

    def test_next_round_appears_after_the_deadline(self):
        old = self.weekly()
        [new] = renew_repeating()
        self.assertEqual((new.title, new.repeat_of, new.created_by), ("Дежурство", old, self.teacher))
        self.assertEqual(new.deadline, old.deadline + timedelta(weeks=1))
        self.assertEqual(list(new.reviewers.all()), [self.deputy])
        self.assertEqual(renew_repeating(), [])  # само веднъж

    def test_long_pause_still_gives_a_future_deadline(self):
        self.weekly(days_ago=30)
        [new] = renew_repeating()
        self.assertGreater(new.deadline, timezone.now())
        self.assertLess(new.deadline, timezone.now() + timedelta(weeks=1))

    def test_stopped_or_ordinary_missions_do_not_repeat(self):
        self.weekly(is_active=False)
        ordinary = make_mission(self.teacher, title="Веднъж")
        Mission.objects.filter(pk=ordinary.pk).update(deadline=timezone.now() - timedelta(days=1))
        self.assertEqual(renew_repeating(), [])


class CopyTests(AppClientMixin, TestCase):
    def setUp(self):
        self.teacher = self.as_user(make_teacher())

    def test_form_is_filled_like_the_mission_without_deadline(self):
        mission = make_mission(self.teacher, title="Кутии за хартия", xp=40, repeat_weeks=2)
        fields = {field["name"]: field["value"] for field in self.get_ok(f"missions/new/?copy={mission.pk}")["form"]["fields"]}
        self.assertEqual((fields["title"], fields["xp"], fields["repeat_weeks"]), ("Кутии за хартия", "40", "2"))
        self.assertIn(fields["deadline"], ("", None))

    def test_only_missions_from_my_list(self):
        other = make_mission(make_teacher("drug@example.com"), title="Чужда")
        self.assertEqual(self.client.get(f"/api/app/missions/new/?copy={other.pk}").status_code, 404)
