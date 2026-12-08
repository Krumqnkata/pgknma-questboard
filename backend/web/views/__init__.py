"""
Изгледите на Django, които остават извън уеб приложението (React):
файловете с проверка на правата, логата, частите за телефона (PWA),
страницата за изтекла форма и шегата за ботовете.
Самите страници са в frontend/, а данните им идват от api/app/.
"""
from .app import favicon, manifest, offline, service_worker  # noqa: F401
from .branding import school_logo, sponsor_logo  # noqa: F401
from .evidence import evidence_file, mission_file  # noqa: F401
from .not_wordpress import not_wordpress  # noqa: F401
from .spa import spa  # noqa: F401
