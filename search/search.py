"""Модуль «Поиск»: сквозной поиск и фильтрация по сотрудникам и отпускам."""

from __future__ import annotations

from database.db import EMPLOYEE_STATUSES, get_connection
from ui.helpers import calc_days, esc, fmt_money, status_badge


def render_search(query: dict[str, list[str]]) -> tuple[str, str]:
    q = query.get("q", [""])[0].strip()
    position_id = query.get("position_id", [""])[0].strip()
    status = query.get("status", [""])[0].strip()
    vac_from = query.get("vac_from", [""])[0].strip()
    vac_to = query.get("vac_to", [""])[0].strip()

    with get_connection() as conn:
        positions = conn.execute("SELECT id, title FROM positions ORDER BY title").fetchall()

        sql = """
            SELECT e.*, p.title AS position_title, p.salary
            FROM employees e
            JOIN positions p ON p.id = e.position_id
            WHERE 1=1
        """
        params: list[object] = []
        if q:
            like = f"%{q}%"
            sql += " AND (e.full_name LIKE ? OR e.department LIKE ? OR e.phone LIKE ? OR e.email LIKE ? OR p.title LIKE ?)"
            params.extend([like, like, like, like, like])
        if position_id.isdigit():
            sql += " AND e.position_id = ?"
            params.append(int(position_id))
        if status in EMPLOYEE_STATUSES:
            sql += " AND e.status = ?"
            params.append(status)
        sql += " ORDER BY e.full_name"
        found_employees = conn.execute(sql, params).fetchall()

        vac_sql = """
            SELECT v.*, e.full_name, p.title AS position_title
            FROM vacations v
            JOIN employees e ON e.id = v.employee_id
            JOIN positions p ON p.id = e.position_id
            WHERE 1=1
        """
        vac_params: list[object] = []
        if q:
            like = f"%{q}%"
            vac_sql += " AND (e.full_name LIKE ? OR v.vac_type LIKE ? OR v.comment LIKE ? OR p.title LIKE ?)"
            vac_params.extend([like, like, like, like])
        if position_id.isdigit():
            vac_sql += " AND e.position_id = ?"
            vac_params.append(int(position_id))
        if vac_from:
            vac_sql += " AND v.end_date >= ?"
            vac_params.append(vac_from)
        if vac_to:
            vac_sql += " AND v.start_date <= ?"
            vac_params.append(vac_to)
        vac_sql += " ORDER BY v.start_date DESC"
        found_vacations = conn.execute(vac_sql, vac_params).fetchall()

    pos_opts = '<option value="">Все должности</option>' + "".join(
        f'<option value="{p["id"]}"{" selected" if str(p["id"]) == position_id else ""}>{esc(p["title"])}</option>'
        for p in positions
    )
    status_opts = '<option value="">Все статусы</option>' + "".join(
        f'<option value="{esc(s)}"{" selected" if s == status else ""}>{esc(s)}</option>'
        for s in EMPLOYEE_STATUSES
    )

    filter_block = f"""
    <div class="card">
      <h2>Фильтры поиска</h2>
      <form method="get" action="/search">
        <div class="form-grid">
          <div class="field">
            <label>Поиск (ФИО, отдел, должность, контакты)</label>
            <input type="text" name="q" placeholder="Введите текст..." value="{esc(q)}">
          </div>
          <div class="field">
            <label>Должность</label>
            <select name="position_id">{pos_opts}</select>
          </div>
          <div class="field">
            <label>Статус сотрудника</label>
            <select name="status">{status_opts}</select>
          </div>
          <div class="field">
            <label>Отпуск с даты</label>
            <input type="date" name="vac_from" value="{esc(vac_from)}">
          </div>
          <div class="field">
            <label>Отпуск по дату</label>
            <input type="date" name="vac_to" value="{esc(vac_to)}">
          </div>
          <div class="field" style="flex-direction:row; gap:8px;">
            <button type="submit" class="btn btn-primary">Найти</button>
            <a href="/search" class="btn btn-secondary">Сбросить</a>
          </div>
        </div>
      </form>
    </div>
    """

    emp_rows = "".join(
        f"""
        <tr>
          <td><strong>{esc(e['full_name'])}</strong></td>
          <td>{esc(e['position_title'])}</td>
          <td>{esc(e['department'] or '—')}</td>
          <td>{esc(e['phone'] or '—')}</td>
          <td class="num">{fmt_money(e['salary'])}</td>
          <td>{status_badge(e['status'])}</td>
        </tr>
        """
        for e in found_employees
    )
    emp_card = (
        f"""
        <div class="card">
          <h2>Найденные сотрудники ({len(found_employees)})</h2>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ФИО</th>
                  <th>Должность</th>
                  <th>Отдел</th>
                  <th>Телефон</th>
                  <th class="num">Оклад</th>
                  <th>Статус</th>
                </tr>
              </thead>
              <tbody>{emp_rows}</tbody>
            </table>
          </div>
        </div>
        """
        if found_employees
        else '<div class="card"><h2>Найденные сотрудники (0)</h2><div class="empty">Ничего не найдено.</div></div>'
    )

    vac_rows = "".join(
        f"""
        <tr>
          <td><strong>{esc(v['full_name'])}</strong></td>
          <td>{esc(v['position_title'])}</td>
          <td>{esc(v['vac_type'])}</td>
          <td>{esc(v['start_date'])} — {esc(v['end_date'])}</td>
          <td class="num">{calc_days(v['start_date'], v['end_date'])} дн.</td>
          <td>{status_badge(v['status'])}</td>
        </tr>
        """
        for v in found_vacations
    )
    vac_card = (
        f"""
        <div class="card">
          <h2>Найденные отпуска ({len(found_vacations)})</h2>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Сотрудник</th>
                  <th>Должность</th>
                  <th>Вид отпуска</th>
                  <th>Период</th>
                  <th class="num">Дней</th>
                  <th>Статус</th>
                </tr>
              </thead>
              <tbody>{vac_rows}</tbody>
            </table>
          </div>
        </div>
        """
        if found_vacations
        else '<div class="card"><h2>Найденные отпуска (0)</h2><div class="empty">Отпусков по заданным критериям не найдено.</div></div>'
    )

    return "Поиск", f"<h1>Поиск по кадровой базе</h1>{filter_block}{emp_card}{vac_card}"
