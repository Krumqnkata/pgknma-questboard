"""
Предизвикателства между гилдиите.

Напредъкът се смята от вече записаното: потвърдените заявки или движенията на XP на
членовете (основната гилдия, както в класацията) в дните на предизвикателството.
Когато периодът свърши, всеки член на успяла гилдия получава наградата в XP – веднъж,
при първото отваряне на сайта след края (questboard/upkeep.py).
"""
from datetime import datetime, time, timedelta

from django.db import transaction
from django.db.models import Count, Q, Sum
from django.urls import reverse
from django.utils import timezone

from accounts.guilds import student_led_guilds
from accounts.models import Guild, User
from notifications.models import Notification
from notifications.services import notify

from .models import ChallengeResult, Claim, GuildChallenge


def _moment(day, end=False):
    moment = datetime.combine(day + timedelta(days=1) if end else day, time.min)
    return timezone.make_aware(moment)


def guilds_of(challenge):
    return [challenge.guild] if challenge.guild_id else list(Guild.objects.order_by("name"))


def values(challenge):
    """{гилдия: събрано} за периода на предизвикателството."""
    start, end = _moment(challenge.starts_on), _moment(challenge.ends_on, end=True)
    members = Q(role=User.Role.STUDENT, is_active=True)
    if challenge.goal == GuildChallenge.Goal.MISSIONS:
        rows = (Claim.objects.filter(status=Claim.Status.APPROVED, reviewed_at__gte=start, reviewed_at__lt=end,
                                     student__role=User.Role.STUDENT)
                .values("student__guild").annotate(total=Count("id")))
        totals = {row["student__guild"]: row["total"] for row in rows}
    else:
        rows = (User.objects.filter(members).filter(xp_transactions__created_at__gte=start,
                                                   xp_transactions__created_at__lt=end)
                .values("guild").annotate(total=Sum("xp_transactions__amount")))
        totals = {row["guild"]: max(row["total"] or 0, 0) for row in rows}
    return {guild: totals.get(guild.pk, 0) for guild in guilds_of(challenge)}


def is_running(challenge, today=None):
    today = today or timezone.localdate()
    return challenge.starts_on <= today <= challenge.ends_on


def can_cancel(user, challenge):
    """Отменя се, докато не е приключило: от автора, администратора и учителя отговорник на гилдията."""
    if challenge.settled_at:
        return False
    if user.is_admin_role or challenge.created_by_id == user.pk:
        return True
    return bool(challenge.guild_id) and challenge.guild.leaders.filter(pk=user.pk).exists()


def can_create_for(user):
    """За кои гилдии може да задава: учителят – за всички (или за една), ръководителят – само за своята."""
    if user.is_teacher or user.is_admin_role:
        return None  # всички
    return student_led_guilds(user)


def settle(challenge, now=None):
    """Раздава наградите на приключило предизвикателство. Връща колко ученици са наградени."""
    from economy.services import award_xp

    with transaction.atomic():
        challenge = GuildChallenge.objects.select_for_update().get(pk=challenge.pk)
        if challenge.settled_at:
            return 0
        rewarded = 0
        for guild, value in values(challenge).items():
            succeeded = value >= challenge.target
            count = 0
            if succeeded and challenge.reward_xp:
                for student in User.objects.filter(guild=guild, role=User.Role.STUDENT, is_active=True):
                    award_xp(student, challenge.reward_xp, reason=f"Предизвикателство „{challenge.title}“"[:255],
                             created_by=challenge.created_by, now=now)
                    notify(student, Notification.Kind.CHALLENGE,
                           f"Гилдията ти изпълни „{challenge.title}“: +{challenge.reward_xp} XP!", link=reverse("guild_list"))
                    count += 1
            ChallengeResult.objects.create(challenge=challenge, guild=guild, value=value, succeeded=succeeded,
                                           rewarded=count)
            rewarded += count
        challenge.settled_at = timezone.now()
        challenge.save(update_fields=["settled_at"])
    return rewarded


def settle_finished(today=None):
    """Всички приключили, още ненаградени предизвикателства."""
    today = today or timezone.localdate()
    return sum(settle(challenge) for challenge in GuildChallenge.objects.filter(ends_on__lt=today, settled_at__isnull=True))
