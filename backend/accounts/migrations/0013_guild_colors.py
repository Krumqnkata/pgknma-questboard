"""Цветът на гилдията вече се избира в администрацията. Всяка започва със сегашния си цвят."""
from django.db import migrations, models

COLORS = {
    "helpers": "#1f5fd6",
    "artists": "#b3246f",
    "techies": "#9a4f00",
    "athletes": "#c23a2c",
    "organizers": "#5a3fd0",
}


def fill(apps, schema_editor):
    Guild = apps.get_model("accounts", "Guild")
    for code, color in COLORS.items():
        Guild.objects.filter(code=code).update(color=color)


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0012_points'),
    ]

    operations = [
        migrations.AddField(
            model_name='guild',
            name='color',
            field=models.CharField(default='#1f5fd6', help_text='С него се показват гилдията и сайтът на учениците от нея. Светлият фон и цветовете за тъмния вид се смятат от него.', max_length=7, verbose_name='цвят'),
        ),
        migrations.AlterField(
            model_name='guild',
            name='code',
            field=models.CharField(choices=[('helpers', 'Помощници (щит)'), ('artists', 'Артисти (четка)'), ('techies', 'Техничари (гаечен ключ)'), ('athletes', 'Спортисти (мълния)'), ('organizers', 'Организатори (хора)')], default='helpers', help_text='Определя иконата на гилдията в сайта.', max_length=12, verbose_name='икона'),
        ),
        migrations.RunPython(fill, migrations.RunPython.noop),
    ]
