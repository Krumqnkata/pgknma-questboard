"""
Аватари на учениците: шарка от квадратчета, без снимки.

Шарката е 5×5 квадратчета, огледални отляво надясно (като иконите в GitHub).
Кои квадратчета са запълнени, се решава от SHA-256 на номера на ученика и
числото avatar_seed. Ученикът може да поиска „нова шарка“: тогава числото
се увеличава с 1 и шарката става друга. Браузърът рисува квадратчетата
(frontend/src/components/Avatar.jsx) в цвета на гилдията, с рамката, ако е купена.
"""
import hashlib


SIZE = 5


def cells_for(user):
    """Кои квадратчета (колона, ред) са запълнени. Винаги поне 5, за да не е празна шарката."""
    digest = hashlib.sha256(f"questboard:{user.pk}:{user.avatar_seed}".encode()).digest()
    bits = int.from_bytes(digest[:8], "big")
    half = (SIZE + 1) // 2  # 3 колони; другите 2 са огледални
    cells = set()
    for row in range(SIZE):
        for col in range(half):
            if bits >> (row * half + col) & 1:
                cells.update({(col, row), (SIZE - 1 - col, row)})
    if len(cells) < 5:
        cells.update({(2, row) for row in range(SIZE)})  # средната колона
    return sorted(cells)
