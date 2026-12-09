"""
„Ръководство“: страницата на ученик ръководител на гилдия („от ученици за ученици“).

Ръководителят прави за гилдията си същото като учителя отговорник: пуска мисии,
проверява заявките, прави и пуска тестове и сменя описанието. Правата са на
местата, където се прави всяко действие (Mission.can_be_reviewed_by,
economy/services.py, quizzes/services.py → manages_test). Тук са само данните
за страницата. Ученикът вижда другите ученици само с псевдонимите им.
"""
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404

from accounts.guilds import student_led_guilds
from accounts.models import Guild, User
from economy.services import pending_claims_for
from missions.models import Claim, Mission
from missions.services import open_first
from quizzes.models import Attempt

from .common import (
    LEADER, TEACHER, done, endpoint, file_list, full_name, guild_json, iso, problem, student_card,
)


def _leads(user, guild):
    return any(item.pk == guild.pk for item in student_led_guilds(user))


def _author(user):
    return user.nickname if user.is_student else full_name(user)


@endpoint(["GET"], roles=[LEADER])
def guild_lead(request, pk):
    guild = get_object_or_404(Guild, pk=pk)
    if not _leads(request.user, guild):
        return problem("Не сте ученик ръководител на тази гилдия.", code=403)
    members = User.objects.filter(Q(guild=guild) | Q(second_guild=guild), role=User.Role.STUDENT, is_active=True) \
        .select_related("guild", "second_guild", "shown_title", "shown_frame").order_by("nickname")
    claims = pending_claims_for(request.user).filter(mission__guild=guild).order_by("submitted_at")
    missions = open_first(Mission.objects.filter(guild=guild).select_related("created_by").annotate(
        pending=Count("claims", filter=Q(claims__status=Claim.Status.PENDING, claims__captain__isnull=True))))[:20]
    tests = guild.tests.select_related("created_by").annotate(
        ready=Count("questions", filter=Q(questions__is_approved=True))).order_by("kind", "title")
    attempts = Attempt.objects.filter(test__guild=guild).exclude(status=Attempt.Status.RUNNING) \
        .select_related("student", "test").order_by("-started_at")[:10]
    return done(
        guild={**guild_json(guild), "color": guild.color},
        co_leaders=[user.nickname for user in guild.active_student_leaders if user.pk != request.user.pk],
        teachers=[full_name(teacher) for teacher in guild.active_leaders],
        claims=[{
            "id": claim.pk,
            "mission": {"id": claim.mission_id, "title": claim.mission.title, "criteria": claim.mission.criteria,
                        "xp": claim.mission.xp},
            "student": claim.student.nickname,
            "team": [member.student.nickname for member in claim.team.all()],
            "evidence": claim.evidence,
            "files": file_list(claim.files.all()),
            "submitted_at": iso(claim.submitted_at),
        } for claim in claims],
        missions=[{
            "id": mission.pk, "title": mission.title, "xp": mission.xp, "deadline": iso(mission.deadline),
            "is_active": mission.is_active, "is_open": mission.is_open(), "pending": mission.pending,
            "author": _author(mission.created_by), "is_mine": mission.created_by_id == request.user.pk,
        } for mission in missions],
        tests=[{"id": test.pk, "title": test.title, "kind_label": test.get_kind_display(), "is_active": test.is_active,
                "ready": test.ready, "author": _author(test.created_by)} for test in tests],
        members=[{**student_card(member), "is_main": member.guild_id == guild.pk} for member in members],
        attempts=[{"id": attempt.pk, "student": attempt.student.nickname, "test": attempt.test.title,
                   "percent": attempt.percent, "status_label": attempt.get_status_display(),
                   "started_at": iso(attempt.started_at)} for attempt in attempts],
    )


@endpoint(["POST"], roles=[TEACHER, LEADER])
def guild_description(request, pk):
    """Описанието на гилдията: сменят го учениците ръководители и учителите отговорници."""
    guild = get_object_or_404(Guild, pk=pk)
    user = request.user
    if not (user.is_admin_role or _leads(user, guild) or guild.leaders.filter(pk=user.pk).exists()):
        return problem("Описанието сменят ръководителите на гилдията.", code=403)
    text = " ".join(str(request.data.get("description", "")).split())
    if not 10 <= len(text) <= 500:
        return problem("Описанието е от 10 до 500 знака.")
    guild.description = text
    guild.save(update_fields=["description"])
    return done("Описанието е запазено.")
