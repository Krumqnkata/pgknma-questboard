"""Попълва новите полета XP и монети на всеки потребител със сбора на движенията му."""
from django.db import migrations
from django.db.models import OuterRef, Subquery, Sum
from django.db.models.functions import Coalesce


def total(model):
    """Сборът на движенията на потребителя от реда, който се обновява."""
    per_student = model.objects.filter(student=OuterRef("pk")).values("student").annotate(total=Sum("amount"))
    return Coalesce(Subquery(per_student.values("total")), 0)


def fill(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    XPTransaction = apps.get_model("economy", "XPTransaction")
    CoinTransaction = apps.get_model("economy", "CoinTransaction")
    User.objects.update(xp=total(XPTransaction), coins=total(CoinTransaction))


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0012_points"),
        ("economy", "0024_blog_api_url"),
    ]

    operations = [
        migrations.RunPython(fill, migrations.RunPython.noop),
    ]
