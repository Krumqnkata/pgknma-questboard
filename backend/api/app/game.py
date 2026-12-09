"""
Играта: началната страница на ученика, проверката на заявки, магазинът,
наградите за предаване, класацията, профилът, известията и бонусите.
Правилата са в economy/services.py и badges/services.py.
"""
from dataclasses import asdict

from django.core.exceptions import ValidationError
from django.db.models import Case, Count, F, IntegerField, Q, Value, When
from django.shortcuts import get_object_or_404
from django.utils import timezone

from accounts.models import Guild, SchoolClass
from accounts.nicknames import change_nickname, next_change_at
from badges.models import StudentBadge
from badges.services import award_badges, badge_cards, give_badge, take_badge
from economy import leaderboard
from economy.awards import recent_awards
from economy.models import GameSettings, Privilege, Purchase, XPTransaction
from economy.services import (
    SELF_USED, active_privileges, approve_claim, bonus_left_this_week, buy_privilege, can_undo, give_bonus, is_unlocked,
    mark_purchase_used, owned_cosmetics, pending_claims_for, reject_claim, student_stats, undo_approval, undo_bonus,
    unused_purchases, wear,
)
from economy.words import coins_text
from missions.deadlines import apply_extensions, with_extension
from missions.leaders import peer_check_json
from missions.models import Claim, Mission
from missions.services import GameRuleError, missions_for_student
from notifications.models import Notification
from notifications.services import mark_all_read, recent_for
from web.cycle import first_steps, student_cycle, teacher_cycle
from web.forms import BadgeGiftForm, BonusForm

from .common import (
    ADMIN, STUDENT, TEACHER, avatar, claim_json, done, endpoint, full_name, guild_json, iso, mission_card, problem,
    student_card, student_for_teacher,
)
from .forms import form_errors, form_schema


def stats_json(stats):
    return {
        "xp": stats.xp,
        "level": stats.level.number if stats.level else 0,
        "level_title": stats.level.title if stats.level else "",
        "next_level": stats.next_level.number if stats.next_level else None,
        "xp_to_next_level": stats.xp_to_next_level,
        "progress_percent": stats.progress_percent,
        "coins": stats.coins,
        "coins_this_week": stats.coins_this_week,
        "weekly_limit": stats.weekly_limit,
        "streak": stats.streak,
    }


def cycle_json(cycle):
    """Следващата стъпка и кръгът на работа (web/cycle.py)."""
    return asdict(cycle)


def badge_json(card):
    return {"name": card.badge.name, "description": card.badge.description, "icon": card.badge.icon,
            "threshold": card.badge.threshold, "value": card.value, "earned": card.earned, "percent": card.percent}


# ---------- Начало (ученик) ----------

def suggested_missions(student, limit=4):
    """
    „Мисии за теб“: активни мисии без заявка от ученика,
    първо домашните и тези на неговите гилдии, после по най-близък срок.
    """
    return (missions_for_student(student)
            .exclude(claims__student=student)
            .annotate(
                own_guild=Case(When(kind=Mission.Kind.HOMEWORK, then=Value(0)),
                               When(guild_id__in=student.guild_ids, then=Value(0)), default=Value(1),
                               output_field=IntegerField()),
                done_count=Count("claims", filter=Q(claims__status=Claim.Status.APPROVED)),
            )
            .order_by("own_guild", "deadline")[:limit])


