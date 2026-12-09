"""
Предизвикателствата между гилдиите в сайта: текущите с лентите на гилдиите,
последните приключили и формата за ново. Правилата са в missions/challenges.py.
"""
from django.shortcuts import get_object_or_404
from django.utils import timezone

from missions.challenges import can_cancel, can_create_for, is_running, values
from missions.models import GuildChallenge
from web.forms import ChallengeForm

from .common import LEADER, STUDENT, TEACHER, done, endpoint, full_name, guild_json, iso, problem
from .forms import form_errors, form_schema


def challenge_json(challenge, user):
    if challenge.settled_at:
        rows = [{"guild": guild_json(result.guild), "value": result.value, "succeeded": result.succeeded}
                for result in challenge.results.select_related("guild").order_by("-value")]
    else:
        rows = [{"guild": guild_json(guild), "value": value, "succeeded": value >= challenge.target}
                for guild, value in sorted(values(challenge).items(), key=lambda item: -item[1])]
    author = challenge.created_by
    return {
        "id": challenge.pk, "title": challenge.title, "goal": challenge.goal, "goal_label": challenge.get_goal_display(),
        "target": challenge.target, "guild": guild_json(challenge.guild), "reward_xp": challenge.reward_xp,
        "starts_on": challenge.starts_on.isoformat(), "ends_on": challenge.ends_on.isoformat(),
        "is_running": is_running(challenge), "settled_at": iso(challenge.settled_at),
        "author": author.nickname if author.is_student else full_name(author),
        "can_cancel": can_cancel(user, challenge), "rows": rows,
    }


@endpoint(["GET"], roles=[STUDENT, TEACHER])
def challenge_list(request):
    today = timezone.localdate()
    current = GuildChallenge.objects.filter(ends_on__gte=today).select_related("guild", "created_by").order_by("ends_on")
    finished = GuildChallenge.objects.filter(ends_on__lt=today).select_related("guild", "created_by")[:4]
    allowed = can_create_for(request.user)
    return done(
        current=[challenge_json(item, request.user) for item in current],
        finished=[challenge_json(item, request.user) for item in finished],
        can_create=allowed is None or bool(allowed),
    )


@endpoint(["GET", "POST"], roles=[TEACHER, LEADER])
def challenge_create(request):
    form = ChallengeForm(request.POST if request.method == "POST" else None,
                         instance=GuildChallenge(created_by=request.user), editor=request.user)
    if request.method == "GET":
        return done(form=form_schema(form))
    if not form.is_valid():
        return form_errors(form)
    challenge = form.save()
    return done(f"Предизвикателството „{challenge.title}“ започна.", id=challenge.pk)


@endpoint(["POST"], roles=[TEACHER, LEADER])
def challenge_cancel(request, pk):
    challenge = get_object_or_404(GuildChallenge, pk=pk)
    if not can_cancel(request.user, challenge):
        return problem("Предизвикателството отменя авторът му, докато не е приключило.", code=403)
    challenge.delete()
    return done("Предизвикателството е отменено.")
