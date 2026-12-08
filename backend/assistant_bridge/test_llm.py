"""
Разговорът с езиковия модел (llm/): формати, проверки на отговорите и грешки.
Ползва тестовия модел (llm/providers/fake.py), без интернет и без ключ.
"""
import importlib
from types import SimpleNamespace as Item
from unittest.mock import MagicMock, patch

import httpx
import openai
from django.test import SimpleTestCase, override_settings

from .client import AssistantUnavailable, call
from .llm.logic import plain
from .llm.providers import ProviderError, ToolCall
from .llm.providers.base import status_error
from .llm.providers.openai_provider import OpenAIProvider

FAKE = {"provider": "fake", "model": "тестов"}
MISSION = {"title": "Репортаж", "description": "Направи репортаж за събитие.", "criteria": "Връзка към статия."}
GUILDS = [{"name": "Техничари"}, {"name": "Артисти"}]
TOOLS = [{
    "name": "free_rooms",
    "description": "Свободни кабинети",
    "parameters": {"type": "object", "properties": {"day": {"type": "string"}, "period": {"type": "string"}},
                   "required": ["day", "period"], "additionalProperties": False},
}]


def ask(action, payload, model=FAKE):
    return call(action, payload, model)


class ActionTests(SimpleTestCase):
    """Действията на асистента с тестовия модел."""

    def test_hint(self):
        self.assertTrue(ask("hint", {"mission": MISSION})["hint"])

    def test_diagnose_explains_the_problems(self):
        problem = {"title": "Активни мисии с изтекъл срок", "count": 2, "advice": "Могат да се спрат.", "fix": "Спри"}
        self.assertTrue(ask("diagnose", {"problems": [problem]})["answer"])
        with self.assertRaises(AssistantUnavailable), self.assertLogs("questboard.assistant", "ERROR"):
            ask("diagnose", {"problems": []})  # празен списък: заявката е невалидна

    def test_draft_team_and_badge_are_limited(self):
        body = {"idea": "Училищен подкаст", "guilds": GUILDS, "max_xp": 100}
        draft = ask("mission_draft", {**body, "badges": [{"name": "Екипен дух"}], "team_limit": 10})
        self.assertEqual((draft["team_min"], draft["team_max"], draft["badge"]), (2, 10, "Екипен дух"))
        self.assertEqual(ask("mission_draft", body)["badge"], "")

    def test_quiz_draft_keeps_only_valid_questions(self):
        body = {"topic": "Основи на Python", "guild": "Техничари", "count": 10, "seconds": 12}
        self.assertEqual(len(ask("quiz_draft", body)["questions"]), 3)  # този с еднакви отговори отпада
        with patch("assistant_bridge.llm.providers.fake.FakeProvider.json", return_value={"questions": [{"text": "x"}]}), \
                self.assertRaises(AssistantUnavailable):
            ask("quiz_draft", body)

    def test_unexpected_error_is_a_clear_message(self):
        with patch("assistant_bridge.llm.providers.fake.FakeProvider.choose_tool",
                   side_effect=RuntimeError("прекъсната връзка")), \
                self.assertLogs("questboard.assistant", "ERROR"), \
                self.assertRaises(AssistantUnavailable) as caught:
            ask("query_plan", {"question": "Здравей", "tools": TOOLS})
        self.assertNotIn("прекъсната", str(caught.exception))

    def test_date_and_role_reach_the_model(self):
        seen = []
        with patch("assistant_bridge.llm.providers.fake.FakeProvider.choose_tool",
                   side_effect=lambda s, u, t: seen.append(s) or "Добре."):
            ask("query_plan", {"question": "Коя година е?", "tools": TOOLS,
                               "context": {"now": "вторник, 24 ноември 2026 г., 14:05", "role": "Учител"}})
        self.assertIn("24 ноември 2026", seen[0])
        self.assertIn("Учител", seen[0])

    def test_history_reaches_the_model(self):
        history = [{"role": "user", "text": "Кога има час Учител-3?"}, {"role": "assistant", "text": "В сряда."}]
        body = {"question": "А в четвъртък?", "history": history}
        seen = []
        with patch("assistant_bridge.llm.providers.fake.FakeProvider.choose_tool",
                   side_effect=lambda s, u, t: seen.append(u) or "Добре."), \
                patch("assistant_bridge.llm.providers.fake.FakeProvider.text",
                      side_effect=lambda s, u: seen.append(u) or "Добре."):
            ask("query_plan", {**body, "tools": TOOLS})
            ask("query_answer", {**body, "tool": "x", "data": {}})
        self.assertEqual(len(seen), 2)
        for text in seen:
            self.assertIn("Учител-3", text)
            self.assertIn("А в четвъртък?", text)
        with self.assertRaises(AssistantUnavailable), self.assertLogs("questboard.assistant", "ERROR"):
            ask("query_plan", {**body, "history": [{"role": "system", "text": "x"}], "tools": TOOLS})

    def test_draft_is_valid_and_uses_known_guild(self):
        draft = ask("mission_draft", {"idea": "Помощ в библиотеката", "guilds": GUILDS, "max_xp": 100})
        self.assertIn(draft["guild"], ["Техничари", "Артисти"])

    def test_draft_xp_is_limited_by_game_rules(self):
        draft = ask("mission_draft", {"idea": "Помощ в библиотеката", "guilds": GUILDS, "max_xp": 25})
        self.assertEqual(draft["xp"], 25)  # тестовият модел предлага 40

    def test_draft_with_unknown_guild_is_rejected(self):
        bad = {"title": "Мисия", "description": "Описание на мисията", "criteria": "Критерий", "guild": "Пирати", "xp": 30}
        with patch("assistant_bridge.llm.providers.fake.FakeProvider.json", return_value=bad), \
                self.assertRaisesMessage(AssistantUnavailable, "несъществуваща гилдия"):
            ask("mission_draft", {"idea": "идея за мисия", "guilds": GUILDS, "max_xp": 100})

    def test_draft_with_missing_fields_is_rejected(self):
        with patch("assistant_bridge.llm.providers.fake.FakeProvider.json", return_value={"title": "Само заглавие"}), \
                self.assertRaisesMessage(AssistantUnavailable, "неочакван формат"):
            ask("mission_draft", {"idea": "идея за мисия", "guilds": GUILDS, "max_xp": 100})

    def test_plan_chooses_tool(self):
        self.assertEqual(ask("query_plan", {"question": "free_rooms сега?", "tools": TOOLS})["tool"], "free_rooms")

    def test_plan_answers_with_text_when_no_tool_fits(self):
        plan = ask("query_plan", {"question": "Колко е часът?", "tools": TOOLS})
        self.assertIsNone(plan["tool"])
        self.assertTrue(plan["answer"])

    def test_plan_rejects_tool_that_was_not_offered(self):
        with patch("assistant_bridge.llm.providers.fake.FakeProvider.choose_tool", return_value=ToolCall("delete_everything")), \
                self.assertRaisesMessage(AssistantUnavailable, "не е разрешена"):
            ask("query_plan", {"question": "?", "tools": TOOLS})

    def test_answer(self):
        answer = ask("query_answer", {"question": "Свободни кабинети?", "tool": "free_rooms", "data": {"rooms": ["101"]}})
        self.assertTrue(answer["answer"])

    def test_model_error_gives_clear_message(self):
        with patch("assistant_bridge.llm.providers.fake.FakeProvider.text",
                   side_effect=ProviderError("Claude не отговори навреме.")), \
                self.assertRaisesMessage(AssistantUnavailable, "Claude не отговори навреме."):
            ask("hint", {"mission": MISSION})

    @override_settings(LLM_API_KEYS={"claude": "", "gemini": "", "openai": ""})
    def test_missing_api_key_gives_clear_message(self):
        with self.assertRaisesMessage(AssistantUnavailable, "липсва API ключ"):
            ask("hint", {"mission": MISSION}, {"provider": "claude", "model": "claude-opus-5-5"})

    @override_settings(ASSISTANT_ALLOW_FAKE=False)
    def test_fake_model_is_only_for_tests(self):
        with self.assertRaisesMessage(AssistantUnavailable, "Тестовият модел е изключен"):
            ask("hint", {"mission": MISSION})

    def test_request_without_model_is_rejected(self):
        with self.assertRaises(AssistantUnavailable), self.assertLogs("questboard.assistant", "ERROR"):
            ask("hint", {"mission": MISSION}, {"provider": "fake", "model": ""})

    def test_invalid_json_from_model_gives_clear_message(self):
        with patch("assistant_bridge.llm.providers.fake.FakeProvider.json", side_effect=ValueError("not json")), \
                self.assertRaisesMessage(AssistantUnavailable, "неочакван формат"):
            ask("mission_draft", {"idea": "идея за мисия", "guilds": GUILDS, "max_xp": 100})

    def test_gemini_timeouts_of_both_http_libraries_are_caught(self):
        from .llm.providers import gemini

        for name in ("httpx", "httpx2"):
            try:
                library = importlib.import_module(name)
            except ImportError:
                continue
            provider = gemini.GeminiProvider("ключ", "модел")
            for error, text in ((library.ConnectTimeout("x"), "не отговори"), (library.ConnectError("x"), "Няма връзка")):
                with patch.object(provider, "client") as client_mock:
                    client_mock.models.generate_content.side_effect = error
                    with self.assertRaisesRegex(ProviderError, text):
                        provider.text("с", "в")


