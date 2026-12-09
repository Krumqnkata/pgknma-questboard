"""Адресите на API-то за уеб приложението: /api/app/... (виж __init__.py)."""
from django.urls import path

from . import game, guilds, leaders, missions, reports, session

urlpatterns = [
    # Вход и общи данни
    path("session/", session.session, name="app-session"),
    path("login/", session.login_view, name="app-login"),
    path("logout/", session.logout_view, name="app-logout"),
    path("password/", session.password_change, name="app-password"),
    path("landing/", session.landing, name="app-landing"),
    path("pages/<slug:slug>/", session.site_page, name="app-page"),
    path("blog/", session.blog, name="app-blog"),
    # Ученик: начало, известия, профил
    path("home/", game.home, name="app-home"),
    path("notifications/", game.notifications, name="app-notifications"),
    path("profile/", game.profile, name="app-profile"),
    path("profile/nickname/", game.profile_nickname, name="app-profile-nickname"),
    path("profile/look/", game.profile_look, name="app-profile-look"),
    # Мисии
    path("missions/", missions.mission_list, name="app-missions"),
    path("missions/new/", missions.mission_create, name="app-mission-create"),
    path("missions/<int:pk>/", missions.mission_detail, name="app-mission"),
    path("missions/<int:pk>/edit/", missions.mission_edit, name="app-mission-edit"),
    path("missions/<int:pk>/claim/", missions.mission_claim, name="app-mission-claim"),
    path("missions/<int:pk>/extend/", missions.mission_extend, name="app-mission-extend"),
    path("missions/<int:pk>/hint/", missions.mission_hint, name="app-mission-hint"),
    path("missions/<int:pk>/leave-team/", missions.team_leave, name="app-team-leave"),
    # Проверка на заявки (учител)
    path("review/", game.review_list, name="app-review"),
    path("review/bulk/", game.review_bulk, name="app-review-bulk"),
    path("claims/<int:pk>/review/", game.review_claim, name="app-claim-review"),
    path("claims/<int:pk>/undo/", game.claim_undo, name="app-claim-undo"),
    # Магазин, покупки, награди
    path("shop/", game.shop, name="app-shop"),
    path("shop/<int:pk>/buy/", game.shop_buy, name="app-shop-buy"),
    path("purchases/", game.purchase_list, name="app-purchases"),
    path("purchases/<int:pk>/use/", game.purchase_use, name="app-purchase-use"),
    path("rewards/", game.rewards, name="app-rewards"),
    path("rewards/bonus/", game.reward_bonus, name="app-reward-bonus"),
    path("rewards/badge/", game.reward_badge, name="app-reward-badge"),
    path("rewards/undo/", game.reward_undo, name="app-reward-undo"),
    path("leaderboard/", game.leaderboard_view, name="app-leaderboard"),
    # Гилдии и тестове
    path("guilds/", guilds.guild_list, name="app-guilds"),
    path("guilds/<int:pk>/main/", guilds.guild_main, name="app-guild-main"),
    path("guilds/<int:pk>/leave/", guilds.guild_leave, name="app-guild-leave"),
    path("guilds/<int:pk>/lead/", leaders.guild_lead, name="app-guild-lead"),
    path("guilds/<int:pk>/propose/", leaders.guild_propose, name="app-guild-propose"),
    path("claims/<int:pk>/peer/", leaders.claim_peer, name="app-claim-peer"),
    path("proposals/<int:pk>/decline/", leaders.proposal_decline, name="app-proposal-decline"),
    path("tests/start/", guilds.test_start, name="app-test-start"),
    path("tests/attempt/<int:pk>/", guilds.test_attempt, name="app-test-attempt"),
    path("tests/attempt/<int:pk>/left/", guilds.test_left, name="app-test-left"),
    path("tests/", guilds.test_list, name="app-tests"),
    path("tests/new/", guilds.test_create, name="app-test-create"),
    path("tests/<int:pk>/", guilds.test_edit, name="app-test-edit"),
    path("tests/<int:pk>/settings/", guilds.test_settings, name="app-test-settings"),
    path("tests/<int:pk>/questions/", guilds.question_add, name="app-question-add"),
    path("tests/<int:pk>/questions/draft/", guilds.question_draft, name="app-question-draft"),
    path("tests/<int:pk>/questions/<int:question>/", guilds.question_action, name="app-question-action"),
    path("tests/<int:pk>/open/", guilds.session_open, name="app-session-open"),
    path("tests/sessions/<int:pk>/", guilds.test_session, name="app-test-session"),
    path("tests/sessions/<int:pk>/action/", guilds.session_action, name="app-session-action"),
    # Справки
    path("reports/", reports.reports, name="app-reports"),
]
