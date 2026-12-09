"""
„Моите постижения“: всичко, което ученикът е постигнал, на една страница и като
сертификат за печат или PDF (pages/Portfolio.jsx). Само собствените данни на ученика.
"""
from django.utils import timezone

from accounts.guilds import student_led_guilds
from economy.services import student_stats
from missions.models import Claim, QuestCompletion
from quizzes.models import Attempt

from .common import STUDENT, done, endpoint, guild_json, iso
from .session import school_info


@endpoint(["GET"], roles=[STUDENT])
def portfolio(request):
    student = request.user
    stats = student_stats(student)
    claims = (Claim.objects.filter(student=student, status=Claim.Status.APPROVED)
              .select_related("mission", "mission__guild").order_by("-reviewed_at"))
    badges = student.badges.select_related("badge").order_by("-awarded_at")
    quests = QuestCompletion.objects.filter(student=student).select_related("quest").order_by("-completed_at")
    tests = Attempt.objects.filter(student=student, status=Attempt.Status.PASSED).select_related("test", "test__guild")
    return done(
        student={"name": student.get_full_name() or student.nickname, "nickname": student.nickname,
                 "school_class": str(student.school_class or ""), "since": iso(student.date_joined)},
        school=school_info(),
        today=timezone.localdate().isoformat(),
        totals={"missions": claims.count(), "xp": stats.xp, "level": stats.level.number if stats.level else 0,
                "level_name": stats.level.title if stats.level else "", "badges": badges.count(),
                "quests": quests.count(), "streak": stats.streak, "tests": tests.count()},
        guilds=[guild_json(guild) for guild in student.guilds],
        leads=[guild_json(guild) for guild in student_led_guilds(student)],
        missions=[{"id": claim.mission_id, "title": claim.mission.title, "xp": claim.mission.xp,
                   "is_homework": claim.mission.is_homework, "source": claim.mission.source,
                   "guild": guild_json(claim.mission.guild), "at": iso(claim.reviewed_at)} for claim in claims],
        badges=[{"name": award.badge.name, "description": award.badge.description, "icon": award.badge.icon,
                 "at": iso(award.awarded_at)} for award in badges],
        quests=[{"id": item.quest_id, "title": item.quest.title, "at": iso(item.completed_at)} for item in quests],
        tests=[{"title": attempt.test.title, "guild": guild_json(attempt.test.guild), "percent": attempt.percent,
                "at": iso(attempt.started_at)} for attempt in tests],
    )
