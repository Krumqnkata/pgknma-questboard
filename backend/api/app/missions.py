"""
Мисиите: списък, страница на мисия, заявка за изпълнение, удължен срок,
подсказка, напускане на отбор и формата за нова мисия или домашна.

Тук няма правила на играта: те са в missions/services.py и missions/deadlines.py.
"""
from django.db.models import Count, Max, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone

from accounts.models import Guild
from assistant_bridge.models import Hint
from assistant_bridge.services import AssistantError, request_hint, unused_hint_tokens
from economy.models import GameSettings
from missions.deadlines import (
    apply_extensions, can_submit, deadline_for, missions_to_extend, unused_passes, use_pass, why_not_extend, with_extension,
)
from missions.models import Claim, Mission, Quest
from missions.quests import can_manage, why_locked
from missions.repeats import copy_values
from missions.services import (
    GameRuleError, leave_team, missions_for_student, missions_reviewed_by, open_first, submit_claim, visible_to,
)
from web.forms import ClaimForm, HomeworkForm, MissionForm

from .common import (
    LEADER, STUDENT, TEACHER, claim_json, done, endpoint, file_list, full_name, guild_json, iso, mission_card, problem,
    student_for_teacher,
)
from .forms import form_errors, form_schema


@endpoint(["GET"], roles=[STUDENT, TEACHER])
def mission_list(request):
    if request.user.is_teacher:
        return _teacher_list(request)
    return _student_list(request)


def _student_list(request):
    student = request.user
    # Колко ученици са изпълнили всяка мисия: показва се на картата.
    missions = missions_for_student(student).annotate(
        done_count=Count("claims", filter=Q(claims__status=Claim.Status.APPROVED)),
    ).order_by("deadline")
    my_claims = {claim.mission_id: claim for claim in Claim.objects.filter(student=student)}
    passes = unused_passes(student).count()
    return done(
        missions=[mission_card(mission, my_claims.get(mission.pk)) for mission in apply_extensions(student, missions)],
        guilds=[{**guild_json(guild), "is_mine": guild.pk in student.guild_ids} for guild in Guild.objects.all()],
        max_xp=GameSettings.load().max_xp_per_mission,
        passes=passes,
        # Наскоро изтеклите се показват само на ученик, който има с какво да удължи срока.
        to_extend=[mission_card(mission) for mission in missions_to_extend(student)] if passes else [],
    )


def _teacher_list(request):
    teacher = request.user
    missions = open_first(missions_reviewed_by(teacher).select_related("created_by", "guild").annotate(
        pending_count=Count("claims", filter=Q(claims__status=Claim.Status.PENDING, claims__captain__isnull=True)),
        claims_count=Count("claims"),
    ))
    return done(missions=[{
        **mission_card(mission),
        "is_active": mission.is_active,
        "is_open": mission.is_open(),
        "pending_count": mission.pending_count,
        "claims_count": mission.claims_count,
        "author": None if mission.created_by_id == teacher.pk else full_name(mission.created_by),
    } for mission in missions])


# ---------- Страницата на мисия ----------

def mission_facts(mission):
    """Всичко за мисията, което виждат и ученикът, и учителят."""
    return {
        **mission_card(mission),
        "criteria": mission.criteria,
        "is_active": mission.is_active,
        "is_open": mission.is_open(),
        "hints_allowed": mission.hints_allowed,
        "extensions_allowed": mission.extensions_allowed,
        "school_classes": [str(item) for item in mission.school_classes.all()],
        "reward_badge": mission.reward_badge.name if mission.reward_badge else None,
        "reward_item": {"name": mission.reward_item.name,
                        "sponsor": str(mission.reward_item.sponsor or "")} if mission.reward_item else None,
        "files": file_list(mission.files.all()),
    }


@endpoint(["GET"], roles=[STUDENT, TEACHER])
def mission_detail(request, pk):
    if request.user.is_teacher:
        return _teacher_detail(request, pk)
    return _student_detail(request, pk)


