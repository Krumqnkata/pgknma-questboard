"""
Правилата на играта и движенията на XP и монети.

Всяка точка е ред в дневника с движения: кой, кога, за какво (Ф12). Редовете
не се променят и не се трият; отмяната е нов ред с минус.

За да не се събират всички редове при всяко отваряне на страница, ученикът има
и готов сбор (полетата User.xp и User.coins). Той се променя в същата
транзакция, в която се добавя ред. Дневникът си остава истината: ако сборът
някога се размине с него, „Проверка на системата“ и командата recount_points
го преизчисляват.
"""
import re
import uuid

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator
from django.db import models, transaction
from django.db.models import F

from .words import coins_text


LOGO_MAX_BYTES = 1024 * 1024


# Текстовете по подразбиране в „Настройки на играта“ (администраторът ги сменя)
# Доставчиците в менюто при вход. Първите три са най-отгоре като най-чести: профилите
# от МОН, abv.bg и gmail.com. След тях са училищният домейн и по-рядко ползваните пощи.
EMAIL_DOMAINS = "\n".join([
    "edu.mon.bg", "abv.bg", "gmail.com", "pgknma.space", "yahoo.com", "outlook.com", "hotmail.com", "live.com",
    "mail.bg", "dir.bg", "icloud.com", "proton.me", "gmx.com", "aol.com",
])
DOMAIN = re.compile(r"^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+$")
REVIEW_COMMENTS = "Браво!\nМного добре!\nЛипсва снимка.\nОпиши повече.\nМини през мен."
LANDING_TITLE = "Училищният живот като игра"
LANDING_TEXT = ("Учителите пускат мисии, учениците ги изпълняват и печелят опит, нива и монети. "
                "С монетите си взимат привилегии като удължен срок или подсказка от асистента. "
                "Платформата върви успоредно с оценяването и не го замества.")
STEPS = [
    ("Учителят пуска мисия", "Описание, гилдия, опит и ясен критерий. Асистентът може да предложи чернова."),
    ("Ученикът я изпълнява", "И заявява изпълнението с доказателство: текст, връзка, снимка или файл."),
    ("Учителят потвърждава", "Опитът идва веднага, а монетите по курс и със седмичен лимит. С тях се взимат награди."),
]

# Препоръчаните модели – ползват се, когато полето „модел“ в настройките е празно.
DEFAULT_MODELS = {
    "claude": "claude-opus-5-5",
    "gemini": "gemini-3.5-flash-lite",
    "openai": "gpt-6-luna",
}


def logo_storage():
    """Логото се показва от /school-logo/, а не от /media/ (вижте questboard/storage.py)."""
    from questboard.storage import LogoStorage

    return LogoStorage()


def validate_logo_size(file):
    if file.size > LOGO_MAX_BYTES:
        raise ValidationError("Логото трябва да е до 1 MB.")


