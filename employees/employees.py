"""Модуль «Сотрудники»: просмотр, добавление, редактирование и удаление."""

from __future__ import annotations

import datetime

from database.db import EMPLOYEE_STATUSES, get_connection
from ui.helpers import esc, fmt_money, status_badge


def render_employees(query: dict[str, list[str]]) -> tuple[str, str]:
    edit_id = query.get("edit", [""])[0]
    with get_connection() as conn:
        positions = conn.execute("SELECT id, title, salary FROM positions ORDER BY title").fetchall()
        employees = conn.execute(
            """
            SELECT e.*, p.title AS position_title, p.salary
            FROM employees e
            JOIN positions p ON p.id = e.position_id
            ORDER BY e.id DESC
            """
        ).fetchall()
        editing = None
        if edit_id.isdigit():
            editing = conn.execute("SELECT * FROM employees WHERE id = ?", (int(edit_id),)).fetchone()

    pos_options = "".join(
        f'<option value="{p["id"]}"{" selected" if editing and editing["position_id"] == p["id"] else ""}>'
        f'{esc(p["title"])} ({fmt_money(p["salary"])})</option>'
        for p in positions
    )
    status_options = "".join(
        f'<option value="{esc(s)}"{" selected" if editing and editing["status"] == s else ""}>{esc(s)}</option>'
        for s in EMPLOYEE_STATUSES
    )

    today_str = datetime.date.today().isoformat()
    form_action = "/employees/update" if editing else "/employees/add"
    form_title = "Редактировать сотрудника" if editing else "Добавить сотрудника"
    hidden_id = f'<input type="hidden" name="id" value="{editing["id"]}">' if editing else ""
    cancel_btn = '<a href="/employees" class="btn btn-secondary">Отмена</a>' if editing else ""

    if not positions:
        form_block = (
            '<div class="card"><p>Сначала добавьте хотя бы одну должность в разделе '
            '<a href="/positions">Должности</a>.</p></div>'
        )
    else:
        form_block = f"""
        <div class="card">
          <h2>{form_title}</h2>
          <form method="post" action="{form_action}">
            {hidden_id}
            <div class="form-grid">
              <div class="field">
                <label>ФИО *</label>
                <input type="text" name="full_name" required placeholder="Иванов Иван Иванович"
                       value="{esc(editing['full_name'] if editing else '')}">
              </div>
              <div class="field">
                <label>Должность *</label>
                <select name="position_id" required>{pos_options}</select>
              </div>
              <div class="field">
                <label>Отдел</label>
                <input type="text" name="department" placeholder="ИТ-отдел"
                       value="{esc(editing['department'] if editing else '')}">
              </div>
              <div class="field">
                <label>Дата приёма *</label>
                <input type="date" name="hire_date" required
                       value="{esc(editing['hire_date'] if editing else today_str)}">
              </div>
              <div class="field">
                <label>Телефон</label>
                <input type="text" name="phone" placeholder="+7 (900) 000-00-00"
                       value="{esc(editing['phone'] if editing else '')}">
              </div>
              <div class="field">
                <label>Email</label>
                <input type="email" name="email" placeholder="user@company.ru"
                       value="{esc(editing['email'] if editing else '')}">
              </div>
              <div class="field">
                <label>Статус</label>
                <select name="status">{status_options}</select>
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
    for emp in employees:
        rows_html += f"""
        <tr>
          <td><strong>{esc(emp['full_name'])}</strong></td>
          <td>{esc(emp['position_title'])}</td>
          <td>{esc(emp['department'] or '—')}</td>
          <td>{esc(emp['hire_date'])}</td>
          <td>{esc(emp['phone'] or '—')}<br><small style="color:var(--muted)">{esc(emp['email'])}</small></td>
          <td class="num">{fmt_money(emp['salary'])}</td>
          <td>{status_badge(emp['status'])}</td>
          <td>
            <div class="actions">
              <a href="/employees?edit={emp['id']}" class="btn btn-secondary btn-sm">Изменить</a>
              <form method="post" action="/employees/delete" onsubmit="return confirm('Удалить сотрудника?');">
                <input type="hidden" name="id" value="{emp['id']}">
                <button type="submit" class="btn btn-danger btn-sm">Удалить</button>
              </form>
            </div>
          </td>
        </tr>
        """

    table_block = (
        f"""
        <div class="card">
          <h2>Список сотрудников ({len(employees)})</h2>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ФИО</th>
                  <th>Должность</th>
                  <th>Отдел</th>
                  <th>Дата приёма</th>
                  <th>Контакты</th>
                  <th class="num">Оклад</th>
                  <th>Статус</th>
                  <th>Действия</th>
                </tr>
              </thead>
              <tbody>{rows_html}</tbody>
            </table>
          </div>
        </div>
        """
        if employees
        else '<div class="card"><div class="empty">Сотрудников пока нет.</div></div>'
    )

    return "Сотрудники", f"<h1>Сотрудники</h1>{form_block}{table_block}"


def save_employee(data: dict[str, str], is_update: bool) -> tuple[str, str, str]:
    full_name = data.get("full_name", "")
    position_id = int(data.get("position_id", "0"))
    department = data.get("department", "")
    hire_date = data.get("hire_date", "")
    phone = data.get("phone", "")
    email = data.get("email", "")
    status = data.get("status", "Активен")

    if not full_name or not position_id or not hire_date:
        return "/employees", "Заполните обязательные поля (ФИО, должность, дата приёма).", "err"
    if status not in EMPLOYEE_STATUSES:
        status = "Активен"

    with get_connection() as conn:
        if is_update:
            emp_id = int(data.get("id", "0"))
            conn.execute(
                """
                UPDATE employees
                SET full_name=?, position_id=?, department=?, hire_date=?, phone=?, email=?, status=?
                WHERE id=?
                """,
                (full_name, position_id, department, hire_date, phone, email, status, emp_id),
            )
            return "/employees", "Данные сотрудника обновлены.", "ok"

        conn.execute(
            """
            INSERT INTO employees (full_name, position_id, department, hire_date, phone, email, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (full_name, position_id, department, hire_date, phone, email, status),
        )
        return "/employees", "Сотрудник добавлен.", "ok"


def delete_employee(data: dict[str, str]) -> tuple[str, str, str]:
    emp_id = int(data.get("id", "0"))
    with get_connection() as conn:
        conn.execute("DELETE FROM employees WHERE id = ?", (emp_id,))
    return "/employees", "Сотрудник удалён.", "ok"