def _teacher_detail(request, pk):
    # Авторът и заместниците му. Заместникът проверява заявките, но не редактира мисията.
    mission = get_object_or_404(missions_reviewed_by(request.user), pk=pk)
    claims = with_extension(mission.claims).select_related(
        "mission", "student", "student__school_class", "captain__student").prefetch_related("files").order_by(
        "status", "-submitted_at")
    return done(
        mission={
            **mission_facts(mission),
            "reviewers": [full_name(mission.created_by)] + [full_name(item) for item in mission.reviewers.all()],
            "extensions": [{"student": item.student.get_full_name() or item.student.nickname, "until": iso(item.until)}
                           for item in mission.extensions.select_related("student")],
        },
        is_author=mission.created_by_id == request.user.pk,
        claims=[{
            **claim_json(claim),
            "student": student_for_teacher(claim.student),
            "captain": claim.captain.student.nickname if claim.captain else None,
            "is_extended": claim.is_extended,
            "can_review": claim.status == Claim.Status.PENDING and not claim.captain_id,
        } for claim in claims],
    )


def _student_detail(request, pk):
    student = request.user
    # Ученикът вижда активните мисии и тези, за които вече има заявка.
    mission = get_object_or_404(
        Mission.objects.select_related("guild", "reward_badge", "reward_item__sponsor").filter(
            (Q(is_active=True) & visible_to(student)) | Q(claims__student=student)).distinct(),
        pk=pk,
    )
    my_claim = Claim.objects.filter(mission=mission, student=student).select_related("captain__student").first()
    is_mine = mission.created_by_id == student.pk  # пусната от този ученик ръководител: не я заявява
    locked = why_locked(student, mission)  # стъпка от куест, преди предишната да е потвърдена
    can_claim = not is_mine and not locked and can_submit(student, mission, my_claim) and (
        my_claim is None or my_claim.status == Claim.Status.REJECTED)
    team = []
    if my_claim and mission.is_group:
        lead = my_claim.captain or my_claim
        team = [{"nickname": item.student.nickname, "is_captain": item.pk == lead.pk}
                for item in [lead, *lead.team.select_related("student")]]
    rules = GameSettings.load()
    form = ClaimForm(mission=mission)
    return done(
        mission=mission_facts(mission),
        claim={**claim_json(my_claim), "captain": my_claim.captain.student.nickname if my_claim.captain else None}
        if my_claim else None,
        team=team,
        can_claim=can_claim,
        is_mine=is_mine,
        locked=locked,
        my_deadline=iso(deadline_for(student, mission, my_claim)),
        can_extend=not why_not_extend(student, mission),
        passes=unused_passes(student).count(),
        extension_days=rules.extension_days,
        hints=[{"text": hint.text, "created_at": iso(hint.created_at)}
               for hint in Hint.objects.filter(student=student, mission=mission)],
        hint_tokens=unused_hint_tokens(student).count(),
        claim_form=form_schema(form),
    )


# ---------- Действия на ученика ----------

@endpoint(["POST"], roles=[STUDENT])
def mission_claim(request, pk):
    """Заявка за изпълнение: текст и/или файлове, а при отборна мисия и съотборниците."""
    mission = get_object_or_404(Mission, pk=pk)
    form = ClaimForm(request.POST, request.FILES, mission=mission)
    if not form.is_valid():
        return form_errors(form)
    try:
        submit_claim(request.user, mission, form.cleaned_data["evidence"], form.cleaned_data.get("files", []),
                     form.cleaned_data.get("teammates", []), on_wall=form.cleaned_data.get("on_wall", False))
    except GameRuleError as error:
        return problem(error)
    return done("Заявката е изпратена. Учителят ще я провери.")