class GameSettings(models.Model):
    """
    Настройките на играта. В базата има точно един такъв ред (pk=1).
    Променят се от Django admin без нова версия на кода (Ф13).
    """

    class Weekday(models.IntegerChoices):
        MONDAY = 0, "понеделник"
        TUESDAY = 1, "вторник"
        WEDNESDAY = 2, "сряда"
        THURSDAY = 3, "четвъртък"
        FRIDAY = 4, "петък"
        SATURDAY = 5, "събота"
        SUNDAY = 6, "неделя"

    class LlmProvider(models.TextChoices):
        OPENAI = "openai", "OpenAI"
        GEMINI = "gemini", "Google Gemini"
        CLAUDE = "claude", "Anthropic Claude"

    # --- Правила на играта (раздел 3.1) ---
    xp_per_coin = models.PositiveIntegerField(
        "XP за 1 монета", default=50, validators=[MinValueValidator(1)],
    )
    weekly_coin_limit = models.PositiveIntegerField("седмичен лимит на монетите", default=5)
    carry_over_remainder = models.BooleanField(
        "пренасяне на остатъка", default=True,
        help_text="Пренася ли се остатъкът под курса (напр. 30 XP) за следващата седмица.",
    )
    week_start_day = models.IntegerField("седмицата започва в", choices=Weekday.choices, default=Weekday.MONDAY)
    max_xp_per_mission = models.PositiveIntegerField(
        "най-много XP за една мисия", default=100, validators=[MinValueValidator(1)],
    )

    max_xp_per_homework = models.PositiveIntegerField(
        "най-много XP за една домашна", default=20, validators=[MinValueValidator(1)],
        help_text="XP е за предадена и приета домашна. Не е оценка и не влияе на оценките.",
    )

    # --- Срокове ---
    extension_days = models.PositiveIntegerField(
        "„Удължен срок“ мести срока с (дни)", default=3, validators=[MinValueValidator(1)],
    )
    extension_late_days = models.PositiveIntegerField(
        "„Удължен срок“ може да се използва до (дни) след срока", default=2,
        help_text="0 – само преди срокът да е минал.",
    )
    resubmit_days = models.PositiveIntegerField(
        "върната заявка може да се поправи поне (дни)", default=2,
        help_text="Броят се от връщането, дори срокът на мисията да е минал.",
    )

    # --- Асистент (раздел 3.2) ---
    assistant_enabled = models.BooleanField(
        "асистентът е включен", default=True,
        help_text="Ако е изключен, платформата работи, а ученикът вижда съобщение, че асистентът не е достъпен.",
    )
    # Асистентът ползва един доставчик. Ключът за него трябва да е в .env.
    llm_provider = models.CharField(
        "доставчик", max_length=10, choices=LlmProvider.choices, default=LlmProvider.CLAUDE,
        help_text="Ключът за избрания доставчик трябва да е в .env (ANTHROPIC_API_KEY, GEMINI_API_KEY или OPENAI_API_KEY).",
    )
    llm_model = models.CharField(
        "модел", max_length=100, blank=True,
        help_text="Празно – препоръчаният модел: Claude – claude-opus-5-5, Gemini – gemini-3.5-flash-lite, "
                  "OpenAI – gpt-6-luna. След промяна запазете и натиснете „Провери асистента“.",
    )
    assistant_daily_limit = models.PositiveIntegerField("заявки към асистента на потребител на ден", default=20)
    assistant_notes = models.TextField(
        "допълнителни указания към асистента", blank=True, max_length=1500,
        help_text="Добавят се към вградените указания за подсказките и разговора, напр. „Обръщай се към "
                  "учениците на ти.“ Не могат да отменят вградените правила (без готови решения, без лични данни).",
    )

    # --- Училище ---
    # Името и логото се качват от администрацията и не са част от кода в GitHub:
    # логото е собственост на училището, а платформата може да се ползва и от други училища.
    school_name = models.CharField("име на училището", max_length=150, blank=True)
    school_logo = models.ImageField(
        "лого на училището", upload_to="branding/", blank=True, storage=logo_storage,
        validators=[FileExtensionValidator(["png", "jpg", "jpeg", "webp"]), validate_logo_size],
        help_text="PNG, JPG или WebP, до 1 MB. Показва се в заглавната лента, на началната страница и на входа.",
    )
    contact_email = models.EmailField(
        "имейл за връзка", blank=True,
        help_text="Показва се в условията за ползване и политиката за поверителност.",
    )
    email_domains = models.TextField(
        "доставчици на имейл при вход", blank=True, default=EMAIL_DOMAINS,
        help_text="По един на ред, най-честият първи. При вход след „@“ има меню с тях: първите три са най-отгоре "
                  "като най-чести, а с „Друг домейн“ се пише на ръка. Празно: целият имейл се пише на ръка.",
    )

    # --- Блогът на училището (web/blog.py) ---
    blog_url = models.URLField(
        "адрес на блога", blank=True, default="https://pgknma.space/",
        help_text="Questboard чете оттук новините (/api/posts/), събитията (/api/events/) и песните за звънеца "
                  "(/api/approved-songs/) и ги показва на началните страници. Празно: без блог.",
    )
    blog_api_url = models.URLField(
        "вътрешен адрес на блога (по желание)", blank=True,
        help_text="Само ако блогът е на същия сървър и Cloudflare спира заявките от сървъра: напр. "
                  "http://127.0.0.1:8000/. Тогава Questboard чете оттук, а връзките и снимките остават "
                  "с адреса на блога. Празно: чете се от адреса на блога.",
    )
    blog_news = models.PositiveSmallIntegerField(
        "колко новини да се показват", default=4, help_text="0: без новини.",
    )
    blog_events = models.BooleanField("показвай предстоящите събития", default=True)
    blog_songs = models.BooleanField("показвай песните за звънеца", default=True)

    # --- Бонус XP от учител (без мисия) ---
    bonus_max_xp = models.PositiveIntegerField(
        "бонус XP наведнъж (най-много)", default=50,
        help_text="0 – учителите не могат да дават бонус XP.",
    )
    bonus_weekly_xp = models.PositiveIntegerField(
        "бонус XP от един учител на седмица (най-много)", default=150,
        help_text="Общо за всички ученици. Монетите от бонуса пак спазват седмичния лимит.",
    )

    undo_days = models.PositiveIntegerField(
        "учителят може да отмени награда до (дни)", default=7,
        help_text="Бонус XP, потвърдена заявка или ръчна значка. Администраторът може винаги.",
    )

    # --- Файлове към доказателствата ---
    evidence_max_files = models.PositiveIntegerField(
        "файлове към една заявка", default=3,
        help_text="Снимки (JPG, PNG, WebP) или PDF. 0 – само текст, без файлове.",
    )
    evidence_max_mb = models.PositiveIntegerField(
        "най-голям файл (MB)", default=5, validators=[MinValueValidator(1), MaxValueValidator(20)],
        help_text="Снимките се смаляват до 1600 px след качване, затова на диска заемат много по-малко.",
    )

    # --- Псевдоними (учениците ги сменят сами от „Профил“) ---
    nickname_change_days = models.PositiveIntegerField(
        "смяна на псевдонима веднъж на (дни)", default=30,
        help_text="0 – ученикът може да сменя псевдонима си без ограничение.",
    )
    banned_words = models.TextField(
        "забранени думи в псевдонимите", blank=True,
        default="\n".join(["admin", "админ", "администратор", "учител", "директор", "модератор"]),
        help_text="По една на ред. Псевдоним, който съдържа някоя от тях (без значение главни или малки букви), "
                  "не се приема. Не важи за вече дадените псевдоними.",
    )

    # --- Защита на входа ---
    login_max_attempts = models.PositiveIntegerField(
        "грешни пароли преди спиране", default=5, validators=[MinValueValidator(1)],
        help_text="След толкова грешни пароли за един имейл входът с него спира за известно време. "
                  "От един IP адрес се позволяват 4 пъти повече (много ученици са зад един рутер).",
    )
    login_lockout_minutes = models.PositiveIntegerField(
        "спиране за (минути)", default=15, validators=[MinValueValidator(1)],
    )

    # --- Гилдии и отбори ---
    guild_change_days = models.PositiveIntegerField(
        "дни между смени на основната гилдия", default=30,
        help_text="Ученик с две гилдии може да размени основната и втората веднъж на толкова дни. 0 – без ограничение.",
    )
    team_max_size = models.PositiveIntegerField(
        "най-много ученици в отбор", default=10, validators=[MinValueValidator(2), MaxValueValidator(50)],
        help_text="Горна граница за отборните мисии. Учителят избира размера на отбора до нея.",
    )

    # --- Тестове на гилдиите ---
    quiz_min_questions = models.PositiveIntegerField(
        "най-малко одобрени въпроса в тест", default=3, validators=[MinValueValidator(1)],
        help_text="Тест с по-малко въпроси не може да се пусне.",
    )
    quiz_min_minutes = models.PositiveIntegerField(
        "тестът е отворен поне (минути)", default=5, validators=[MinValueValidator(1)],
    )
    quiz_max_minutes = models.PositiveIntegerField(
        "тестът е отворен най-много (минути)", default=90, validators=[MinValueValidator(1)],
    )

    # --- Проверка на заявките ---
    evidence_max_length = models.PositiveIntegerField(
        "най-дълъг текст на доказателството (знака)", default=2000,
        validators=[MinValueValidator(100), MaxValueValidator(10000)],
    )
    claim_waiting_days = models.PositiveIntegerField(
        "заявка чака твърде дълго след (дни)", default=3, validators=[MinValueValidator(1)],
        help_text="След толкова дни без решение „Проверка на системата“ показва заявката като проблем.",
    )
    review_comments = models.TextField(
        "готови коментари при проверка", blank=True, default=REVIEW_COMMENTS,
        help_text="По един на ред. Учителят добавя коментара към заявката с едно натискане.",
    )

    # --- Начална страница (за гости) ---
    landing_title = models.CharField("заглавие", max_length=100, default=LANDING_TITLE)
    landing_text = models.TextField("текст под заглавието", max_length=600, default=LANDING_TEXT)
    step1_title = models.CharField("стъпка 1: заглавие", max_length=60, default=STEPS[0][0])
    step1_text = models.CharField("стъпка 1: текст", max_length=200, default=STEPS[0][1])
    step2_title = models.CharField("стъпка 2: заглавие", max_length=60, default=STEPS[1][0])
    step2_text = models.CharField("стъпка 2: текст", max_length=200, default=STEPS[1][1])
    step3_title = models.CharField("стъпка 3: заглавие", max_length=60, default=STEPS[2][0])
    step3_text = models.CharField("стъпка 3: текст", max_length=200, default=STEPS[2][1])

    updated_at = models.DateTimeField("последна промяна", auto_now=True)

    class Meta:
        verbose_name = "настройки на играта"
        verbose_name_plural = "настройки на играта"

    def __str__(self):
        return "Настройки на играта"

    def clean(self):
        super().clean()
        if self.quiz_min_minutes and self.quiz_max_minutes and self.quiz_min_minutes > self.quiz_max_minutes:
            raise ValidationError({"quiz_max_minutes": "Най-дългото време не може да е по-малко от най-краткото."})
        wrong = [domain for domain in self.email_domain_list() if not DOMAIN.match(domain)]
        if wrong:
            raise ValidationError({"email_domains": "Не е домейн: " + ", ".join(wrong) + ". Пример: gmail.com"})

    def email_domain_list(self):
        """Домейните за подсказка при вход: без „@“ и празни редове, само веднъж всеки."""
        domains = [line.strip().lower().lstrip("@") for line in self.email_domains.splitlines()]
        return list(dict.fromkeys(domain for domain in domains if domain))

    def review_comment_list(self):
        return [line.strip() for line in self.review_comments.splitlines() if line.strip()]

    def landing_steps(self):
        return [{"title": self.step1_title, "text": self.step1_text},
                {"title": self.step2_title, "text": self.step2_text},
                {"title": self.step3_title, "text": self.step3_text}]

    def save(self, *args, **kwargs):
        self.pk = 1  # винаги един и същ ред
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Настройките на играта не могат да се изтрият.")

    def banned_word_list(self):
        return [word.strip().casefold() for word in self.banned_words.splitlines() if word.strip()]

    @property
    def model_name(self):
        """Моделът, който реално се ползва: въведеният или препоръчаният."""
        return self.llm_model.strip() or DEFAULT_MODELS[self.llm_provider]

    def assistant_model(self):
        """Какво се праща на асистента с всяка заявка: доставчикът, моделът и указанията на училището."""
        return {"provider": str(self.llm_provider), "model": self.model_name, "notes": self.assistant_notes.strip()}

    @classmethod
    def load(cls):
        """Връща настройките; при първо извикване ги създава със стойностите по подразбиране."""
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class Level(models.Model):
    """Ниво на ученика според натрупания XP. XP не се харчи, затова нивото не пада."""

    number = models.PositiveIntegerField("ниво", unique=True)
    min_xp = models.PositiveIntegerField("от XP", unique=True)
    title = models.CharField("звание", max_length=50, blank=True)

    class Meta:
        verbose_name = "ниво"
        verbose_name_plural = "нива"
        ordering = ["min_xp"]

    def __str__(self):
        return f"Ниво {self.number}" + (f" – {self.title}" if self.title else "")


