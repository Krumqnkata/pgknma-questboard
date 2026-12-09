"""
Стената на гилдията: потвърдените заявки, които ученикът сам е избрал да покаже.

- Вижда се от членовете на гилдията (основна или втора) и от учителите.
- Съгилдийците реагират („Браво“, „Супер“, „Идея“), но не на своята публикация.
- Учениците ръководители на гилдията, учителите и администраторът скриват
  публикация с причина; ученикът я вижда в известие. Своята ученикът маха сам.
"""
from django.urls import reverse

from accounts.guilds import student_led_guilds
from notifications.models import Notification
from notifications.services import notify

from .errors import GameRuleError
from .models import Claim, WallReaction


def can_view(user, guild):
    return user.is_teacher or user.is_admin_role or guild.pk in user.guild_ids


def can_moderate(user, guild):
    if user.is_teacher or user.is_admin_role:
        return True
    return any(item.pk == guild.pk for item in student_led_guilds(user))


def posts(guild, limit=40):
    return (Claim.objects.filter(mission__guild=guild, status=Claim.Status.APPROVED, on_wall=True,
                                 wall_hidden_reason="", captain__isnull=True)
            .select_related("student", "student__guild", "student__shown_title", "student__shown_frame", "mission")
            .prefetch_related("files", "team__student", "reactions")
            .order_by("-reviewed_at")[:limit])


def visible_post(claim):
    return claim.on_wall and claim.status == Claim.Status.APPROVED and not claim.wall_hidden_reason


def can_see_post(user, claim):
    """За файловете към публикацията (web/views/evidence.py)."""
    guild = claim.mission.guild
    return guild is not None and visible_post(claim) and can_view(user, guild)


def react(user, claim, kind):
    """Слага или маха реакция. Връща True, ако реакцията вече е сложена."""
    guild = claim.mission.guild
    if kind not in WallReaction.Kind.values:
        raise GameRuleError("Непозната реакция.")
    if not (user.is_student and guild and guild.pk in user.guild_ids and visible_post(claim)):
        raise GameRuleError("Реагират само членовете на гилдията.")
    if claim.student_id == user.pk:
        raise GameRuleError("На своята публикация не реагираш.")
    reaction, created = WallReaction.objects.get_or_create(claim=claim, user=user, kind=kind)
    if not created:
        reaction.delete()
    return created


def hide(user, claim, reason):
    guild = claim.mission.guild
    reason = (reason or "").strip()
    if guild is None or not can_moderate(user, guild):
        raise GameRuleError("Скриват ръководителите на гилдията и учителите.")
    if len(reason) < 3:
        raise GameRuleError("Напишете защо скривате публикацията.")
    Claim.objects.filter(pk=claim.pk).update(wall_hidden_reason=reason[:200], wall_hidden_by=user)
    notify(claim.student, Notification.Kind.UNDONE,
           f"Публикацията ти за „{claim.mission.title}“ е скрита от стената: {reason[:150]}",
           link=reverse("mission_detail", args=[claim.mission_id]))


def remove_own(user, claim):
    if claim.student_id != user.pk:
        raise GameRuleError("Можеш да махнеш само своя публикация.")
    Claim.objects.filter(pk=claim.pk).update(on_wall=False)
