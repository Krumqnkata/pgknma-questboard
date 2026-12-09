"""
Полето „код“ на гилдията става „икона“: стойността е името на иконата в сайта.
Така може да има повече гилдии от иконите, а цветът е отделно поле.
"""
from django.db import migrations, models

ICONS = {"helpers": "shield", "artists": "brush", "techies": "wrench", "athletes": "bolt", "organizers": "users"}


def to_icons(apps, schema_editor):
    Guild = apps.get_model("accounts", "Guild")
    for code, icon in ICONS.items():
        Guild.objects.filter(icon=code).update(icon=icon)


def to_codes(apps, schema_editor):
    Guild = apps.get_model("accounts", "Guild")
    for code, icon in ICONS.items():
        Guild.objects.filter(icon=icon).update(icon=code)


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0013_guild_colors"),
    ]

    operations = [
        migrations.RenameField(model_name="guild", old_name="code", new_name="icon"),
        migrations.AlterField(
            model_name="guild",
            name="icon",
            field=models.CharField(choices=[
                ("shield", "Щит"), ("brush", "Четка"), ("wrench", "Гаечен ключ"), ("bolt", "Мълния"),
                ("users", "Хора"), ("leaf", "Листо"), ("book", "Книга"), ("music", "Нота"), ("flask", "Колба"),
                ("globe", "Глобус"), ("camera", "Камера"), ("puzzle", "Пъзел"), ("heart", "Сърце"),
            ], default="shield", max_length=12, verbose_name="икона"),
        ),
        migrations.RunPython(to_icons, to_codes),
    ]
