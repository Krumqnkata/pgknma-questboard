"""
Общи помощници за API-то на уеб приложението: как изглеждат ученик, мисия,
заявка и файл в JSON, отговорите при успех и грешка и проверката на ролята.
"""
from functools import wraps

from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.utils.text import slugify
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from accounts.guilds import student_led_guilds
from accounts.models import User
from web.avatars import cells_for

STUDENT = User.Role.STUDENT
TEACHER = User.Role.TEACHER
ADMIN = User.Role.ADMIN
# Не е роля в базата: ученик, избран за ръководител на гилдия (accounts/guilds.py).
# Какво точно може за коя гилдия, се проверява в самото действие.
LEADER = "leader"


def has_role(user, roles):
    if user.role in roles:
        return True
    return LEADER in roles and bool(student_led_guilds(user))


# ---------- Отговори ----------

def done(message="", **data):
    """Успешно действие: съобщение за потребителя и данни (по желание)."""
    return Response({"message": message, **data})


def problem(message, code=status.HTTP_400_BAD_REQUEST, **data):
    """Действието не може да стане: ясно съобщение защо."""
    return Response({"detail": str(message), **data}, status=code)


def endpoint(methods, roles=None, public=False):
    """
    Декоратор за адрес от API-то:
        @endpoint(["GET"], roles=[STUDENT])
    roles: кои роли имат достъп (без roles: всеки влязъл потребител).
    public=True: и без вход (напр. началната страница за гости).
    """
    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if roles and not has_role(request.user, roles):
                return problem("Нямате достъп до тази страница.", status.HTTP_403_FORBIDDEN)
            return view(request, *args, **kwargs)

        wrapper = permission_classes([AllowAny] if public else [IsAuthenticated])(wrapper)
        # Тези адреси са само за нашия уеб клиент, затова не са в публичната документация (/api/docs/).
        drf_view = extend_schema(exclude=True)(api_view(methods)(wrapper))
        # Отговорите са с лични данни: не се пазят в кеша (и „Назад“ не показва стар въпрос от тест).
        return never_cache(drf_view)

    return decorator


# ---------- Дати и текст ----------

def iso(moment):
    """Дата и час в стандартен вид (ISO 8601). Браузърът ги показва на български."""
    return timezone.localtime(moment).isoformat() if moment else None


def full_name(user):
    """Истинското име: само за учители и администратори, никога в класациите."""
    return user.get_full_name() or user.email if user else ""


# ---------- Хора ----------

def avatar(user, frame_style=None):
    """
    Аватарът на ученика: кои квадратчета от шарката 5×5 са запълнени (web/avatars.py),
    цветът на гилдията и рамката. Рисува се в браузъра (frontend/src/components/Avatar.jsx).
    frame_style: друга рамка за преглед в магазина.
    """
    if frame_style is None:
        frame = getattr(user, "shown_frame", None)
        frame_style = frame.frame_style if frame else ""
    return {
        "cells": cells_for(user),
        "guild": getattr(user, "guild_id", None),  # номерът на гилдията – за цвета (класът guild-<номер>)
        "frame": slugify(frame_style or ""),
    }


def guild_json(guild):
    if guild is None:
        return None
    return {"id": guild.pk, "name": guild.name, "icon": guild.icon, "description": guild.description}


def student_card(user):
    """Ученик, както го виждат другите ученици: само псевдоним, аватар и титла."""
    return {
        "id": user.pk,
        "nickname": user.nickname,
        "title": user.shown_title.name if user.shown_title_id else None,
        "avatar": avatar(user),
        "guilds": [guild_json(guild) for guild in user.guilds],
    }


def student_for(viewer, user):
    """Ученик за учителя (с истинското име) или за ученик ръководител (само псевдоним)."""
    if viewer.is_student:
        return {"id": user.pk, "name": user.nickname, "nickname": user.nickname, "school_class": ""}
    return student_for_teacher(user)


def student_for_teacher(user):
    """Ученик за учителя: истинското име, псевдонимът и класът."""
    return {
        "id": user.pk,
        "name": user.get_full_name() or user.nickname,
        "nickname": user.nickname,
        "school_class": str(user.school_class or ""),
    }


# ---------- Мисии и заявки ----------

def file_list(files):
    """Файловете към заявка или мисия. Отварят се през web/views/evidence.py (с проверка на правата)."""
    return [{
        "id": item.pk,
        "name": item.original_name,
        "kind": item.kind,
        "kind_label": item.get_kind_display(),
        "size": item.size,
        "is_image": item.is_image,
        "url": item.get_absolute_url(),
    } for item in files]


def mission_card(mission, claim=None):
    """Кратко за мисия: за картите в списъците."""
    return {
        "id": mission.pk,
        "title": mission.title,
        "description": mission.description,
        "kind": mission.kind,
        "is_homework": mission.is_homework,
        "subject": mission.subject,
        "source": mission.source,
        "guild": guild_json(mission.guild),
        "xp": mission.xp,
        "deadline": iso(mission.deadline),
        "created_at": iso(mission.created_at),
        "is_group": mission.is_group,
        "team_min": mission.team_min,
        "team_max": mission.team_max,
        "has_reward": bool(mission.reward_badge_id or mission.reward_item_id),
        "repeat": mission.get_repeat_weeks_display() if mission.repeat_weeks else "",  # напр. „всяка седмица“
        "quest": {"id": mission.quest_id, "title": mission.quest.title, "step": mission.quest_step}
        if mission.quest_id else None,
        "is_extended": getattr(mission, "is_extended", False),
        "done_count": getattr(mission, "done_count", None),
        "claim": claim_status(claim),
    }


def claim_status(claim):
    if claim is None:
        return None
    return {"id": claim.pk, "status": claim.status, "status_label": claim.get_status_display()}


def claim_json(claim):
    """Заявка с доказателството и решението на учителя."""
    return {
        **claim_status(claim),
        "mission": {"id": claim.mission_id, "title": claim.mission.title},
        "evidence": claim.evidence,
        "files": file_list(claim.files.all()),
        "submitted_at": iso(claim.submitted_at),
        "reviewed_at": iso(claim.reviewed_at),
        # кой е решил: учител или ученик ръководител на гилдията (с псевдонима му)
        "reviewer": (f"{claim.reviewed_by.nickname} (ръководител)" if claim.reviewed_by and claim.reviewed_by.is_student
                     else "Учителят"),
        "review_comment": claim.review_comment,
    }
