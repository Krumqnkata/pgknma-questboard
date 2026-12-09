"""
Повече доставчици в падащото меню при вход. Старият кратък списък се заменя с
новия само ако администраторът не го е променял.
"""
from django.db import migrations, models

OLD = "pgknma.space\ngmail.com\nabv.bg\nyahoo.com\noutlook.com\nmail.bg\nhotmail.com\nicloud.com"
NEW = ("pgknma.space\nedu.mon.bg\ngmail.com\nabv.bg\nyahoo.com\noutlook.com\nhotmail.com\nlive.com\n"
       "mail.bg\ndir.bg\nicloud.com\nproton.me\ngmx.com\naol.com")


def longer_list(apps, schema_editor):
    apps.get_model("economy", "GameSettings").objects.filter(email_domains=OLD).update(email_domains=NEW)


def shorter_list(apps, schema_editor):
    apps.get_model("economy", "GameSettings").objects.filter(email_domains=NEW).update(email_domains=OLD)


class Migration(migrations.Migration):

    dependencies = [
        ("economy", "0027_email_domains"),
    ]

    operations = [
        migrations.AlterField(
            model_name="gamesettings",
            name="email_domains",
            field=models.TextField(
                blank=True, default=NEW, verbose_name="доставчици на имейл при вход",
                help_text="По един на ред, най-честият първи. При вход след „@“ има падащо меню с тях, а последната "
                          "опция „друг“ позволява домейнът да се напише на ръка. Празно: целият имейл се пише на ръка.",
            ),
        ),
        migrations.RunPython(longer_list, shorter_list),
    ]
