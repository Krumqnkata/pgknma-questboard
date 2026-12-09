"""
Гилдиите и тестовете им: ученикът влиза в гилдия с входен тест пред учител,
а учителят прави тестовете, пуска ги с код и вижда резултатите.
Правилата са в quizzes/services.py и accounts/guilds.py.
"""
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404

from accounts.guilds import leave_guild, main_change_days, make_main, next_main_change, student_led_guilds
from accounts.models import Guild, User
from assistant_bridge.services import AssistantError, draft_questions
from missions.errors import GameRuleError
from quizzes.models import Attempt, GuildTest, Question, TestSession
from quizzes.services import (
    answer_question, close_session, current_question, finish_expired, note_left_page, open_session, save_drafts,
    manages_test, min_questions, session_minutes, start_attempt, tests_for, void_attempt,
)
from web.forms import GuildTestForm, QuestionDraftForm, QuestionForm

from .common import (
    LEADER, STUDENT, TEACHER, done, endpoint, full_name, guild_json, iso, problem, student_for, student_for_teacher,
)
from .forms import form_errors, form_schema


def _guilds_with_members():
    return Guild.objects.prefetch_related("leaders", "student_leaders").annotate(
        member_count=Count("members", filter=Q(members__role=STUDENT, members__is_active=True), distinct=True)
        + Count("second_members", filter=Q(second_members__role=STUDENT, second_members__is_active=True), distinct=True)
    ).order_by("name")


def test_json(test):
    return {"id": test.pk, "title": test.title, "kind": test.kind, "kind_label": test.get_kind_display(),
            "guild": guild_json(test.guild), "questions_count": test.questions_count, "seconds": test.seconds,
            "pass_percent": test.pass_percent, "xp": test.xp, "is_active": test.is_active}


def attempt_json(attempt):
    return {"id": attempt.pk, "test": attempt.test.title, "guild": str(attempt.test.guild),
            "status": attempt.status, "status_label": attempt.get_status_display(),
            "started_at": iso(attempt.started_at), "correct": attempt.correct, "total": attempt.total,
            "percent": attempt.percent, "position": attempt.position, "left_page": attempt.left_page,
            "finished": attempt.finished_at is not None, "void_reason": attempt.void_reason}


@endpoint(["GET"], roles=[STUDENT, TEACHER])
def guild_list(request):
    if request.user.is_teacher:
        return _teacher_guilds(request)
    student = request.user
    tests = {}
    for test, why in tests_for(student):
        tests.setdefault(test.guild_id, []).append({**test_json(test), "problem": why or ""})
    guilds = sorted(_guilds_with_members(),
                    key=lambda g: (g.pk != student.guild_id, g.pk != student.second_guild_id, g.name))
    running = Attempt.objects.filter(student=student, status=Attempt.Status.RUNNING).select_related("test").first()
    led = {guild.pk for guild in student_led_guilds(student)}
    return done(
        guilds=[{
            **guild_json(guild),
            "members": guild.member_count,
            "leaders": [person.get_full_name() or "учител" for person in guild.active_leaders],
            "student_leaders": [person.nickname for person in guild.active_student_leaders],
            "i_lead": guild.pk in led,
            "is_main": guild.pk == student.guild_id,
            "is_second": guild.pk == student.second_guild_id,
            "tests": tests.get(guild.pk, []),
        } for guild in guilds],
        attempts=[attempt_json(attempt) for attempt in
                  Attempt.objects.filter(student=student).select_related("test", "test__guild")[:8]],
        running={"id": running.pk, "test": running.test.title} if running else None,
        next_main_change=iso(next_main_change(student)),
        main_change_days=main_change_days(),
    )


def _teacher_guilds(request):
    """Кой за коя гилдия отговаря; за своите учителят вижда членовете, тестовете и последните опити."""
    teacher = request.user
    rows, mine = [], []
    for guild in _guilds_with_members():
        leaders = guild.active_leaders
        rows.append({**guild_json(guild), "members": guild.member_count,
                     "leaders": ["вие" if person == teacher else full_name(person) for person in leaders],
                     "student_leaders": [person.nickname for person in guild.active_student_leaders]})
        if teacher in leaders:
            members = User.objects.filter(Q(guild=guild) | Q(second_guild=guild), role=STUDENT, is_active=True) \
                .select_related("school_class").order_by("school_class__name", "first_name", "last_name")
            mine.append({
                "guild": guild_json(guild),
                "members": [{**student_for_teacher(student), "is_main": student.guild_id == guild.pk}
                            for student in members],
                "tests": [{"title": test.title, "kind_label": test.get_kind_display(), "author": full_name(test.created_by)}
                          for test in guild.tests.filter(is_active=True).select_related("created_by")],
                "attempts": [{**attempt_json(attempt), "student": student_for_teacher(attempt.student)}
                             for attempt in Attempt.objects.filter(test__guild=guild).exclude(
                                 status=Attempt.Status.RUNNING).select_related("student__school_class", "test")[:8]],
            })
    return done(guilds=rows, mine=mine)


