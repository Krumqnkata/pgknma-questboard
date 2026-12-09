"""
Куестове: поредици от мисии (стъпки).

- Стъпка се отключва за ученика, когато предишната му е потвърдена. До тогава не
  се вижда в списъка с мисии, а на страницата на куеста е „заключена“.
- След потвърждение на последната стъпка ученикът получава бонус XP (по същите
  правила като мисия: монети по курса и седмичния лимит) и по желание значка.
- Ако учител отмени потвърждение по стъпка от завършен куест, и наградата се връща.
"""
from django.db import transaction
from django.db.models import Q
from django.urls import reverse

from accounts.guilds import student_led_guilds
from notifications.models import Notification
from notifications.services import notify

from .errors import GameRuleError
from .models import Claim, Quest, QuestCompletion


# ---------- Кой какво може ----------

def can_manage(user, quest):
    """Куест редактира и му добавя стъпки авторът, а за куест на гилдия и ръководителите ѝ."""
    if user.is_admin_role or quest.created_by_id == user.pk:
        return True
    return bool(quest.guild_id) and quest.guild_id in {guild.pk for guild in student_led_guilds(user)}


def quests_managed_by(user):
    if user.is_admin_role:
        return Quest.objects.all()
    led = [guild.pk for guild in student_led_guilds(user)]
    return Quest.objects.filter(Q(created_by=user) | Q(guild__in=led)).distinct()


# ---------- Напредък на ученика ----------

def ordered_steps(quest):
    return sorted(quest.steps.all(), key=lambda step: (step.quest_step or 0, step.pk))


def approved_ids(student, missions):
    return set(Claim.objects.filter(student=student, status=Claim.Status.APPROVED, mission__in=missions)
               .values_list("mission_id", flat=True))


def progress(student, quest):
    """(стъпките по ред, потвърдените, текущата отключена стъпка или None, ако е завършен)."""
    steps = ordered_steps(quest)
    done = approved_ids(student, steps)
    current = next((step for step in steps if step.pk not in done), None)
    return steps, done, current


def locked_ids(student, quests=None):
    """Мисиите от куестове, които ученикът още не може да заяви (предишната стъпка не е потвърдена)."""
    quests = list(quests if quests is not None else Quest.objects.filter(is_active=True).prefetch_related("steps"))
    all_steps = [step for quest in quests for step in quest.steps.all()]
    done = approved_ids(student, all_steps)
    locked = set()
    for quest in quests:
        steps = ordered_steps(quest)
        first_open = next((index for index, step in enumerate(steps) if step.pk not in done), len(steps))
        locked |= {step.pk for step in steps[first_open + 1:] if step.pk not in done}
    return locked


def why_locked(student, mission):
    """Защо стъпката още не може да се заяви; празно – може."""
    if not mission.quest_id or not mission.quest.is_active:
        return ""
    steps, done, current = progress(student, mission.quest)
    if mission.pk in done or current is None or current.pk == mission.pk:
        return ""
    return f"Това е стъпка {mission.quest_step} от куеста „{mission.quest}“. Първо завърши стъпка {current.quest_step}."


# ---------- Награда накрая ----------

def complete_if_done(student, mission, reviewer, now=None):
    """Вика се след потвърдена заявка: ако това е последната стъпка, ученикът получава наградата на куеста."""
    from badges.models import StudentBadge
    from economy.services import award_xp

    quest = mission.quest
    if quest is None or not quest.is_active:
        return None
    steps, done, current = progress(student, quest)
    if current is not None or QuestCompletion.objects.filter(quest=quest, student=student).exists():
        return None
    with transaction.atomic():
        completion = QuestCompletion.objects.create(quest=quest, student=student)
        if quest.reward_xp:
            award_xp(student, quest.reward_xp, reason=f"Куест „{quest.title}“ (бонус накрая)"[:255],
                     created_by=reviewer, now=now, is_bonus=False)
            completion.xp_entry = student.xp_transactions.order_by("-pk").first()
        badge = quest.reward_badge
        if badge and badge.is_active:
            completion.badge_award, _ = StudentBadge.objects.get_or_create(
                student=student, badge=badge, defaults={"given_by": reviewer, "note": f"Куест „{quest.title}“"[:200]})
        completion.save(update_fields=["xp_entry", "badge_award"])
    notify(student, Notification.Kind.QUEST,
           f"Завърши куеста „{quest.title}“! +{quest.reward_xp} XP бонус.", link=reverse("quest_detail", args=[quest.pk]))
    return completion


def undo_completion(student, mission, actor, why):
    """При отменено потвърждение по стъпка: наградата на завършения куест се връща."""
    from economy.services import _undo_xp

    if not mission.quest_id:
        return
    completion = QuestCompletion.objects.filter(quest_id=mission.quest_id, student=student).first()
    if completion is None:
        return
    entry = completion.xp_entry
    if entry is not None and not hasattr(entry, "reversal"):
        _undo_xp(entry, actor, why)
    if completion.badge_award_id:
        completion.badge_award.delete()
    completion.delete()


def check_claim(student, mission):
    """Проверката при заявка: заключена стъпка не се заявява."""
    reason = why_locked(student, mission)
    if reason:
        raise GameRuleError(reason)
