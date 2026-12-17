"""Вспомогательные функции форматирования и безопасного вывода HTML."""

from __future__ import annotations

import datetime
import html


def esc(val: object) -> str:
    return html.escape("" if val is None else str(val), quote=True)


def fmt_money(amount: float | int | None) -> str:
    val = float(amount or 0)
    return f"{val:,.0f} ₽".replace(",", " ")


def calc_days(start_str: str, end_str: str) -> int:
    try:
        d1 = datetime.date.fromisoformat(start_str)
        d2 = datetime.date.fromisoformat(end_str)
        return max(0, (d2 - d1).days + 1)
    except ValueError:
        return 0


def status_badge(status: str) -> str:
    css = {
        "Активен": "badge-green",
        "В отпуске": "badge-amber",
        "Уволен": "badge-gray",
        "Запланирован": "badge-blue",
        "Завершён": "badge-green",
        "Отменён": "badge-gray",
    }.get(status, "badge-gray")
    return f'<span class="badge {css}">{esc(status)}</span>'