class LedgerEntry(models.Model):
    """Общото на движенията на XP и на монети: всеки нов ред променя сбора на ученика."""

    total_field = ""  # кое поле на ученика (User.xp или User.coins) събира тези движения

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        adding = self._state.adding
        with transaction.atomic():
            super().save(*args, **kwargs)
            if adding:
                # F() прибавя към числото в базата, а не към копие в паметта,
                # затова две награди в един и същи миг не се губят.
                get_user_model().objects.filter(pk=self.student_id).update(
                    **{self.total_field: F(self.total_field) + self.amount})


class XPTransaction(LedgerEntry):
    """Едно движение на XP. Обикновено идва от потвърдена заявка."""

    total_field = "xp"

    student = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="ученик",
                                on_delete=models.PROTECT, related_name="xp_transactions")
    amount = models.IntegerField("XP", help_text="Отрицателно число само при корекция от администратор.")
    reason = models.CharField("основание", max_length=255)
    claim = models.ForeignKey("missions.Claim", verbose_name="заявка", on_delete=models.PROTECT,
                              null=True, blank=True, related_name="xp_transactions")
    is_bonus = models.BooleanField("бонус от учител", default=False)
    coins = models.PositiveIntegerField("дадени монети", default=0,
                                        help_text="Колко монети са дадени заради това XP – връщат се при отмяна.")
    # Отмяната е ново движение с минус, което сочи към отмененото. Нищо не се изтрива.
    reverses = models.OneToOneField("self", verbose_name="отменя", on_delete=models.PROTECT, null=True, blank=True,
                                    related_name="reversal")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="начислено от",
                                   on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    created_at = models.DateTimeField("кога", auto_now_add=True)

    class Meta:
        verbose_name = "движение на XP"
        verbose_name_plural = "движения на XP"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.student}: {self.amount:+} XP"