@endpoint(["POST"], roles=[STUDENT])
def mission_extend(request, pk):
    """Ученикът използва „Удължен срок“ за тази мисия."""
    mission = get_object_or_404(Mission, pk=pk)
    try:
        extension = use_pass(request.user, mission)
    except GameRuleError as error:
        return problem(error)
    until = timezone.localtime(extension.until)
    return done(f"Срокът ти вече е до {until:%d.%m, %H:%M}.")


@endpoint(["POST"], roles=[STUDENT])
def mission_hint(request, pk):
    """Ученикът харчи една подсказка за насока от асистента (Ф10)."""
    mission = get_object_or_404(Mission, pk=pk, is_active=True)
    try:
        request_hint(request.user, mission)
    except GameRuleError as error:
        return problem(error)
    except AssistantError as error:
        return problem(f"{error} Подсказката не е похарчена.", 503)
    return done("Подсказката е готова. Похарчена е 1 подсказка.")


@endpoint(["POST"], roles=[STUDENT])
def team_leave(request, pk):
    """Съотборник, записан от капитана, се отказва, преди учителят да е решил."""
    mission = get_object_or_404(Mission, pk=pk)
    try:
        leave_team(request.user, mission)
    except GameRuleError as error:
        return problem(error)
    return done("Напусна отбора.")


# ---------- Нова мисия, домашна и редакция (учител) ----------

def _save(request, form, message):
    if request.method == "GET":
        return done(form=form_schema(form), max_xp=GameSettings.load().max_xp_per_mission)
    if not form.is_valid():
        return form_errors(form)
    mission = form.save()
    return done(message.format(title=mission.title), id=mission.pk, guild=mission.guild_id)


def _post(request):
    return (request.POST, request.FILES) if request.method == "POST" else (None, None)


@endpoint(["GET", "POST"], roles=[TEACHER, LEADER])
def mission_create(request):
    """Учителят пуска мисия или домашна; ученикът ръководител – мисия за гилдията си (web/forms.py)."""
    data, files = _post(request)
    initial = _copy_of(request) or _quest_step(request)  # попълнена като копие или като нова стъпка от куест
    if request.GET.get("kind") == "homework":
        if not request.user.is_teacher:
            return problem("Домашни задават само учителите.", code=403)
        form = HomeworkForm(data, files, initial=initial,
                            instance=Mission(created_by=request.user, kind=Mission.Kind.HOMEWORK))
        return _save(request, form, "Домашната „{title}“ е зададена.")
    form = MissionForm(data, files, initial=initial, instance=Mission(created_by=request.user))
    return _save(request, form, "Мисията „{title}“ е публикувана.")


def _quest_step(request):
    """?quest=<номер>: новата мисия е следващата стъпка от куеста (и от неговата гилдия)."""
    pk = request.GET.get("quest", "")
    if not pk.isdigit():
        return None
    quest = get_object_or_404(Quest, pk=pk)
    if not can_manage(request.user, quest):
        return None
    last = quest.steps.aggregate(last=Max("quest_step"))["last"] or 0
    return {"quest": quest.pk, "quest_step": last + 1, "guild": quest.guild_id}


def _copy_of(request):
    """Стойностите на мисията, която се копира. Само от мисиите, които потребителят вижда в списъка си."""
    pk = request.GET.get("copy", "")
    if not pk.isdigit():
        return None
    mission = get_object_or_404(missions_reviewed_by(request.user), pk=pk)
    return copy_values(mission)


@endpoint(["GET", "POST"], roles=[TEACHER, LEADER])
def mission_edit(request, pk):
    # Само авторът редактира мисията си. За чужда мисия: 404.
    mission = get_object_or_404(Mission, pk=pk, created_by=request.user)
    form_class = HomeworkForm if mission.is_homework else MissionForm
    data, files = _post(request)
    response = _save(request, form_class(data, files, instance=mission), "Промените са запазени.")
    if request.method == "GET":
        response.data.update(title=mission.title, is_homework=mission.is_homework)
    return response
