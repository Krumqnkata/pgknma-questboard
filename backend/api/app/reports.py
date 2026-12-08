"""
Страница „Справки“ по разписанието (Ф17, Ф18, Ф22), без асистента.

Тук са само възможностите за избор (кои справки, учители, класове, дни).
Самата справка се прави от общото API: GET /api/reports/<справка>/ (api/views.py → ReportView).
Тази страница е резервният вариант от плана: работи и когато асистентът е изключен.
"""
from accounts.models import SchoolClass
from timetable import queries

from .common import STUDENT, TEACHER, done, endpoint

REPORTS = {
    "teacher_schedule": "Часове на учител",
    "teacher_free_periods": "Свободни часове на учител",
    "substitutes": "Кой може да замести",
    "class_schedule": "Часове на клас",
    "free_rooms": "Свободни кабинети",
}


@endpoint(["GET"], roles=[STUDENT, TEACHER])
def reports(request):
    user = request.user
    allowed = [{"key": key, "title": title} for key, title in REPORTS.items()
               if not user.is_student or key in queries.CLASS_REPORTS]
    return done(
        reports=allowed,
        teachers=queries.teacher_names() if not user.is_student else [],
        classes=[item.name for item in SchoolClass.objects.all()] if not user.is_student else [],
        own_class=str(user.school_class or "") if user.is_student else "",
        days=list(queries.DAY_NAMES.values()),
    )