@endpoint(["GET"], roles=[STUDENT])
def home(request):
    student = request.user
    stats = student_stats(student)
    award_badges(student)  # ако администраторът е добавил нова значка, която ученикът вече е заслужил
    cards = badge_cards(student)
    # Ново ниво и нови значки се показват веднъж с голяма карта, после са прочетени.
    celebrations = list(student.notifications.filter(
        read_at__isnull=True,
        kind__in=[Notification.Kind.LEVEL_UP, Notification.Kind.BADGE, Notification.Kind.BONUS, Notification.Kind.REWARD],
    ).order_by("created_at"))
    if celebrations:
        student.notifications.filter(pk__in=[item.pk for item in celebrations]).update(read_at=timezone.now())
    suggested = apply_extensions(student, suggested_missions(student))
    claims = Claim.objects.filter(student=student).select_related("mission").prefetch_related("files").order_by(
        F("reviewed_at").desc(nulls_first=True), "-submitted_at")[:5]
    return done(
        stats=stats_json(stats),
        student_no=student.pk,
        cycle=cycle_json(student_cycle(student, stats, suggested)),
        first_steps=[asdict(step) for step in first_steps(student, stats)],
        suggested=[mission_card(mission) for mission in suggested],
        max_xp=GameSettings.load().max_xp_per_mission,
        badges=[badge_json(card) for card in cards],
        claims=[claim_json(claim) for claim in claims],
        xp_history=[{"amount": entry.amount, "reason": entry.reason, "at": iso(entry.created_at)}
                    for entry in student.xp_transactions.order_by("-created_at")[:5]],
        coin_history=[{"amount": entry.amount, "text": coins_text(entry.amount), "reason": entry.reason,
                       "at": iso(entry.created_at)} for entry in student.coin_transactions.order_by("-created_at")[:5]],
        celebrations=[{"kind": item.kind, "label": item.get_kind_display(), "text": item.text} for item in celebrations],
        awards=[{"student": student_card(award.student), "kind": award.kind, "text": award.text, "at": iso(award.at)}
                for award in recent_awards(6)],
    )


# ---------- Проверка на заявки (учител) ----------

@endpoint(["GET"], roles=[TEACHER])
def review_list(request):
    claims = list(with_extension(pending_claims_for(request.user)).select_related(
        "mission", "student__school_class", "peer_checked_by").prefetch_related(
        "files", "team__student__school_class").order_by("submitted_at"))
    return done(
        cycle=cycle_json(teacher_cycle(request.user, len(claims))),
        claims=[{
            **claim_json(claim),
            "mission": {"id": claim.mission_id, "title": claim.mission.title, "xp": claim.mission.xp,
                        "criteria": claim.mission.criteria, "is_group": claim.mission.is_group},
            "student": student_for_teacher(claim.student),
            "team": [student_for_teacher(member.student) for member in claim.team.all()],
            "is_extended": claim.is_extended,
            "peer": peer_check_json(claim),  # първа проверка от ученик ръководител
        } for claim in claims],
    )


@endpoint(["POST"], roles=[TEACHER])
def review_bulk(request):
    """Потвърждава избраните заявки наведнъж. Всяка минава през същата проверка на правата."""
    picked = [int(pk) for pk in request.data.get("claims", []) if str(pk).isdigit()]
    count, xp, problems = 0, 0, []
    for claim in Claim.objects.filter(pk__in=picked).select_related("mission", "student").order_by("submitted_at"):
        try:
            result = approve_claim(claim, request.user)
        except GameRuleError as error:
            problems.append(f"{claim.student.nickname}: {error}")
        else:
            count += 1
            xp += result.xp * (1 + result.team)
    if not count and not problems:
        return problem("Не сте избрали заявка.")
    message = f"Потвърдени: {count}. Учениците получават общо {xp} XP." if count else ""
    return done(message, problems=problems)


@endpoint(["POST"], roles=[TEACHER])
def review_claim(request, pk):
    """Потвърждава или отказва заявка, с коментар по желание."""
    claim = get_object_or_404(Claim.objects.select_related("mission", "student"), pk=pk)
    decision = request.data.get("decision")
    comment = str(request.data.get("comment", ""))[:500]
    nickname = claim.student.nickname
    try:
        if decision == "approve":
            result = approve_claim(claim, request.user, comment)
            coins = f" и {coins_text(result.coins)}" if result.coins else " (без монети, седмичният лимит е достигнат)"
            team = f" Същото получават и съотборниците ({result.team})." if result.team else ""
            message = f"Потвърдено: {nickname} получава {result.xp} XP{coins}.{team}"
            if result.new_level:
                message += f" {nickname} достигна {result.new_level}!"
        elif decision == "reject":
            reject_claim(claim, request.user, comment)
            message = f"Заявката на {nickname} е отказана. Ученикът може да я подаде отново."
        else:
            return problem("Невалидна заявка.")
    except GameRuleError as error:
        return problem(error)
    return done(message)


