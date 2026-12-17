"""Модуль «Должности»: справочник должностей и окладов."""

from __future__ import annotations

import sqlite3

from database.db import get_connection
from ui.helpers import esc, fmt_money


def render_positions(query: dict[str, list[str]]) -> tuple[str, str]:
    edit_id = query.get("edit", [""])[0]
    with get_connection() as conn:
        positions = conn.execute(
            """
            SELECT p.*, COUNT(e.id) AS emp_count
            FROM positions p
            LEFT JOIN employees e ON e.position_id = p.id AND e.status != 'Уволен'
            GROUP BY p.id
            ORDER BY p.title
            """
        ).fetchall()
        editing = None
        if edit_id.isdigit():
            editing = conn.execute("SELECT * FROM positions WHERE id = ?", (int(edit_id),)).fetchone()

    form_action = "/positions/update" if editing else "/positions/add"
    form_title = "Редактировать должность" if editing else "Добавить должность"
    hidden_id = f'<input type="hidden" name="id" value="{editing["id"]}">' if editing else ""
    cancel_btn = '<a href="/positions" class="btn btn-secondary">Отмена</a>' if editing else ""

    form_block = f"""
    <div class="card">
      <h2>{form_title}</h2>
      <form method="post" action="{form_action}">
        {hidden_id}
        <div class="form-grid">
          <div class="field">
            <label>Название должности *</label>
            <input type="text" name="title" required placeholder="Например: Инженер"
                   value="{esc(editing['title'] if editing else '')}">
          </div>
          <div class="field">
            <label>Оклад (₽) *</label>
            <input type="number" name="salary" min="0" step="100" required placeholder="100000"
                   value="{esc(int(editing['salary']) if editing else '')}">
          </div>
          <div class="field">
            <label>Описание</label>
            <input type="text" name="description" placeholder="Краткие обязанности"
                   value="{esc(editing['description'] if editing else '')}">
          </div>
          <div class="field" style="flex-direction:row; gap:8px;">
            <button type="submit" class="btn btn-primary">{'Сохранить' if editing else 'Добавить'}</button>
            {cancel_btn}
          </div>
        </div>
      </form>
    </div>
    """

    rows_html = ""
    for pos in positions:
        rows_html += f"""
        <tr>
          <td><strong>{esc(pos['title'])}</strong></td>
          <td class="num">{fmt_money(pos['salary'])}</td>
          <td>{esc(pos['description'] or '—')}</td>
          <td class="num">{pos['emp_count']}</td>
          <td>
            <div class="actions">
              <a href="/positions?edit={pos['id']}" class="btn btn-secondary btn-sm">Изменить</a>
              <form method="post" action="/positions/delete" onsubmit="return confirm('Удалить должность?');">
                <input type="hidden" name="id" value="{pos['id']}">
                <button type="submit" class="btn btn-danger btn-sm">Удалить</button>
              </form>
            </div>
          </td>
        </tr>
        """

    table_block = (
        f"""
        <div class="card">
          <h2>Справочник должностей ({len(positions)})</h2>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Должность</th>
                  <th class="num">Оклад</th>
                  <th>Описание</th>
                  <th class="num">Сотрудников</th>
                  <th>Действия</th>
                </tr>
              </thead>
              <tbody>{rows_html}</tbody>
            </table>
          </div>
        </div>
        """
        if positions
        else '<div class="card"><div class="empty">Должностей пока нет.</div></div>'
    )

    return "Должности", f"<h1>Должности</h1>{form_block}{table_block}"


def save_position(data: dict[str, str], is_update: bool) -> tuple[str, str, str]:
    title = data.get("title", "")
    salary = float(data.get("salary", "0"))
    description = data.get("description", "")

    if not title or salary < 0:
        return "/positions", "Укажите название должности и корректный оклад.", "err"

    try:
        with get_connection() as conn:
            if is_update:
                pos_id = int(data.get("id", "0"))
                conn.execute(
                    "UPDATE positions SET title=?, salary=?, description=? WHERE id=?",
                    (title, salary, description, pos_id),
                )
                return "/positions", "Должность обновлена.", "ok"

            conn.execute(
                "INSERT INTO positions (title, salary, description) VALUES (?, ?, ?)",
                (title, salary, description),
            )
            return "/positions", "Должность добавлена.", "ok"
    except sqlite3.IntegrityError:
        return "/positions", "Должность с таким названием уже существует.", "err"


def delete_position(data: dict[str, str]) -> tuple[str, str, str]:
    pos_id = int(data.get("id", "0"))
    try:
        with get_connection() as conn:
            conn.execute("DELETE FROM positions WHERE id = ?", (pos_id,))
        return "/positions", "Должность удалена.", "ok"
    except sqlite3.IntegrityError:
        return "/positions", "Нельзя удалить должность, на которой числятся сотрудники.", "err"
