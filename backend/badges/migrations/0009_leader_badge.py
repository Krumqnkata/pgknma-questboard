"""Ново правило за значка: ученик ръководител на гилдия."""

from django.db import migrations, models


def add_leader_badge(apps, schema_editor):
    """Значката за учениците ръководители на гилдия (дава се сама, когато администраторът ги избере)."""
    Badge = apps.get_model("badges", "Badge")
    Badge.objects.get_or_create(name="Ръководител", defaults={
        "description": "Води гилдия заедно с учителя: предлага мисии и помага при проверката.",
        "icon": "crown", "rule": "leader", "threshold": 1,
    })


def remove_leader_badge(apps, schema_editor):
    apps.get_model("badges", "Badge").objects.filter(name="Ръководител", rule="leader").delete()


class Migration(migrations.Migration):

    dependencies = [
        ('badges', '0008_initial_mission_badges'),
    ]

    operations = [
        migrations.AlterField(
            model_name='badge',
            name='rule',
            field=models.CharField(choices=[('missions', 'Потвърдени мисии (общо)'), ('guild_missions', 'Потвърдени мисии в една гилдия'), ('xp', 'Натрупан опит (XP)'), ('level', 'Достигнато ниво'), ('purchases', 'Покупки от магазина'), ('streak', 'Поредни седмици с изпълнена мисия'), ('manual', 'Дава се от учител'), ('mission', 'Дава се от мисия'), ('leader', 'Ученик ръководител на гилдия')], max_length=20, verbose_name='правило'),
        ),
        migrations.RunPython(add_leader_badge, remove_leader_badge),
    ]