@endpoint(["POST"], roles=[STUDENT])
def guild_main(request, pk):
    guild = get_object_or_404(Guild, pk=pk)
    try:
        make_main(request.user, guild)
    except GameRuleError as error:
        return problem(error)
    return done(f"Основната ти гилдия вече е „{guild}“.")


@endpoint(["POST"], roles=[STUDENT])
def guild_leave(request, pk):
    guild = get_object_or_404(Guild, pk=pk)
    try:
        leave_guild(request.user, guild)
    except GameRuleError as error:
        return problem(error)
    return done(f"Напусна гилдия „{guild}“.")


# ---------- Решаване на тест (ученик) ----------

@endpoint(["POST"], roles=[STUDENT])
def test_start(request):
    try:
        attempt = start_attempt(request.user, str(request.data.get("code", "")))
    except GameRuleError as error:
        return problem(error)
    return done(id=attempt.pk)


@endpoint(["GET", "POST"], roles=[STUDENT])
def test_attempt(request, pk):
    """
    Текущият въпрос с оставащите секунди или резултатът, ако тестът е свършил.
    Времето го мери сървърът; браузърът само показва таймера.
    """
    attempt = get_object_or_404(Attempt.objects.select_related("test", "test__guild"), pk=pk, student=request.user)
    if request.method == "POST":
        answer_question(attempt, request.data.get("question"), str(request.data.get("answer", "")))
    shown = current_question(attempt)
    attempt.refresh_from_db()
    test = attempt.test
    if shown is None:
        return done(result={
            **attempt_json(attempt),
            "pass_percent": test.pass_percent, "is_entry": test.is_entry, "guild": str(test.guild),
            "xp": test.xp if attempt.xp_entry_id else 0, "retry_days": test.retry_days,
        })
    question, left = shown
    return done(question={
        "id": question.pk,
        "kind": question.kind,
        "text": question.text,
        "options": [{"value": str(number), "text": text} for number, text in question.shuffled(attempt.secret)],
        "seconds_left": round(left, 1),
        "limit": question.time_limit,
        "number": attempt.position + 1,
        "total": attempt.total,
        "test": test.title,
    })


@endpoint(["POST"], roles=[STUDENT])
def test_left(request, pk):
    """Ученикът е отворил друг прозорец. Не се наказва: учителят само вижда колко пъти."""
    note_left_page(get_object_or_404(Attempt, pk=pk, student=request.user))
    return done()


# ---------- Тестове (учител) ----------

def _tests_for(user):
    """Учителят вижда всички тестове, ученикът ръководител – тези на гилдиите, които води."""
    tests = GuildTest.objects.select_related("guild", "created_by")
    if user.is_student:
        tests = tests.filter(guild__in=student_led_guilds(user))
    return tests


def _author(test):
    return test.created_by.nickname if test.created_by.is_student else full_name(test.created_by)


@endpoint(["GET"], roles=[TEACHER, LEADER])
def test_list(request):
    tests = _tests_for(request.user).annotate(
        ready=Count("questions", filter=Q(questions__is_approved=True), distinct=True),
        drafts=Count("questions", filter=Q(questions__is_approved=False), distinct=True),
    ).order_by("guild__name", "kind", "title")
    sessions = TestSession.objects.filter(teacher=request.user).select_related("test", "test__guild").annotate(
        attempts_count=Count("attempts")).order_by("-opened_at", "-pk")[:8]
    return done(
        tests=[{**test_json(test), "ready": test.ready, "drafts": test.drafts,
                "is_mine": _can_edit(request.user, test), "author": _author(test)}
               for test in tests],
        sessions=[{"id": item.pk, "test": item.test.title, "guild": str(item.test.guild), "code": item.code,
                   "opened_at": iso(item.opened_at), "is_open": item.is_open, "attempts": item.attempts_count}
                  for item in sessions],
        minutes=dict(zip(("min", "max"), session_minutes())),
        min_questions=min_questions(),
    )


@endpoint(["GET", "POST"], roles=[TEACHER, LEADER])
def test_create(request):
    form = GuildTestForm(request.POST if request.method == "POST" else None, instance=GuildTest(created_by=request.user),
                         editor=request.user)
    if request.method == "GET":
        return done(form=form_schema(form))
    if not form.is_valid():
        return form_errors(form)
    test = form.save()
    return done("Тестът е създаден. Добавете въпросите.", id=test.pk)


def _can_edit(user, test):
    """Учителят редактира своите тестове; учениците ръководители – всички тестове на гилдията си."""
    if user.is_student:  # само докато води гилдията на теста
        return manages_test(user, test)
    return test.created_by_id == user.pk