class CoinWeek(models.Model):
    """
    Седмична сметка за монетите на един ученик (Ф6).

    Пази колко XP е дошло през седмицата, колко е пренесено от предишната
    и колко монети са дадени. Така седмичният лимит и пренасянето на остатъка
    се изчисляват от записани числа, а не се гадаят наново.
    """

    student = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="ученик",
                                on_delete=models.PROTECT, related_name="coin_weeks")
    week_start = models.DateField("седмица от")
    carry_in = models.PositiveIntegerField("пренесено XP", default=0)
    xp_earned = models.PositiveIntegerField("XP през седмицата", default=0)
    xp_used = models.PositiveIntegerField("XP, обърнато в монети", default=0)
    coins_earned = models.PositiveIntegerField("дадени монети", default=0)

    class Meta:
        verbose_name = "седмична сметка"
        verbose_name_plural = "седмични сметки за монети"
        ordering = ["-week_start"]
        constraints = [
            models.UniqueConstraint(fields=["student", "week_start"], name="one_coin_week_per_student"),
        ]

    def __str__(self):
        return f"{self.student} – седмица от {self.week_start}"

    @property
    def xp_left(self):
        """XP, което още не е обърнато в монети."""
        return self.carry_in + self.xp_earned - self.xp_used


class CoinTransaction(LedgerEntry):
    """Едно движение на монети: спечелени от XP (+) или похарчени в магазина (−)."""

    total_field = "coins"

    class Kind(models.TextChoices):
        EARNED = "earned", "спечелени от XP"
        SPENT = "spent", "похарчени"
        REFUND = "refund", "върнати"
        CORRECTION = "correction", "корекция"

    student = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="ученик",
                                on_delete=models.PROTECT, related_name="coin_transactions")
    amount = models.IntegerField("монети")
    kind = models.CharField("вид", max_length=12, choices=Kind.choices)
    reason = models.CharField("основание", max_length=255)
    claim = models.ForeignKey("missions.Claim", verbose_name="заявка", on_delete=models.PROTECT,
                              null=True, blank=True, related_name="coin_transactions")
    purchase = models.ForeignKey("Purchase", verbose_name="покупка", on_delete=models.PROTECT,
                                 null=True, blank=True, related_name="coin_transactions")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="от",
                                   on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    created_at = models.DateTimeField("кога", auto_now_add=True)

    class Meta:
        verbose_name = "движение на монети"
        verbose_name_plural = "движения на монети"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.student}: {self.amount:+} монети"


