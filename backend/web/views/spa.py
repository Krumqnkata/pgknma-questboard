"""
Уеб приложението (React, папка frontend/): една HTML страница за всички адреси на сайта.

Django връща един и същ файл (static/app/index.html) за /, /missions/5/, /shop/ и т.н.,
а React показва страницата според адреса. Данните идват от API-то (/api/app/).
Адресите остават същите като преди, затова връзките в известията и от асистента работят.

Файлът се прави с „npm run build“ в папка frontend/ и е качен в git,
затова на сървъра не трябва Node.js.
"""
from django.conf import settings
from django.http import HttpResponse
from django.middleware.csrf import get_token
from django.views.decorators.cache import never_cache

INDEX = settings.BASE_DIR / "static" / "app" / "index.html"
NOT_BUILT = ("Уеб приложението не е компилирано. В папка frontend/ пуснете:\n"
             "    npm install\n    npm run build\n")


@never_cache  # след нова версия браузърът веднага взима новите файлове
def spa(request, **kwargs):
    try:
        html = INDEX.read_text(encoding="utf-8")
    except FileNotFoundError:
        return HttpResponse(NOT_BUILT, status=503, content_type="text/plain; charset=utf-8")
    get_token(request)  # бисквитката с CSRF ключа за действията от приложението
    return HttpResponse(html)
