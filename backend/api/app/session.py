"""
Вход, изход, смяна на паролата и данните, нужни на всяка страница
(кой е влязъл, името и логото на училището, броячите в менюто).
Тук са и публичните страници: началната за гости, условията и поверителността.
"""
from django.conf import settings
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.models import AnonymousUser
from django.contrib.auth.forms import PasswordChangeForm
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.middleware.csrf import get_token
from rest_framework.authentication import SessionAuthentication

from accounts.colors import guild_style
from accounts.forms import LoginForm
from accounts.guilds import student_led_guilds
from accounts.models import Guild, User
from economy.models import GameSettings, XPTransaction
from economy.services import pending_claims_for
from missions.models import Claim
from questboard.upkeep import run_if_due
from missions.services import missions_for_student
from notifications.services import unread_count
from web.blog import school_board
from web.models import SitePage
from web.page_text import page_blocks

from .common import avatar, done, endpoint, guild_json, iso, problem
from .forms import form_errors, form_schema


def school_info():
    """Името, логото и имейлът на училището от „Настройки на играта“."""
    rules = GameSettings.load()
    logo_url = None
    if rules.school_logo:
        # ?v=… се сменя при всяка промяна на настройките: браузърът взима новото лого.
        logo_url = f"{reverse('school_logo')}?v={int(rules.updated_at.timestamp())}"
    return {"name": rules.school_name, "logo_url": logo_url, "email": rules.contact_email}


def theme_for(user):
    """Цветът на сайта: на основната гилдия на ученика, на учителите или на администратора."""
    if not user.is_authenticated:
        return ""
    if user.is_student:
        return f"guild-{user.guild_id}" if user.guild_id else ""
    return user.role


def user_json(user):
    if not user.is_authenticated:
        return None
    data = {
        "id": user.pk,
        "email": user.email,
        "name": user.get_full_name(),
        "role": user.role,
        "role_label": user.get_role_display(),
        "is_staff": user.is_staff,
        "must_change_password": user.must_change_password,
        "theme": theme_for(user),
    }
    if user.is_student:
        data.update({
            "nickname": user.nickname,
            "school_class": str(user.school_class or ""),
            "guild_id": user.guild_id,
            "second_guild_id": user.second_guild_id,
            "guilds": [guild_json(guild) for guild in user.guilds],
            "title": user.shown_title.name if user.shown_title_id else None,
            "avatar": avatar(user),
            "leads": [guild.pk for guild in student_led_guilds(user)],  # гилдиите, които води
        })
    return data


def session_json(request):
    user = request.user
    counts = {}
    rules = GameSettings.load()
    extra = {}
    if user.is_authenticated and user.is_teacher:
        counts["review"] = pending_claims_for(user).count()
    if user.is_authenticated and user.is_student:
        counts["notifications"] = unread_count(user)
        if student_led_guilds(user):  # ученик ръководител: заявките, които чакат него
            counts["lead"] = pending_claims_for(user).count()
    if user.is_authenticated and (user.is_teacher or user.is_admin_role or "lead" in counts):
        extra["review_comments"] = rules.review_comment_list()  # готовите коментари при проверка
    return {
        "user": user_json(user),
        "school": school_info(),
        "assistant_enabled": rules.assistant_enabled,
        "guild_styles": [guild_style(guild) for guild in Guild.objects.all()],  # цветовете на всяка гилдия
        "counts": counts,
        "time_zone": settings.TIME_ZONE,
        # за довършване на имейла при вход (pages/Login.jsx); нужни са само преди вход
        "email_domains": [] if user.is_authenticated else rules.email_domain_list(),
        **extra,
    }


@endpoint(["GET"], public=True)
def session(request):
    """Кой е влязъл и данните за менюто. Браузърът го пита при всяко отваряне и след всяко действие."""
    run_if_due()  # повторенията на мисиите и наградите от предизвикателствата (questboard/upkeep.py)
    get_token(request._request)  # слага бисквитката с CSRF ключа, който браузърът праща при всяко действие
    return done(**session_json(request))


@endpoint(["POST"], public=True)
def login_view(request):
    """
    Вход с имейл и парола. Ползва същата форма като администрацията (accounts/forms.py),
    затова и тук входът спира временно след много грешни пароли.
    """
    SessionAuthentication().enforce_csrf(request)  # защита и за входа, не само за влезлите
    data = {"username": request.data.get("email", ""), "password": request.data.get("password", "")}
    form = LoginForm(request._request, data=data)
    if not form.is_valid():
        if form.locked_minutes:
            message = f"Твърде много неуспешни опити за вход. Опитайте отново след {form.locked_minutes} мин."
        else:
            message = "Грешен имейл или парола. Проверете и опитайте отново."
        return problem(message, locked_minutes=form.locked_minutes)
    login(request._request, form.get_user())
    request.user = form.get_user()  # DRF помни потребителя отпреди входа; казваме му новия
    return done(**session_json(request))


@endpoint(["POST"])
def logout_view(request):
    logout(request._request)
    request.user = AnonymousUser()
    return done("Излязохте.", **session_json(request))


@endpoint(["GET", "POST"])
def password_change(request):
    """Смяна на паролата. Задължителна след първия вход с временна парола (accounts/middleware.py)."""
    user = request.user
    form = PasswordChangeForm(user, request.POST if request.method == "POST" else None)
    if request.method == "GET":
        return done(form=form_schema(form))
    if not form.is_valid():
        return form_errors(form)
    form.save()
    update_session_auth_hash(request._request, form.user)  # входът остава след смяната
    if user.must_change_password:
        user.must_change_password = False
        user.save(update_fields=["must_change_password"])
    return done("Паролата е сменена.", **session_json(request))


# ---------- Публични страници ----------

@endpoint(["GET"], public=True)
def landing(request):
    """Началната страница за гости. Само общи числа, без лични данни."""
    mission = missions_for_student().order_by("-created_at").first()
    rules = GameSettings.load()
    return done(
        texts={"title": rules.landing_title, "text": rules.landing_text, "steps": rules.landing_steps()},
        mission={"title": mission.title, "guild": mission.guild.name if mission.guild else mission.subject,
                 "xp": mission.xp, "deadline": iso(mission.deadline)} if mission else None,
        guilds=[guild_json(guild) for guild in Guild.objects.all()],
        numbers={
            "missions": missions_for_student().count(),
            "students": User.objects.filter(role=User.Role.STUDENT, is_active=True).count(),
            "approved": Claim.objects.filter(status=Claim.Status.APPROVED).count(),
            "xp": XPTransaction.objects.aggregate(total=Sum("amount"))["total"] or 0,
        },
    )


@endpoint(["GET"], public=True)
def site_page(request, slug):
    """Условията за ползване и политиката за поверителност (пишат се от администрацията)."""
    page = get_object_or_404(SitePage, slug=slug)
    return done(title=page.title, updated_at=iso(page.updated_at), blocks=page_blocks(page.content, school_info()))


@endpoint(["GET"], public=True)
def blog(request):
    """Новини, предстоящи събития и песни за звънеца от блога на училището (web/blog.py)."""
    return done(**school_board(GameSettings.load()))