def _my_test(request, pk):
    """Тест, който потребителят може да редактира. Чужд тест: 404. Пуска се от всеки, който го управлява."""
    test = get_object_or_404(GuildTest.objects.select_related("guild"), pk=pk)
    if not _can_edit(request.user, test):
        raise Http404("Няма такъв тест.")
    return test


@endpoint(["GET"], roles=[TEACHER, LEADER])
def test_edit(request, pk):
    test = _my_test(request, pk)
    return done(
        test=test_json(test),
        questions=[{"id": question.pk, "text": question.text, "kind_label": question.get_kind_display(),
                    "seconds": question.time_limit, "answers": question.answers, "is_approved": question.is_approved}
                   for question in test.questions.order_by("is_approved", "id")],
        settings_form=form_schema(GuildTestForm(instance=test, editor=request.user)),
        question_form=form_schema(QuestionForm(instance=Question(test=test))),
        draft_form=form_schema(QuestionDraftForm()),
        min_questions=min_questions(),
    )


@endpoint(["POST"], roles=[TEACHER, LEADER])
def test_settings(request, pk):
    form = GuildTestForm(request.POST, instance=_my_test(request, pk), editor=request.user)
    if not form.is_valid():
        return form_errors(form)
    form.save()
    return done("Промените са запазени.")


@endpoint(["POST"], roles=[TEACHER, LEADER])
def question_add(request, pk):
    form = QuestionForm(request.POST, instance=Question(test=_my_test(request, pk)))
    if not form.is_valid():
        return form_errors(form)
    form.save()
    return done("Въпросът е добавен.")


@endpoint(["POST"], roles=[TEACHER, LEADER])
def question_draft(request, pk):
    """Асистентът предлага въпроси. Те са чернови, докато учителят не ги одобри."""
    test = _my_test(request, pk)
    form = QuestionDraftForm(request.POST)
    if not form.is_valid():
        return form_errors(form)
    try:
        drafts = draft_questions(request.user, test, form.cleaned_data["topic"], form.cleaned_data["count"])
        saved = save_drafts(test, drafts)
    except AssistantError as error:
        return problem(error, 503)
    except GameRuleError as error:
        return problem(error)
    return done(f"Асистентът предложи {saved} въпроса. Прегледайте ги и одобрете верните.")


@endpoint(["POST"], roles=[TEACHER, LEADER])
def question_action(request, pk, question):
    """Одобрява или изтрива въпрос от теста."""
    item = get_object_or_404(_my_test(request, pk).questions, pk=question)
    if request.data.get("action") == "approve":
        item.is_approved = True
        item.save(update_fields=["is_approved"])
        return done("Въпросът е одобрен.")
    if request.data.get("action") == "delete":
        item.delete()
        return done("Въпросът е изтрит.")
    return problem("Непознато действие.")


@endpoint(["POST"], roles=[TEACHER, LEADER])
def session_open(request, pk):
    test = get_object_or_404(GuildTest, pk=pk)
    minutes = str(request.data.get("minutes", ""))
    shortest, longest = session_minutes()
    if not minutes.isdigit() or not shortest <= int(minutes) <= longest:
        return problem(f"Изберете за колко минути да е пуснат тестът (от {shortest} до {longest}).")
    try:
        session = open_session(request.user, test, int(minutes))
    except GameRuleError as error:
        return problem(error)
    return done(id=session.pk)


@endpoint(["GET"], roles=[TEACHER, LEADER])
def test_session(request, pk):
    session = get_object_or_404(TestSession.objects.select_related("test", "test__guild"), pk=pk, teacher=request.user)
    finish_expired(session)
    attempts = session.attempts.select_related("student", "student__school_class", "test").order_by("started_at")
    return done(
        session={"id": session.pk, "test": session.test.title, "guild": str(session.test.guild), "code": session.code,
                 "is_open": session.is_open, "expires_at": iso(session.expires_at)},
        attempts=[{**attempt_json(attempt), "student": student_for(request.user, attempt.student)} for attempt in attempts],
    )


@endpoint(["POST"], roles=[TEACHER, LEADER])
def session_action(request, pk):
    """Спира теста или анулира опит на ученик (с причина, която ученикът вижда)."""
    session = get_object_or_404(TestSession, pk=pk, teacher=request.user)
    try:
        if request.data.get("action") == "close":
            close_session(request.user, session)
            return done("Тестът е спрян. Започналите могат да довършат.")
        number = str(request.data.get("attempt", ""))
        attempt = get_object_or_404(session.attempts, pk=int(number) if number.isdigit() else 0)
        void_attempt(request.user, attempt, str(request.data.get("why", "")))
    except GameRuleError as error:
        return problem(error)
    return done("Опитът е анулиран.")