class CheckTests(SimpleTestCase):
    """Бутонът „Провери асистента“: една кратка заявка към модела (llm/logic.py → check_model)."""

    def check(self, provider="fake", model="тестов"):
        from .llm.logic import check_model
        from .llm.schemas import CheckRequest
        return check_model(CheckRequest(provider=provider, model=model))

    def test_success(self):
        result = self.check()
        self.assertTrue(result.ok)
        self.assertTrue(result.answer)

    def test_error_and_original_detail(self):
        error = ProviderError("Моделът „x“ е претоварен в момента.", "This model is experiencing high demand")
        with patch("assistant_bridge.llm.providers.fake.FakeProvider.text", side_effect=error):
            result = self.check()
        self.assertFalse(result.ok)
        self.assertIn("претоварен", result.error)
        self.assertIn("high demand", result.detail)

    @override_settings(LLM_API_KEYS={"claude": "", "gemini": "", "openai": ""})
    def test_without_key(self):
        result = self.check("gemini", "gemini-3.5-flash")
        self.assertFalse(result.ok)
        self.assertIn("липсва API ключ за Gemini", result.error)


class ErrorMessageTests(SimpleTestCase):
    """Кодовете на грешки от доставчиците стават ясни съобщения на български."""

    def message(self, code, detail=""):
        return str(status_error("Gemini", "gemini-3.8-flash", code, detail))

    def test_invalid_key(self):
        self.assertIn("Невалиден API ключ", self.message(401))
        self.assertIn("Невалиден API ключ", self.message(400, "API key not valid. Please pass a valid API key."))

    def test_no_access_is_not_called_invalid_key(self):
        self.assertIn("няма достъп до модела „gemini-3.8-flash“", self.message(403))

    def test_unknown_model(self):
        self.assertIn("не съществува", self.message(404))

    def test_overloaded_and_slow(self):
        self.assertIn("претоварен", self.message(503))
        self.assertIn("претоварен", self.message(529))
        self.assertIn("не отговори навреме", self.message(504))

    def test_detail_is_kept_for_the_admin(self):
        self.assertEqual(status_error("Gemini", "m", 503, "high demand").detail, "high demand")


