"""
Django форма → JSON за браузъра.

Формите с много полета (мисия, домашна, тест, въпрос, бонус, смяна на парола)
са описани веднъж в Python (web/forms.py). Браузърът получава списък с полетата:
етикет, вид, подсказка, възможности за избор и текущата стойност, и рисува
формата сам (frontend/src/components/Form.jsx). При запис сървърът проверява
данните със същата форма и връща грешките до всяко поле.
"""
from datetime import datetime

from django.utils import timezone
from django.utils.html import strip_tags
from rest_framework import status
from rest_framework.response import Response

# Видовете полета, които браузърът познава (Form.jsx). Останалите са обикновен текст.
WIDGETS = {
    "textarea": "textarea",
    "number": "number",
    "email": "email",
    "password": "password",
    "select": "select",
    "checkbox": "checkbox",
    "checkboxselectmultiple": "checkboxes",
    "selectmultiple": "checkboxes",
    "datetime": "datetime-local",
    "multiplefile": "files",
    "clearablefile": "files",
}
ATTRS = ("min", "max", "maxlength", "minlength", "placeholder", "rows", "accept", "autocomplete")


def _value(value):
    """Стойността на полето във вид, който браузърът разбира."""
    if value is None:
        return ""
    if isinstance(value, datetime):
        # Django вече я е превърнал в местно време (без зона); ако не, превръщаме я ние.
        local = timezone.localtime(value) if timezone.is_aware(value) else value
        return local.strftime("%Y-%m-%dT%H:%M")
    if isinstance(value, bool):
        return value
    if isinstance(value, (list, tuple)):
        return [str(getattr(item, "pk", item)) for item in value]
    return str(getattr(value, "pk", value))


def plain_help(text):
    """
    Помощният текст като обикновен текст. Django понякога го дава като HTML
    (правилата за паролата са списък <ul><li>), а сайтът показва само текст.
    """
    text = str(text or "")
    if "<" not in text:
        return text
    return " ".join(strip_tags(text.replace("</li>", " ")).split())


def field_schema(bound):
    field = bound.field
    kind = WIDGETS.get(bound.widget_type, "text")
    item = {
        "name": bound.name,
        "label": str(bound.label or ""),
        "help": plain_help(field.help_text),
        "required": field.required,
        "type": kind,
        "value": [] if kind == "files" else _value(bound.value()),
        "attrs": {key: value for key, value in field.widget.attrs.items() if key in ATTRS},
    }
    if kind in ("select", "checkboxes"):
        # Празният избор на Django е „---------“; показваме „Изберете“.
        item["choices"] = [{"value": str(value), "label": str(label).strip("-") or "Изберете"}
                           for value, label in field.choices]
    if kind == "checkboxes" and not isinstance(item["value"], list):
        item["value"] = [item["value"]] if item["value"] else []
    return item


def form_schema(form):
    """Полетата на формата. При мисиите: кои са основни и кои са в „Още настройки“."""
    schema = {"fields": [field_schema(bound) for bound in form]}
    if hasattr(form, "MAIN"):
        schema["main"] = [name for name in form.MAIN if name in form.fields]
        schema["more_summary"] = form.more_summary
        schema["more_open"] = form.more_open
    return schema


def form_errors(form, code=status.HTTP_400_BAD_REQUEST):
    """
    Грешките на формата: {"errors": {"поле": ["текст", ...]}}.
    Общите грешки (не за едно поле) са под ключ "__all__".
    """
    errors = {name: [item["message"] for item in items] for name, items in form.errors.get_json_data().items()}
    detail = errors["__all__"][0] if "__all__" in errors else "Проверете полетата, отбелязани в червено."
    return Response({"detail": detail, "errors": errors}, status=code)
