"""
Най-честите доставчици най-отгоре: edu.mon.bg (профилите от МОН), abv.bg и gmail.com.
Списъкът се пренарежда само ако администраторът не го е променял.
"""
from django.db import migrations, models

BEFORE = ("pgknma.space\nedu.mon.bg\ngmail.com\nabv.bg\nyahoo.com\noutlook.com\nhotmail.com\nlive.com\n"
          "mail.bg\ndir.bg\nicloud.com\nproton.me\ngmx.com\naol.com")
AFTER = ("edu.mon.bg\nabv.bg\ngmail.com\npgknma.space\nyahoo.com\noutlook.com\nhotmail.com\nlive.com\n"
         "mail.bg\ndir.bg\nicloud.com\nproton.me\ngmx.com\naol.com")


def reorder(apps, schema_editor):
    apps.get_model("economy", "GameSettings").objects.filter(email_domains=BEFORE).update(email_domains=AFTER)


def back(apps, schema_editor):
    apps.get_model("economy", "GameSettings").objects.filter(email_domains=AFTER).update(email_domains=BEFORE)


class Migration(migrations.Migration):

    dependencies = [
        ("economy", "0028_more_email_domains"),
    ]

    operations = [
        migrations.AlterField(
            model_name="gamesettings",
            name="email_domains",
            field=models.TextField(
                blank=True, default=AFTER, verbose_name="доставчици на имейл при вход",
                help_text="По един на ред, най-честият първи. При вход след „@“ има меню с тях: първите три са най-отгоре "
                          "като най-чести, а с „Друг домейн“ се пише на ръка. Празно: целият имейл се пише на ръка.",
            ),
        ),
        migrations.RunPython(reorder, back),
    ]