@endpoint(["POST"], roles=[TEACHER, ADMIN])
def claim_undo(request, pk):
    """Учителят отменя потвърждение, дадено по грешка: XP и монетите се връщат, заявката става отказана."""
    claim = get_object_or_404(Claim.objects.select_related("mission", "student"), pk=pk)
    try:
        undo_approval(request.user, claim, str(request.data.get("why", "")))
    except GameRuleError as error:
        return problem(error)
    return done(f"Потвърждението за {claim.student.nickname} е отменено.")


# ---------- Магазин (ученик) ----------

def privilege_json(item, stats, owned):
    left = item.left
    return {
        "id": item.pk,
        "code": item.code,
        "kind": item.kind,
        "name": item.name,
        "description": item.description,
        "price": item.price,
        "price_text": coins_text(item.price),
        "min_level": item.min_level,
        "frame": item.frame_style,
        "unlocked": is_unlocked(item, stats.level),
        "sold_out": item.is_sold_out,
        "left": left,
        "stock": item.stock,
        "owned": item.pk in owned,
        "sponsor": {"name": item.sponsor.name, "website": item.sponsor.website,
                    "logo": item.sponsor.logo.url if item.sponsor.logo else None} if item.sponsor else None,
        "handed_over_by": full_name(item.handed_over_by) if item.handed_over_by else None,
    }


@endpoint(["GET"], roles=[STUDENT])
def shop(request):
    student = request.user
    stats = student_stats(student)
    owned = {item.pk for item in owned_cosmetics(student)}
    items = [privilege_json(item, stats, owned) for item in active_privileges()]
    cosmetics = [item for item in items if item["kind"] in (Privilege.Kind.TITLE, Privilege.Kind.FRAME)]
    purchases = Purchase.objects.filter(student=student).select_related("privilege__responsible", "privilege__sponsor")
    return done(
        stats=stats_json(stats),
        me={"nickname": student.nickname, "avatar": avatar(student)},
        privileges=[item for item in items if item["kind"] == Privilege.Kind.PRIVILEGE],
        sponsor_rewards=[item for item in items if item["kind"] == Privilege.Kind.SPONSOR],
        # Първо отключените; сред тях и сред заключените: по ниво и цена.
        cosmetics=sorted(cosmetics, key=lambda item: (not item["unlocked"], item["min_level"], item["price"])),
        purchases=[{
            "id": purchase.pk,
            "name": purchase.privilege.name,
            "kind": purchase.privilege.kind,
            "is_cosmetic": purchase.privilege.is_cosmetic,
            "price_text": coins_text(purchase.price_paid) if purchase.price_paid else "от мисия",
            "purchased_at": iso(purchase.purchased_at),
            "used_at": iso(purchase.used_at),
            "handed_over_by": full_name(purchase.privilege.handed_over_by) if purchase.privilege.handed_over_by else "",
        } for purchase in purchases],
    )


@endpoint(["POST"], roles=[STUDENT])
def shop_buy(request, pk):
    privilege = get_object_or_404(Privilege, pk=pk)
    try:
        buy_privilege(request.user, privilege)
    except GameRuleError as error:
        return problem(error)
    if privilege.is_cosmetic:
        message = f"Купено: {privilege.name}. Вече се вижда в класацията, смени го от профила."
    elif privilege.kind == Privilege.Kind.SPONSOR:
        message = f"Купено: {privilege.name}. Виж в „Моите покупки“ от кого ще го получиш."
    elif privilege.code in SELF_USED:
        message = f"Купено: {privilege.name}. Използва се от страницата на мисията или домашната."
    else:
        message = f"Купено: {privilege.name}. Покажи го на учителя, когато го използваш."
    return done(message)


# ---------- Награди за предаване (учител) ----------

@endpoint(["GET"], roles=[TEACHER])
def purchase_list(request):
    purchases = unused_purchases(request.user).select_related("student__school_class", "privilege__sponsor")
    return done(purchases=[{
        "id": purchase.pk,
        "student": student_for_teacher(purchase.student),
        "name": purchase.privilege.name,
        "is_sponsor": purchase.privilege.kind == Privilege.Kind.SPONSOR,
        "sponsor": str(purchase.privilege.sponsor or ""),
        "purchased_at": iso(purchase.purchased_at),
    } for purchase in purchases])


