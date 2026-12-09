"""
Копиране и повтаряне на мисии.

Повтарящата се мисия (Mission.repeat_weeks) не чака заявки завинаги: когато срокът
ѝ мине, се появява нова същата мисия със срок толкова седмици по-късно. Старата
остава с заявките си, а новата сочи към нея (repeat_of). Няма отделен процес по
часовник: проверката се прави при отваряне на сайта (questboard/upkeep.py).
"""
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .models import Mission

# Полетата, които се копират (без срока, автора и активността)
COPIED = ["kind", "title", "description", "criteria", "guild", "subject", "xp", "hints_allowed", "extensions_allowed",
          "is_group", "team_min", "team_max", "reward_badge", "reward_item", "repeat_weeks"]


def copy_values(mission):
    """Стойностите на мисията за нова мисия (формата „Копирай“ и следващото повторение)."""
    values = {name: getattr(mission, name) for name in COPIED}
    values["reviewers"] = list(mission.reviewers.values_list("pk", flat=True))
    values["school_classes"] = list(mission.school_classes.values_list("pk", flat=True))
    return values


def _next_round(mission, now):
    step = timedelta(weeks=mission.repeat_weeks)
    deadline = mission.deadline + step
    while deadline <= now:  # ако сайтът дълго не е отварян, срокът пак е в бъдещето
        deadline += step
    values = copy_values(mission)
    reviewers, classes = values.pop("reviewers"), values.pop("school_classes")
    copy = Mission.objects.create(**values, deadline=deadline, created_by=mission.created_by, repeat_of=mission)
    copy.reviewers.set(reviewers)
    copy.school_classes.set(classes)
    return copy


def renew_repeating(now=None):
    """Пуска следващото повторение на всяка повтаряща се мисия с изтекъл срок. Връща новите."""
    now = now or timezone.now()
    created = []
    due = Mission.objects.filter(repeat_weeks__gt=0, is_active=True, deadline__lt=now, next_round__isnull=True)
    for pk in due.values_list("pk", flat=True):
        with transaction.atomic():
            mission = Mission.objects.select_for_update().get(pk=pk)  # двама наведнъж не правят две копия
            if not Mission.objects.filter(repeat_of=mission).exists():
                created.append(_next_round(mission, now))
    return created

