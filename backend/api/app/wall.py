"""Стената на гилдията в сайта. Правилата са в missions/wall.py."""
from django.shortcuts import get_object_or_404

from accounts.models import Guild
from missions.errors import GameRuleError
from missions.models import Claim, WallReaction
from missions.wall import can_moderate, can_view, hide, posts, react, remove_own

from .common import STUDENT, TEACHER, done, endpoint, file_list, guild_json, iso, problem, student_card


def post_json(claim, user):
    mine = {reaction.kind for reaction in claim.reactions.all() if reaction.user_id == user.pk}
    counts = {}
    for reaction in claim.reactions.all():
        counts[reaction.kind] = counts.get(reaction.kind, 0) + 1
    return {
        "id": claim.pk, "student": student_card(claim.student), "team": [item.student.nickname for item in claim.team.all()],
        "mission": {"id": claim.mission_id, "title": claim.mission.title, "xp": claim.mission.xp},
        "evidence": claim.evidence, "files": file_list(claim.files.all()), "at": iso(claim.reviewed_at),
        "is_mine": claim.student_id == user.pk,
        "reactions": [{"kind": kind, "label": label, "count": counts.get(kind, 0), "mine": kind in mine}
                      for kind, label in WallReaction.Kind.choices],
    }


@endpoint(["GET"], roles=[STUDENT, TEACHER])
def guild_wall(request, pk):
    guild = get_object_or_404(Guild, pk=pk)
    if not can_view(request.user, guild):
        return problem("Стената виждат членовете на гилдията.", code=403)
    return done(guild=guild_json(guild), can_moderate=can_moderate(request.user, guild),
                can_react=request.user.is_student, posts=[post_json(claim, request.user) for claim in posts(guild)])


def _post(pk):
    return get_object_or_404(Claim.objects.select_related("mission", "mission__guild", "student"), pk=pk)


@endpoint(["POST"], roles=[STUDENT])
def wall_react(request, pk):
    try:
        react(request.user, _post(pk), str(request.data.get("kind", "")))
    except GameRuleError as error:
        return problem(error)
    return done()


@endpoint(["POST"], roles=[STUDENT, TEACHER])
def wall_hide(request, pk):
    try:
        hide(request.user, _post(pk), str(request.data.get("reason", "")))
    except GameRuleError as error:
        return problem(error)
    return done("Публикацията е скрита. Ученикът ще види причината.")


@endpoint(["POST"], roles=[STUDENT])
def wall_remove(request, pk):
    try:
        remove_own(request.user, _post(pk))
    except GameRuleError as error:
        return problem(error)
    return done("Махнато от стената.")