@endpoint(["POST"], roles=[TEACHER])
def purchase_use(request, pk):
    purchase = get_object_or_404(Purchase.objects.select_related("student", "privilege"), pk=pk)
    try:
        mark_purchase_used(purchase, request.user)
    except GameRuleError as error:
        return problem(error)
    return done(f"{purchase.privilege.name} на {purchase.student.nickname} е отбелязан като използван.")


# ---------- Класация ----------

def ranking_row(row, me):
    data = {"rank": row.rank, "name": row.name, "xp": row.xp, "members": row.members, "average": row.average,
            "guild_id": row.guild_id, "icon": row.icon, "level": row.level.number if row.level else 0,
            "movement": row.movement}
    if row.user:
        data.update(student_card(row.user), is_me=row.user.pk == me.pk)
        data["name"] = row.user.nickname
    return data


@endpoint(["GET"], roles=[STUDENT, TEACHER])
def leaderboard_view(request):
    guild_id = request.GET.get("guild", "")
    class_id = request.GET.get("class", "")
    period = "week" if request.GET.get("period") == "week" else "all"
    tables = leaderboard.rankings(
        period,
        guild_id=int(guild_id) if guild_id.isdigit() else None,
        class_id=int(class_id) if class_id.isdigit() else None,
        limit=None,  # всички: за да намерим и мястото на ученика, ако не е в показаните
    )
    everyone = tables["students"]
    top = 100 if request.GET.get("top") == "100" else 10
    shown = everyone[:top]
    mine = None
    if request.user.is_student and not any(row.user.pk == request.user.pk for row in shown):
        mine = next((row for row in everyone if row.user.pk == request.user.pk), None)
    me = request.user
    return done(
        period=period,
        top=top,
        guilds=[ranking_row(row, me) for row in tables["guilds"]],
        classes=[ranking_row(row, me) for row in tables["classes"]],
        students=[ranking_row(row, me) for row in shown],
        my_row=ranking_row(mine, me) if mine else None,
        total_students=len(everyone),
        my_guild=me.guild.name if me.is_student and me.guild else None,
        filters={"guilds": [{"id": guild.pk, "name": guild.name} for guild in Guild.objects.all()],
                 "classes": [{"id": item.pk, "name": item.name} for item in SchoolClass.objects.all()]},
    )


# ---------- Профил ----------

@endpoint(["GET"], roles=[STUDENT, TEACHER, ADMIN])
def profile(request):
    user = request.user
    data = {"name": user.get_full_name(), "email": user.email, "role_label": user.get_role_display()}
    if user.is_student:
        cosmetics = list(owned_cosmetics(user))
        data.update(
            nickname=user.nickname,
            school_class=str(user.school_class or ""),
            guilds=[guild_json(guild) for guild in user.guilds],
            card=student_card(user),
            badges=[badge_json(card) for card in badge_cards(user) if card.earned],
            next_nickname_change=iso(next_change_at(user)),
            nickname_change_days=GameSettings.load().nickname_change_days,
            titles=[{"id": item.pk, "name": item.name} for item in cosmetics if item.kind == Privilege.Kind.TITLE],
            frames=[{"id": item.pk, "name": item.name} for item in cosmetics if item.kind == Privilege.Kind.FRAME],
            title_id=user.shown_title_id,
            frame_id=user.shown_frame_id,
        )
    elif user.is_teacher:
        data["led_guilds"] = [guild_json(guild) for guild in user.led_guilds.all()]
    return done(**data)


@endpoint(["POST"], roles=[STUDENT])
def profile_nickname(request):
    try:
        nickname = change_nickname(request.user, str(request.data.get("nickname", "")))
    except ValidationError as error:
        return problem(" ".join(error.messages))
    return done(f"Псевдонимът ти вече е „{nickname}“.")


@endpoint(["POST"], roles=[STUDENT])
def profile_look(request):
    """Външният вид в класациите: нова шарка на аватара, титла и рамка."""
    user = request.user
    action = request.data.get("action")
    if action == "avatar":
        user.avatar_seed += 1
        user.save(update_fields=["avatar_seed"])
        return done("Аватарът ти има нова шарка.")
    if action not in ("title", "frame"):
        return problem("Непознато действие.")
    chosen = str(request.data.get("id") or "")
    item = Privilege.objects.filter(pk=chosen).first() if chosen.isdigit() else None
    try:
        wear(user, item, kind=Privilege.Kind.TITLE if action == "title" else Privilege.Kind.FRAME)
    except GameRuleError as error:
        return problem(error)
    return done("Запазено.")


