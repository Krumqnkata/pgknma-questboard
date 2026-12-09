"""
Куестовете в сайта: списък, страница на куест и формата за нов куест.
Правилата (кога се отключва стъпка, наградата накрая) са в missions/quests.py.
"""
from django.shortcuts import get_object_or_404

from missions.models import Quest, QuestCompletion
from missions.quests import can_manage, ordered_steps, progress, quests_managed_by
from web.forms import QuestForm

from .common import LEADER, STUDENT, TEACHER, done, endpoint, full_name, guild_json, iso, mission_card, problem
from .forms import form_errors, form_schema


def _author(user):
    return user.nickname if user.is_student else full_name(user)


def quest_card(quest, student=None):
    card = {
        "id": quest.pk, "title": quest.title, "description": quest.description, "guild": guild_json(quest.guild),
        "reward_xp": quest.reward_xp, "reward_badge": quest.reward_badge.name if quest.reward_badge_id else None,
        "is_active": quest.is_active, "steps": quest.steps.count(),
    }
    if student is not None:
        steps, finished, current = progress(student, quest)
        card.update(done=len(finished), is_complete=current is None and bool(steps),
                    current={"id": current.pk, "title": current.title, "step": current.quest_step} if current else None)
    return card


@endpoint(["GET"], roles=[STUDENT, TEACHER])
def quest_list(request):
    user = request.user
    managed = quests_managed_by(user).select_related("guild", "reward_badge")
    data = {"managed": [{**quest_card(quest), "completions": quest.completions.count()} for quest in managed]}
    if user.is_student:
        active = Quest.objects.filter(is_active=True).select_related("guild", "reward_badge")
        data["quests"] = [quest_card(quest, user) for quest in active if quest.steps.exists()]
    return done(**data, can_create=user.is_teacher or bool(managed) or _leads_any(user))


def _leads_any(user):
    from accounts.guilds import student_led_guilds

    return bool(student_led_guilds(user))


@endpoint(["GET", "POST"], roles=[TEACHER, LEADER])
def quest_create(request):
    form = QuestForm(request.POST if request.method == "POST" else None, instance=Quest(created_by=request.user),
                     editor=request.user)
    if request.method == "GET":
        return done(form=form_schema(form))
    if not form.is_valid():
        return form_errors(form)
    quest = form.save()
    return done("Куестът е създаден. Добавете първата стъпка.", id=quest.pk)


@endpoint(["GET", "POST"], roles=[TEACHER, LEADER])
def quest_edit(request, pk):
    quest = get_object_or_404(Quest, pk=pk)
    if not can_manage(request.user, quest):
        return problem("Куеста променя авторът му или ръководителите на гилдията.", code=403)
    form = QuestForm(request.POST if request.method == "POST" else None, instance=quest, editor=request.user)
    if request.method == "GET":
        return done(form=form_schema(form), title=quest.title)
    if not form.is_valid():
        return form_errors(form)
    form.save()
    return done("Промените са запазени.", id=quest.pk)


@endpoint(["GET"], roles=[STUDENT, TEACHER])
def quest_detail(request, pk):
    user = request.user
    quest = get_object_or_404(Quest.objects.select_related("guild", "reward_badge", "created_by"), pk=pk)
    manages = can_manage(user, quest)
    if not quest.is_active and not manages:
        return problem("Този куест вече не е активен.", code=404)
    data = {"quest": {**quest_card(quest), "author": _author(quest.created_by)}, "can_manage": manages}
    if user.is_student:
        steps, finished, current = progress(user, quest)
        data["steps"] = [{
            **mission_card(step),
            "state": "done" if step.pk in finished else "open" if current and step.pk == current.pk else "locked",
        } for step in steps]
        completion = QuestCompletion.objects.filter(quest=quest, student=user).first()
        data["completed_at"] = iso(completion.completed_at) if completion else None
    else:
        data["steps"] = [mission_card(step) for step in ordered_steps(quest)]
    if manages:
        data["completions"] = quest.completions.count()
    return done(**data)