TOOL = Item(name="shop", description="Магазинът", parameters={
    "type": "object", "properties": {}, "required": [], "additionalProperties": False})


def openai_provider(model="gpt-6-luna", output=(), output_text=""):
    result = OpenAIProvider("sk-test", model)
    result.client = MagicMock()
    result.client.responses.create.return_value = Item(output=list(output), output_text=output_text)
    return result


def sent(target):
    return target.client.responses.create.call_args.kwargs


class OpenAIProviderTests(SimpleTestCase):
    """OpenAI през Responses API, без истински заявки."""

    def test_tool_call(self):
        target = openai_provider(output=[Item(type="reasoning"), Item(type="function_call", name="shop", arguments='{"a": "1"}')])
        tool_call = target.choose_tool("правила", "въпрос", [TOOL])
        self.assertEqual((tool_call.name, tool_call.arguments), ("shop", {"a": "1"}))
        tool = sent(target)["tools"][0]
        self.assertEqual((tool["type"], tool["name"], tool["strict"]), ("function", "shop", True))
        self.assertEqual(sent(target)["reasoning"], {"effort": "low"})
        self.assertFalse(sent(target)["store"])

    def test_answer_without_a_tool(self):
        message = Item(type="message", content=[Item(type="output_text")])
        self.assertEqual(openai_provider(output=[message], output_text=" Здравей ").choose_tool("п", "в", [TOOL]), "Здравей")

    def test_json(self):
        target = openai_provider(output_text='{"title": "Подкаст"}')
        self.assertEqual(target.json("п", "в", {"type": "object"}), {"title": "Подкаст"})
        self.assertTrue(sent(target)["text"]["format"]["strict"])

    def test_models_without_reasoning_get_no_effort(self):
        target = openai_provider(model="gpt-4.1-mini", output_text="да")
        target.text("п", "в")
        self.assertNotIn("reasoning", sent(target))

    def test_refusal(self):
        message = Item(type="message", content=[Item(type="refusal")])
        with self.assertRaisesRegex(ProviderError, "отказа"):
            openai_provider(output=[message]).text("п", "в")

    def test_error_text_is_for_the_admin_only(self):
        target = openai_provider()
        error = openai.BadRequestError("тайна подробност", response=httpx.Response(
            400, request=httpx.Request("POST", "https://api.openai.com")), body=None)
        target.client.responses.create.side_effect = error
        with self.assertRaises(ProviderError) as caught:
            target.text("п", "в")
        self.assertNotIn("тайна", str(caught.exception))
        self.assertIn("тайна", caught.exception.detail)


class PlainTextTests(SimpleTestCase):
    def test_no_long_dashes(self):
        self.assertEqual(plain("Подсказка — 2 монети"), "Подсказка - 2 монети")
