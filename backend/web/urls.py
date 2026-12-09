"""
Адресите на сайта.

Страниците са в уеб приложението (React). Всички адреси по-долу със spa
връщат една и съща HTML страница, а React показва нужната страница.
Имената (home, mission_detail, ...) остават, защото с тях сървърът прави
връзките в известията и в отговорите на асистента: reverse("mission_detail", args=[5]) → /missions/5/.
"""
from django.urls import path, re_path

from . import views
from .views.spa import spa

# Страници на уеб приложението: адрес → име
PAGES = [
    ("", "home"),
    ("login/", "login"),
    ("profile/", "profile"),
    ("notifications/", "notifications"),
    ("password/", "password_change"),
    ("terms/", "terms"),
    ("privacy/", "privacy"),
    # Мисии
    ("missions/", "mission_list"),
    ("missions/new/", "mission_create"),
    ("homework/new/", "homework_create"),
    ("missions/<int:pk>/", "mission_detail"),
    ("missions/<int:pk>/edit/", "mission_edit"),
    # Учител
    ("review/", "review_list"),
    ("purchases/", "purchase_list"),
    ("rewards/", "rewards"),
    ("reports/", "reports"),
    # Ученик
    ("shop/", "shop"),
    ("leaderboard/", "leaderboard"),
    ("assistant/", "assistant"),
    # Гилдии и тестове
    ("guilds/", "guild_list"),
    ("guilds/<int:pk>/lead/", "guild_lead"),
    ("guilds/<int:pk>/wall/", "guild_wall"),
    ("challenges/new/", "challenge_create"),
    ("portfolio/", "portfolio"),
    ("portfolio/certificate/", "certificate"),
    ("quests/", "quest_list"),
    ("quests/new/", "quest_create"),
    ("quests/<int:pk>/", "quest_detail"),
    ("quests/<int:pk>/edit/", "quest_edit"),
    ("tests/", "test_list"),
    ("tests/new/", "test_create"),
    ("tests/<int:pk>/", "test_edit"),
    ("tests/attempt/<int:pk>/", "test_attempt"),
    ("tests/sessions/<int:pk>/", "test_session"),
]

urlpatterns = [path(route, spa, name=name) for route, name in PAGES] + [
    # Файлове и картинки (с проверка на правата)
    path("school-logo/", views.school_logo, name="school_logo"),
    path("sponsor-logo/<str:name>", views.sponsor_logo, name="sponsor_logo"),
    path("mission-files/<int:pk>/", views.mission_file, name="mission_file"),
    path("evidence/<int:pk>/", views.evidence_file, name="evidence_file"),
    # Сайтът като приложение на телефона
    path("favicon.ico", views.favicon, name="favicon"),
    path("manifest.webmanifest", views.manifest, name="manifest"),
    path("sw.js", views.service_worker, name="service_worker"),
    path("offline/", views.offline, name="offline"),
    # Шегата за ботовете, които търсят WordPress (web/views/not_wordpress.py)
    re_path(r"^(?:wp-admin|wp-content|wp-includes|wp-json)(?:/(?P<rest>.*))?$", views.not_wordpress,
            name="not_wordpress"),
    re_path(r"^(?:wp-login\.php|wp-login/?|xmlrpc\.php|wp-config\.php)$", views.not_wordpress),
]
