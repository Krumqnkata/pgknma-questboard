"""
Връзката между правилата на сайта (services.py) и езиковия модел (llm/).

Браузърът никога не говори с модела директно: само Django, с ключовете от .env.
Всяко действие получава избрания в администрацията доставчик и модел,
проверява данните (llm/schemas.py) и вика логиката (llm/logic.py).

    client.call("hint", {"mission": {...}})  →  {"hint": "...", "provider": "claude"}

Ако моделът не отговори или върне нещо невалидно, се хвърля AssistantUnavailable
с ясно съобщение, а останалата част от платформата продължава да работи.
"""
import logging

from django.conf import settings
from pydantic import ValidationError

from economy.models import GameSettings

from .llm import logic
from .llm.providers import ProviderError
from .llm.schemas import (
    AnswerRequest, CheckRequest, DiagnoseRequest, DraftRequest, HintRequest, PlanRequest, QuizDraftRequest,
)

logger = logging.getLogger("questboard.assistant")

NAMES = dict(GameSettings.LlmProvider.choices)

# Действията на асистента: име → (формат на заявката, функция в llm/logic.py)
ACTIONS = {
    "hint": (HintRequest, logic.make_hint),                  # подсказка по мисия (Ф10)
    "mission_draft": (DraftRequest, logic.make_draft),       # чернова на мисия (Ф11)
    "query_plan": (PlanRequest, logic.plan_query),           # коя справка да се изпълни
    "query_answer": (AnswerRequest, logic.answer_query),     # отговорът от данните на справката
    "quiz_draft": (QuizDraftRequest, logic.make_quiz),       # въпроси за тест на гилдия
    "diagnose": (DiagnoseRequest, logic.explain_problems),   # обяснение на проблемите в системата
}


class AssistantUnavailable(Exception):
    """Асистентът не можа да отговори. Текстът се показва на потребителя."""


def provider_keys():
    """За кои доставчици има API ключ в .env: {"gemini": True, ...}. Самите ключове не се показват."""
    return {name: bool(settings.LLM_API_KEYS.get(name)) for name in NAMES}


def check_assistant_health(provider=None):
    """
    За администрацията: има ли ключ за избрания доставчик.
    Връща (True/False, съобщение). Без заявка към модела: за нея е бутонът „Провери асистента“.
    """
    if not provider:
        return True, "готов"
    name = NAMES.get(provider, provider)
    if not provider_keys().get(provider):
        return False, f"в .env няма API ключ за {name}"
    return True, f"има API ключ за {name}"


def check_model():
    """
    Бутонът „Провери асистента“: една кратка заявка към избрания модел.
    Връща (True/False, съобщение), при грешка и оригиналния текст на доставчика.
    """
    choice = GameSettings.load().assistant_model()
    label = f"{NAMES.get(choice['provider'], choice['provider'])}, {choice['model']}"
    result = logic.check_model(CheckRequest(**choice))
    if result.ok:
        return True, f"{label} работи. Отговори за {result.seconds} s: „{result.answer}“"
    detail = f" (отговор на доставчика: {result.detail})" if result.detail else ""
    return False, f"{label}: {result.error}{detail}"


def call(action, payload, model=None):
    """
    Изпълнява действие на асистента и връща отговора (речник) или хвърля AssistantUnavailable.
    model: по желание друг доставчик и модел {"provider", "model"} (за контролните случаи).
    """
    request_class, function = ACTIONS[action]
    try:
        request = request_class.model_validate({**(model or GameSettings.load().assistant_model()), **payload})
    except ValidationError:
        logger.exception("Непълни данни за асистента (%s)", action)
        raise AssistantUnavailable("Асистентът не можа да обработи заявката. Опитайте отново.")
    try:
        return function(request).model_dump()
    except ProviderError as error:
        # Грешка при езиковия модел: съобщението вече е ясно и на български.
        raise AssistantUnavailable(str(error))
    except Exception:
        # Нещо непредвидено: потребителят вижда ясно съобщение, а подробностите остават в журнала.
        logger.exception("Неочаквана грешка в асистента (%s)", action)
        raise AssistantUnavailable("Асистентът не можа да отговори. Опитайте отново.")
