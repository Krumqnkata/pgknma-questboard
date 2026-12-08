"""Политиката за поверителност: снимките на новините идват от блога на училището. Само ако текстът не е пренаписан."""
from django.db import migrations

OLD = "Няма рекламни бисквитки и проследяване, а шрифтовете се зареждат от нашия сървър, без заявки към външни сайтове."
NEW = ("Няма рекламни бисквитки и проследяване, а шрифтовете се зареждат от нашия сървър. Новините от блога на "
       "училището показват снимките си направо от сайта на блога, затова браузърът се свързва и с него, "
       "без данни от Questboard.")


def update_privacy(apps, schema_editor):
    SitePage = apps.get_model("web", "SitePage")
    for page in SitePage.objects.filter(slug="privacy", content__contains=OLD):
        page.content = page.content.replace(OLD, NEW)
        page.save(update_fields=["content"])


class Migration(migrations.Migration):

    dependencies = [("web", "0008_bulgarian_names")]

    operations = [migrations.RunPython(update_privacy, migrations.RunPython.noop)]
