"""
Работа, която трябва да стане „от време на време“, без отделен процес по часовник:
следващото повторение на мисиите (missions/repeats.py) и наградите от приключилите
предизвикателства (missions/challenges.py). Пуска се при отваряне на сайта
(api/app/session.py), но не по-често от веднъж на EVERY секунди.
"""
from django.core.cache import cache

EVERY = 300


def run_if_due():
    if not cache.add("questboard-upkeep", True, EVERY):
        return
    from missions.challenges import settle_finished
    from missions.repeats import renew_repeating

    renew_repeating()
    settle_finished()
