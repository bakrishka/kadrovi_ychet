"""Модуль «Отпуска»: оформление, график и синхронизация статуса сотрудника."""

from __future__ import annotations

import datetime

from database.db import VACATION_STATUSES, VACATION_TYPES, get_connection
from ui.helpers import calc_days, esc, status_badge


def render_vacations() -> tuple[str, str]:
    with get_connection() as conn:
        employees = conn.execute(
            "SELECT id, full_name, department FROM employees WHERE status != 'Уволен' ORDER BY full_name"
        ).fetchall()
        vacations = conn.execute(
            """
            SELECT v.*, e.full_name, e.department, p.title AS position_title
            FROM vacations v
            JOIN employees e ON e.id = v.employee_id
            JOIN positions p ON p.id = e.position_id
            ORDER BY v.start_date DESC, v.id DESC
            """
        ).fetchall()

    emp_options = "".join(
        f'<option value="{e["id"]}">{esc(e["full_name"])} ({esc(e["department"] or "Без отдела")})</option>'
        for e in employees
    )
    type_options = "".join(f'<option value="{esc(t)}">{esc(t)}</option>' for t in VACATION_TYPES)
    status_options = "".join(f'<option value="{esc(s)}">{esc(s)}</option>' for s in VACATION_STATUSES)
    today = datetime.date.today()
    default_start = today.isoformat()
    default_end = (today + datetime.timedelta(days=13)).isoformat()

    if not employees:
        form_block = (
            '<div class="card"><p>Нет активных сотрудников. Сначала добавьте сотрудника в разделе '
            '<a href="/employees">Сотрудники</a>.</p></div>'
        )
    else:
        form_block = f"""
        <div class="card">
          <h2>Оформить отпуск</h2>
          <form method="post" action="/vacations/add">
            <div class="form-grid">
              <div class="field">
                <label>Сотрудник *</label>
                <select name="employee_id" required>{emp_options}</select>
              </div>
              <div class="field">
                <label>Вид отпуска *</label>
                <select name="vac_type">{type_options}</select>
              </div>
              <div class="field">
                <label>Дата начала *</label>
                <input type="date" name="start_date" required value="{default_start}">
              </div>
              <div class="field">
                <label>Дата окончания *</label>
                <input type="date" name="end_date" required value="{default_end}">
              </div>
              <div class="field">
                <label>Статус</label>
                <select name="status">{status_options}</select>
              </div>
              <div class="field">
                <label>Комментарий</label>
                <input type="text" name="comment" placeholder="Необязательно">
              </div>
              <div class="field">
                <button type="submit" class="btn btn-primary">Добавить отпуск</button>
              </div>
            </div>
          </form>
        </div>
        """

    rows_html = ""
    for vac in vacations:
        days = calc_days(vac["start_date"], vac["end_date"])
        inline_status_opts = "".join(
            f'<option value="{esc(s)}"{" selected" if vac["status"] == s else ""}>{esc(s)}</option>'
            for s in VACATION_STATUSES
        )
        rows_html += f"""
        <tr>
          <td><strong>{esc(vac['full_name'])}</strong><br>
              <small style="color:var(--muted)">{esc(vac['position_title'])}</small></td>
          <td>{esc(vac['vac_type'])}</td>
          <td>{esc(vac['start_date'])} — {esc(vac['end_date'])}</td>
          <td class="num">{days} дн.</td>
          <td>{status_badge(vac['status'])}</td>
          <td>{esc(vac['comment'] or '—')}</td>
          <td>
            <div class="actions">
              <form method="post" action="/vacations/status" style="display:flex; gap:4px;">
                <input type="hidden" name="id" value="{vac['id']}">
                <select name="status" style="padding:4px 6px; font-size:12px;">{inline_status_opts}</select>
                <button type="submit" class="btn btn-secondary btn-sm">ОК</button>
              </form>
              <form method="post" action="/vacations/delete" onsubmit="return confirm('Удалить запись об отпуске?');">
                <input type="hidden" name="id" value="{vac['id']}">
                <button type="submit" class="btn btn-danger btn-sm">Удалить</button>
              </form>
            </div>
          </td>
        </tr>
        """

    table_block = (
        f"""
        <div class="card">
          <h2>График отпусков ({len(vacations)})</h2>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Сотрудник</th>
                  <th>Вид</th>
                  <th>Период</th>
                  <th class="num">Дней</th>
                  <th>Статус</th>
                  <th>Комментарий</th>
                  <th>Действия</th>
                </tr>
              </thead>
              <tbody>{rows_html}</tbody>
            </table>
          </div>
        </div>
        """
        if vacations
        else '<div class="card"><div class="empty">Записей об отпусках пока нет.</div></div>'
    )

    return "Отпуска", f"<h1>Отпуска</h1>{form_block}{table_block}"


def add_vacation(data: dict[str, str]) -> tuple[str, str, str]:
    emp_id = int(data.get("employee_id", "0"))
    vac_type = data.get("vac_type", VACATION_TYPES[0])
    start_date = data.get("start_date", "")
    end_date = data.get("end_date", "")
    status = data.get("status", "Запланирован")
    comment = data.get("comment", "")

    if not start_date or not end_date or end_date < start_date:
        return "/vacations", "Дата окончания не может быть раньше даты начала.", "err"
    if status not in VACATION_STATUSES:
        status = "Запланирован"

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO vacations (employee_id, vac_type, start_date, end_date, status, comment)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (emp_id, vac_type, start_date, end_date, status, comment),
        )
        if status == "В отпуске":
            conn.execute("UPDATE employees SET status = 'В отпуске' WHERE id = ?", (emp_id,))
    return "/vacations", "Отпуск добавлен.", "ok"


def update_vacation_status(data: dict[str, str]) -> tuple[str, str, str]:
    vac_id = int(data.get("id", "0"))
    status = data.get("status", "")
    if status not in VACATION_STATUSES:
        return "/vacations", "Некорректный статус.", "err"

    with get_connection() as conn:
        row = conn.execute("SELECT employee_id FROM vacations WHERE id = ?", (vac_id,)).fetchone()
        conn.execute("UPDATE vacations SET status = ? WHERE id = ?", (status, vac_id))
        if row:
            if status == "В отпуске":
                conn.execute("UPDATE employees SET status = 'В отпуске' WHERE id = ?", (row["employee_id"],))
            elif status in ("Завершён", "Отменён"):
                conn.execute(
                    "UPDATE employees SET status = 'Активен' WHERE id = ? AND status = 'В отпуске'",
                    (row["employee_id"],),
                )
    return "/vacations", "Статус отпуска обновлён.", "ok"


def delete_vacation(data: dict[str, str]) -> tuple[str, str, str]:
    vac_id = int(data.get("id", "0"))
    with get_connection() as conn:
        conn.execute("DELETE FROM vacations WHERE id = ?", (vac_id,))
    return "/vacations", "Запись об отпуске удалена.", "ok"
