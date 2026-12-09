"""
Гилдии „от ученици за ученици“: какво могат учениците ръководители.

Администраторът избира до трима ученици ръководители за гилдия (Guild.student_leaders).
Те могат:
- да предлагат мисии за гилдията; учител ги превръща в мисия или ги отказва;
- да правят първа проверка на заявките по мисиите на гилдията („изглежда добре“ или
  „липсва нещо“ с коментар). Това е само съвет: XP и монети идват едва след решение
  на учител, затова приятели не могат да си дават точки един на друг.
Собствената си заявка (или тази на отбора си) ученикът не проверява.
"""
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from accounts.guilds import student_led_guilds
from accounts.models import Guild
from notifications.models import Notification
from notifications.services import notify

from .errors import GameRuleError
from .models import Claim, MissionProposal
from .services import claims_to_decide

MAX_PENDING_PROPOSALS = 5  # чакащи предложения от един ученик наведнъж


def leads(user, guild):
    return any(item.pk == guild.pk for item in student_led_guilds(user))


# ---------- Първа проверка на заявки ----------

def claims_for_leader(user, guild):
    """Чакащите заявки по мисиите на гилдията без тези на самия ученик и на отбора му."""
    if not leads(user, guild):
        return Claim.objects.none()
    # Домашните са без гилдия, затова не влизат тук.
    return (claims_to_decide().filter(mission__guild=guild)
            .exclude(student=user).exclude(team__student=user).distinct())


def can_peer_check(user, claim):
    guild = claim.mission.guild
    return guild is not None and claims_for_leader(user, guild).filter(pk=claim.pk).exists()


def peer_check(user, claim, verdict, comment=""):
    if verdict not in Claim.PeerVerdict.values:
        raise GameRuleError("Изберете „изглежда добре“ или „липсва нещо“.")
    if not can_peer_check(user, claim):
        raise GameRuleError("Можете да проверявате само чакащи заявки по мисиите на гилдията си, и то не своите.")
    comment = (comment or "").strip()
    if verdict == Claim.PeerVerdict.MISSING and len(comment) < 3:
        raise GameRuleError("Напишете какво липсва, за да знае учителят.")
    Claim.objects.filter(pk=claim.pk).update(peer_verdict=verdict, peer_comment=comment[:300],
                                             peer_checked_by=user, peer_checked_at=timezone.now())


def peer_check_json(claim):
    """Първата проверка, както я вижда учителят. None – още няма."""
    if not claim.peer_verdict:
        return None
    return {"verdict": claim.peer_verdict, "label": claim.get_peer_verdict_display(), "comment": claim.peer_comment,
            "by": claim.peer_checked_by.nickname if claim.peer_checked_by else ""}


# ---------- Предложения за мисии ----------

def propose(user, guild, title, description, criteria):
    if not leads(user, guild):
        raise GameRuleError("Само учениците ръководители на гилдията могат да предлагат мисии за нея.")
    waiting = MissionProposal.objects.filter(student=user, status=MissionProposal.Status.PENDING).count()
    if waiting >= MAX_PENDING_PROPOSALS:
        raise GameRuleError(f"Имате {waiting} предложения, които чакат учител. Изчакайте отговор.")
    return MissionProposal.objects.create(guild=guild, student=user, title=title.strip(),
                                          description=description.strip(), criteria=criteria.strip())


def proposals_for(teacher):
    """
    Чакащите предложения, на които учителят може да отговори: за гилдиите, за които
    отговаря, и за гилдиите без учител отговорник. Администраторът вижда всички.
    """
    pending = MissionProposal.objects.filter(status=MissionProposal.Status.PENDING).select_related("guild", "student")
    if teacher.is_admin_role:
        return pending
    if not teacher.is_teacher:
        return pending.none()
    without_teacher = Guild.objects.exclude(leaders__is_active=True, leaders__role="teacher")
    return pending.filter(Q(guild__leaders=teacher) | Q(guild__in=without_teacher)).distinct()


def can_answer(teacher, proposal):
    return proposals_for(teacher).filter(pk=proposal.pk).exists()


def _answer(teacher, proposal, status, answer="", mission=None):
    if not can_answer(teacher, proposal):
        raise GameRuleError("Това предложение вече е решено или не е за ваша гилдия.")
    proposal.status, proposal.answer, proposal.mission = status, answer[:300], mission
    proposal.answered_by, proposal.answered_at = teacher, timezone.now()
    proposal.save(update_fields=["status", "answer", "mission", "answered_by", "answered_at"])


def decline_proposal(teacher, proposal, reason):
    reason = (reason or "").strip()
    if len(reason) < 3:
        raise GameRuleError("Напишете защо отказвате, за да може ученикът да предложи нещо друго.")
    _answer(teacher, proposal, MissionProposal.Status.DECLINED, reason)
    notify(proposal.student, Notification.Kind.PROPOSAL,
           f"Предложението „{proposal.title}“ не стана мисия: {reason}", link=reverse("guild_lead", args=[proposal.guild_id]))


def accept_proposal(teacher, proposal, mission):
    """Вика се, когато учителят публикува мисията, направена от предложението."""
    _answer(teacher, proposal, MissionProposal.Status.ACCEPTED, mission=mission)
    notify(proposal.student, Notification.Kind.PROPOSAL,
           f"Предложението ти „{proposal.title}“ стана мисия!", link=reverse("mission_detail", args=[mission.pk]))


def proposal_json(proposal):
    return {"id": proposal.pk, "title": proposal.title, "description": proposal.description,
            "criteria": proposal.criteria, "status": proposal.status, "status_label": proposal.get_status_display(),
            "answer": proposal.answer, "guild": {"id": proposal.guild_id, "name": proposal.guild.name,
                                                 "icon": proposal.guild.icon},
            "by": proposal.student.nickname, "mission_id": proposal.mission_id,
            "created_at": proposal.created_at.isoformat()}