# ---------- Известия (ученик) ----------

@endpoint(["GET"], roles=[STUDENT])
def notifications(request):
    items = recent_for(request.user)  # зареждат се, докато още се знае кои са нови
    data = [{"id": item.pk, "kind": item.kind, "label": item.get_kind_display(), "text": item.text,
             "link": item.link, "created_at": iso(item.created_at), "is_read": item.is_read} for item in items]
    mark_all_read(request.user)  # отварянето на страницата ги прави прочетени
    return done(notifications=data)


# ---------- Бонус и значка (учител) ----------

@endpoint(["GET"], roles=[TEACHER, ADMIN])
def rewards(request):
    teacher = request.user
    rules = GameSettings.load()
    initial = {"student": request.GET.get("student")}
    bonuses = XPTransaction.objects.filter(created_by=teacher, is_bonus=True, amount__gt=0).select_related(
        "student", "reversal")[:10]
    awards = StudentBadge.objects.filter(given_by=teacher).select_related("student", "badge")[:10]
    badge_form = BadgeGiftForm(initial=initial)
    return done(
        bonus_form=form_schema(BonusForm(initial=initial)) if rules.bonus_max_xp else None,
        badge_form=form_schema(badge_form) if badge_form.fields["badge"].queryset.exists() else None,
        bonus_left=bonus_left_this_week(teacher),
        bonus_weekly_xp=rules.bonus_weekly_xp,
        undo_days=rules.undo_days,
        recent=[{
            "kind": "bonus", "id": entry.pk, "student": student_for_teacher(entry.student),
            "text": f"+{entry.amount} XP", "note": entry.reason, "at": iso(entry.created_at),
            "undone": hasattr(entry, "reversal"),
            "can_undo": can_undo(teacher, entry.created_by_id, entry.created_at) and not hasattr(entry, "reversal"),
        } for entry in bonuses] + [{
            "kind": "badge", "id": award.pk, "student": student_for_teacher(award.student),
            "text": f"Значка „{award.badge.name}“", "note": award.note, "at": iso(award.awarded_at), "undone": False,
            "can_undo": can_undo(teacher, award.given_by_id, award.awarded_at),
        } for award in awards],
    )


@endpoint(["POST"], roles=[TEACHER, ADMIN])
def reward_bonus(request):
    form = BonusForm(request.POST)
    if not form.is_valid():
        return form_errors(form)
    data = form.cleaned_data
    try:
        give_bonus(request.user, data["student"], data["xp"], data["reason"])
    except GameRuleError as error:
        return problem(error)
    return done(f"{data['student'].nickname} получи +{data['xp']} XP.")


@endpoint(["POST"], roles=[TEACHER, ADMIN])
def reward_badge(request):
    form = BadgeGiftForm(request.POST)
    if not form.is_valid():
        return form_errors(form)
    data = form.cleaned_data
    try:
        give_badge(request.user, data["student"], data["badge"], data["note"])
    except GameRuleError as error:
        return problem(error)
    return done(f"{data['student'].nickname} получи значката „{data['badge'].name}“.")


@endpoint(["POST"], roles=[TEACHER, ADMIN])
def reward_undo(request):
    """Отмяна на бонус или отнемане на значка, с причина, която ученикът вижда."""
    why = str(request.data.get("why", ""))
    pk = str(request.data.get("id", ""))
    pk = int(pk) if pk.isdigit() else 0
    try:
        if request.data.get("kind") == "bonus":
            entry = XPTransaction.objects.select_related("student").filter(pk=pk).first()
            if not entry:
                raise GameRuleError("Няма такъв бонус.")
            undo_bonus(request.user, entry, why)
            return done(f"Бонусът на {entry.student.nickname} е отменен.")
        award = StudentBadge.objects.select_related("student", "badge").filter(pk=pk).first()
        if not award:
            raise GameRuleError("Няма такава значка.")
        take_badge(request.user, award, why)
        return done(f"Значката „{award.badge.name}“ е отнета от {award.student.nickname}.")
    except GameRuleError as error:
        return problem(error)
