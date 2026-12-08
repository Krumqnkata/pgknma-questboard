"""Помощни функции за тестовете – създават потребители и мисии с минимум код."""
from datetime import timedelta

from django.utils import timezone

from accounts.models import Guild, SchoolClass, User
from missions.models import Mission

PASSWORD = "TaynaParola123"


def make_teacher(email="uchitel@example.com"):
    return User.objects.create_user(email, PASSWORD, role=User.Role.TEACHER, first_name="Учител")


def make_student(email="uchenik@example.com", nickname="Феникс", guild_name="Техничари"):
    school_class, _ = SchoolClass.objects.get_or_create(name="11А")
    return User.objects.create_user(
        email, PASSWORD, role=User.Role.STUDENT, nickname=nickname,
        school_class=school_class, guild=Guild.objects.get(name=guild_name),
    )


def make_mission(teacher, title="Мисия", xp=50, days=7, **fields):
    defaults = {
        "description": "Описание", "criteria": "Критерий",
        "guild": Guild.objects.get(name="Техничари"),
        "deadline": timezone.now() + timedelta(days=days),
    }
    defaults.update(fields)
    return Mission.objects.create(title=title, xp=xp, created_by=teacher, **defaults)


def app(path):
    """Адрес от API-то на уеб приложението: app("missions/5/") → "/api/app/missions/5/"."""
    return f"/api/app/{path}"


class AppClientMixin:
    """
    За тестове на API-то на уеб приложението (api/app/):
        self.as_user(student)
        data = self.get_ok("home/")
        self.post_ok("shop/3/buy/")                   → съобщението при успех
        self.post_fails("shop/3/buy/", text="монети")  → проверява грешката
    Формите се пращат като multipart (както ги праща браузърът), а простите действия като JSON.
    """

    def as_user(self, user):
        self.client.force_login(user)
        return user

    def get_ok(self, path):
        response = self.client.get(app(path))
        self.assertEqual(response.status_code, 200, getattr(response, "data", response.content))
        return response.json()

    def post(self, path, data=None, form=False):
        if form:
            return self.client.post(app(path), data or {})
        return self.client.post(app(path), data or {}, content_type="application/json")

    def post_ok(self, path, data=None, form=False):
        response = self.post(path, data, form)
        self.assertEqual(response.status_code, 200, response.json())
        return response.json()

    def post_fails(self, path, data=None, form=False, text="", status=400):
        response = self.post(path, data, form)
        self.assertEqual(response.status_code, status, response.json())
        if text:
            self.assertIn(text, response.json()["detail"])
        return response.json()
