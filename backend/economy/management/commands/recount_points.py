"""
Проверява дали XP и монетите на всеки потребител съвпадат с дневника с движения
и при нужда ги смята наново:

    python manage.py recount_points          # поправя разминаванията
    python manage.py recount_points --check  # само казва дали има такива

Същото прави бутонът „Преизчисли“ в „Проверка на системата“.
"""
from django.core.management.base import BaseCommand, CommandError

from economy.services import points_out_of_step, recount_points


class Command(BaseCommand):
    help = "Смята наново XP и монетите на потребителите от движенията."

    def add_arguments(self, parser):
        parser.add_argument("--check", action="store_true", help="само проверява, без да променя")

    def handle(self, *args, **options):
        if options["check"]:
            wrong = points_out_of_step().count()
            if wrong:
                raise CommandError(f"Разминават се с движенията: {wrong}. Пуснете командата без --check.")
            self.stdout.write(self.style.SUCCESS("Всички съвпадат с движенията."))
            return
        fixed = recount_points()
        self.stdout.write(self.style.SUCCESS(f"Сметнати наново: {fixed}"))
