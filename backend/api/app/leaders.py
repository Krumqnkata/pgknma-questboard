"""
Страницата на ученика ръководител на гилдия и отговорите на учителя по предложенията.
Правилата са в missions/leaders.py. Ученикът вижда другите само с псевдоними.
"""
from django.db.models import Q
from django.shortcuts import get_object_or_404

from accounts.models import Guild, User
from missions.errors import GameRuleError
from missions.leaders import (
    can_answer, claims_for_leader, decline_proposal, leads, peer_check, peer_check_json, proposal_json, propose,
)
from missions.models import Claim, MissionProposal
from quizzes.models import Attempt
from web.forms import ProposalForm

from .common import STUDENT, TEACHER, done, endpoint, file_list, full_name, guild_json, iso, problem, student_card
from .forms import form_errors, form_schema


def _led_guild(request, pk):
    guild = get_object_or_404(Guild, pk=pk)
    return guild if leads(request.user, guild) else None


@endpoint(["GET"], roles=[STUDENT])
def guild_lead(request, pk):
    guild = _led_guild(request, pk)
    if guild is None:
        return problem("Не сте ученик ръководител на тази гилдия.", code=403)
    members = User.objects.filter(Q(guild=guild) | Q(second_guild=guild), role=User.Role.STUDENT, is_active=True) \
        .select_related("guild", "second_guild", "shown_title", "shown_frame").order_by("nickname")
    claims = claims_for_leader(request.user, guild).select_related("mission", "student", "peer_checked_by") \
        .prefetch_related("files", "team__student").order_by("submitted_at")
    attempts = Attempt.objects.filter(test__guild=guild).exclude(status=Attempt.Status.RUNNING) \
        .select_related("student", "test").order_by("-started_at")[:10]
    return done(
        guild=guild_json(guild),
        co_leaders=[user.nickname for user in guild.active_student_leaders if user.pk != request.user.pk],
        teachers=[full_name(teacher) for teacher in guild.active_leaders],
        members=[{**student_card(member), "is_main": member.guild_id == guild.pk} for member in members],
        claims=[{
            "id": claim.pk,
            "mission": {"id": claim.mission_id, "title": claim.mission.title, "criteria": claim.mission.criteria,
                        "xp": claim.mission.xp},
            "student": claim.student.nickname,
            "team": [member.student.nickname for member in claim.team.all()],
            "evidence": claim.evidence,
            "files": file_list(claim.files.all()),
            "submitted_at": iso(claim.submitted_at),
            "peer": peer_check_json(claim),
        } for claim in claims],
        attempts=[{"id": attempt.pk, "student": attempt.student.nickname, "test": attempt.test.title,
                   "percent": attempt.percent, "status_label": attempt.get_status_display(),
                   "started_at": iso(attempt.started_at)} for attempt in attempts],
        proposals=[proposal_json(item) for item in
                   MissionProposal.objects.filter(guild=guild).select_related("guild", "student")[:12]],
        form=form_schema(ProposalForm()),
    )


@endpoint(["POST"], roles=[STUDENT])
def guild_propose(request, pk):
    guild = _led_guild(request, pk)
    if guild is None:
        return problem("Не сте ученик ръководител на тази гилдия.", code=403)
    form = ProposalForm(request.POST)
    if not form.is_valid():
        return form_errors(form)
    try:
        propose(request.user, guild, **form.cleaned_data)
    except GameRuleError as error:
        return problem(error)
    return done("Предложението е изпратено на учителя.")


@endpoint(["POST"], roles=[STUDENT])
def claim_peer(request, pk):
    """Първа проверка на заявка от ученик ръководител: само съвет към учителя."""
    claim = get_object_or_404(Claim.objects.select_related("mission", "mission__guild"), pk=pk)
    try:
        peer_check(request.user, claim, str(request.data.get("verdict", "")), str(request.data.get("comment", "")))
    except GameRuleError as error:
        return problem(error)
    return done("Записано. Учителят ще види проверката ви.")


@endpoint(["POST"], roles=[TEACHER])
def proposal_decline(request, pk):
    proposal = get_object_or_404(MissionProposal.objects.select_related("guild", "student"), pk=pk)
    try:
        decline_proposal(request.user, proposal, str(request.data.get("reason", "")))
    except GameRuleError as error:
        return problem(error)
    return done("Предложението е отказано. Ученикът ще види причината.")


def proposal_for_teacher(request):
    """Предложението от ?proposal=<номер> във формата за нова мисия. None – няма такова."""
    pk = request.GET.get("proposal", "")
    if not pk.isdigit():
        return None
    proposal = get_object_or_404(MissionProposal.objects.select_related("guild", "student"), pk=pk)
    return proposal if can_answer(request.user, proposal) else None