def sponsor_logo_storage():
    from questboard.storage import SponsorLogoStorage

    return SponsorLogoStorage()


def sponsor_logo_path(instance, filename):
    """Случайно име със същото разширение – логото се отваря от /sponsor-logo/<име>."""
    return f"sponsors/{uuid.uuid4().hex}.{filename.rsplit('.', 1)[-1].lower()}"


class Sponsor(models.Model):
    """Външен контрибутор, който осигурява награди: билети, книги, курсове."""

    name = models.CharField("име", max_length=80, unique=True)
    logo = models.ImageField(
        "лого", upload_to=sponsor_logo_path, storage=sponsor_logo_storage, blank=True,
        validators=[FileExtensionValidator(["png", "jpg", "jpeg", "webp"]), validate_logo_size],
        help_text="PNG, JPG или WebP, до 1 MB.",
    )
    website = models.URLField("сайт", blank=True)

    class Meta:
        verbose_name = "външен контрибутор"
        verbose_name_plural = "външни контрибутори"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Privilege(models.Model):
    """
    Артикул в магазина (Ф8). Три вида:
      - привилегия – „Удължен срок“ и „Подсказка“ се използват от ученика, другите отбелязва учителят;
      - за профила (титла или рамка на аватара) – само външен вид, не влияе на ученето;
      - награда от външен контрибутор (билет, книга, курс) – ограничен брой, предава я отговорникът ѝ.
    """

    class Kind(models.TextChoices):
        PRIVILEGE = "privilege", "Привилегия"
        TITLE = "title", "Титла до псевдонима"
        FRAME = "frame", "Рамка на аватара"
        SPONSOR = "sponsor", "Награда от външен контрибутор"

    class FrameStyle(models.TextChoices):
        GOLD = "gold", "Златна"
        NEON = "neon", "Неонова"
        RAINBOW = "rainbow", "Дъга"

    code = models.SlugField("код", unique=True, help_text="Ползва се в кода, напр. hint_token.")
    kind = models.CharField("вид", max_length=10, choices=Kind.choices, default=Kind.PRIVILEGE)
    name = models.CharField("име", max_length=100, help_text="При титлите това е самата титла.")
    description = models.TextField("описание", blank=True)
    price = models.PositiveIntegerField("цена в монети", validators=[MinValueValidator(1)])
    frame_style = models.CharField("вид на рамката", max_length=10, choices=FrameStyle.choices, blank=True,
                                   help_text="Само за рамки на аватара.")
    min_level = models.PositiveIntegerField(
        "от ниво", default=1, validators=[MinValueValidator(1)],
        help_text="Отключва се за покупка на това ниво. 1 – за всички.",
    )
    only_from_mission = models.BooleanField(
        "печели се само от мисия", default=False,
        help_text="Не се продава – дава се като награда за конкретна мисия.",
    )
    sponsor = models.ForeignKey(Sponsor, verbose_name="външен контрибутор", on_delete=models.PROTECT,
                                null=True, blank=True, related_name="rewards",
                                help_text="Само за награди от външен контрибутор.")
    responsible = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="отговорник", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="rewards_in_charge", limit_choices_to={"role__in": ["teacher", "admin"], "is_active": True},
        help_text="Кой предава наградата на ученика. За всяка награда може да е различен.",
    )
    stock = models.PositiveIntegerField(
        "общо бройки", null=True, blank=True,
        help_text="Колко са осигурени общо. Празно – без ограничение.",
    )
    is_active = models.BooleanField("продава се", default=True)

    class Meta:
        verbose_name = "привилегия"
        verbose_name_plural = "привилегии"
        ordering = ["price"]

    def __str__(self):
        return f"{self.name} ({coins_text(self.price)})"

    @property
    def is_cosmetic(self):
        """Титлите и рамките са само за външен вид – учителят не ги отбелязва."""
        return self.kind in (self.Kind.TITLE, self.Kind.FRAME)

    @property
    def left(self):
        """Колко бройки остават; None – без ограничение."""
        return None if self.stock is None else max(0, self.stock - self.purchases.count())

    @property
    def is_sold_out(self):
        return self.left == 0

    @property
    def handed_over_by(self):
        """Отговорникът; None – може всеки учител (или отговорникът вече не е активен)."""
        person = self.responsible
        return person if person is not None and person.is_active else None

    def clean(self):
        if self.kind == self.Kind.SPONSOR and not self.sponsor_id:
            raise ValidationError({"sponsor": "Изберете външния контрибутор."})
        if self.kind != self.Kind.SPONSOR and self.sponsor_id:
            raise ValidationError({"sponsor": "Контрибутор се избира само за награда от външен контрибутор."})
        if self.kind == self.Kind.SPONSOR and not self.responsible_id:
            raise ValidationError({"responsible": "Изберете отговорник, който ще предава наградата."})
        if self.kind == self.Kind.FRAME and not self.frame_style:
            raise ValidationError({"frame_style": "Изберете вид на рамката."})


class Purchase(models.Model):
    """Купена привилегия. Учителят я отбелязва като използвана (Ф9)."""

    student = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="ученик",
                                on_delete=models.PROTECT, related_name="purchases")
    privilege = models.ForeignKey(Privilege, verbose_name="привилегия", on_delete=models.PROTECT,
                                  related_name="purchases")
    # Цената се записва, защото администраторът може да я промени по-късно.
    price_paid = models.PositiveIntegerField("платена цена")
    claim = models.ForeignKey("missions.Claim", verbose_name="спечелена от заявка", on_delete=models.SET_NULL,
                              null=True, blank=True, related_name="rewards")
    purchased_at = models.DateTimeField("купена на", auto_now_add=True)

    used_at = models.DateTimeField("използвана на", null=True, blank=True)
    used_for_mission = models.ForeignKey("missions.Mission", verbose_name="за мисия", on_delete=models.PROTECT,
                                         null=True, blank=True, related_name="+")
    marked_used_by = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="отбелязана от",
                                       on_delete=models.PROTECT, null=True, blank=True, related_name="+")

    class Meta:
        verbose_name = "покупка"
        verbose_name_plural = "покупки"
        ordering = ["-purchased_at"]

    def __str__(self):
        return f"{self.student}: {self.privilege.name}"

    @property
    def is_used(self):
        return self.used_at is not None
