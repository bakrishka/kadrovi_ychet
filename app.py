#!/usr/bin/env python3
"""
Кадровый учёт — модульное веб-приложение на Python + SQLite.

Запуск:
    python3 app.py --open
"""

from __future__ import annotations

import csv
import io
import os
import sqlite3
import sys
import threading
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from database.db import get_db_path, init_db
from employees.employees import delete_employee, render_employees, save_employee
from home.home import render_home
from positions.positions import delete_position, render_positions, save_position
from report.report import get_employees_csv_data, get_vacations_csv_data, render_report
from search.search import render_search
from ui.layout import render_page
from vacations.vacations import (
    add_vacation,
    delete_vacation,
    render_vacations,
    update_vacation_status,
)

HOST = "127.0.0.1"
PORT = int(os.environ.get("PORT", "8000"))


class HRRequestHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        print(f"[{self.log_date_time_string()}] {format % args}")

    def send_html(self, content: bytes, status: int = HTTPStatus.OK) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def send_csv(self, filename: str, headers: list[str], rows: list[list[object]]) -> None:
        buf = io.StringIO()
        buf.write("\ufeff")  # UTF-8 BOM для корректного открытия в Excel
        writer = csv.writer(buf, delimiter=";")
        writer.writerow(headers)
        writer.writerows(rows)
        data = buf.getvalue().encode("utf-8")

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def redirect(self, path: str, msg: str = "", msg_type: str = "ok") -> None:
        location = path
        if msg:
            sep = "&" if "?" in path else "?"
            qs = urllib.parse.urlencode({"msg": msg, "type": msg_type})
            location = f"{path}{sep}{qs}"
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", location)
        self.end_headers()

    def parse_post(self) -> dict[str, str]:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        parsed = urllib.parse.parse_qs(raw, keep_blank_values=True)
        return {k: v[0].strip() for k, v in parsed.items()}

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = urllib.parse.parse_qs(parsed.query)
        msg = query.get("msg", [""])[0]
        msg_type = query.get("type", ["ok"])[0]

        if path in ("/", "/home"):
            title, body = render_home()
            self.send_html(render_page(title, "home", body, msg, msg_type))
        elif path == "/employees":
            title, body = render_employees(query)
            self.send_html(render_page(title, "employees", body, msg, msg_type))
        elif path == "/positions":
            title, body = render_positions(query)
            self.send_html(render_page(title, "positions", body, msg, msg_type))
        elif path == "/vacations":
            title, body = render_vacations()
            self.send_html(render_page(title, "vacations", body, msg, msg_type))
        elif path == "/search":
            title, body = render_search(query)
            self.send_html(render_page(title, "search", body, msg, msg_type))
        elif path == "/report":
            title, body = render_report()
            self.send_html(render_page(title, "report", body, msg, msg_type))
        elif path == "/report/export_employees.csv":
            headers, rows = get_employees_csv_data()
            self.send_csv("employees_report.csv", headers, rows)
        elif path == "/report/export_vacations.csv":
            headers, rows = get_vacations_csv_data()
            self.send_csv("vacations_report.csv", headers, rows)
        else:
            self.send_html(
                render_page(
                    "Не найдено",
                    "",
                    '<div class="card"><h1>404 — Страница не найдена</h1>'
                    '<a href="/" class="btn btn-primary">На главную</a></div>',
                ),
                status=HTTPStatus.NOT_FOUND,
            )

    def do_POST(self) -> None:
        path = urllib.parse.urlparse(self.path).path.rstrip("/")
        data = self.parse_post()

        try:
            routes = {
                "/employees/add": lambda d: save_employee(d, is_update=False),
                "/employees/update": lambda d: save_employee(d, is_update=True),
                "/employees/delete": delete_employee,
                "/positions/add": lambda d: save_position(d, is_update=False),
                "/positions/update": lambda d: save_position(d, is_update=True),
                "/positions/delete": delete_position,
                "/vacations/add": add_vacation,
                "/vacations/status": update_vacation_status,
                "/vacations/delete": delete_vacation,
            }
            handler = routes.get(path)
            if handler:
                target, msg, msg_type = handler(data)
                self.redirect(target, msg, msg_type)
            else:
                self.redirect("/", "Неизвестное действие.", "err")
        except (ValueError, sqlite3.Error) as exc:
            self.redirect("/", f"Ошибка сохранения: {exc}", "err")


def main() -> None:
    init_db()
    try:
        server = ThreadingHTTPServer((HOST, PORT), HRRequestHandler)
    except OSError:
        server = ThreadingHTTPServer((HOST, 0), HRRequestHandler)

    actual_port = server.server_address[1]
    url = f"http://{HOST}:{actual_port}"
    print(f"Сервер «Кадровый учёт» запущен: {url}")
    print(f"База данных SQLite: {get_db_path()}")
    print("Для остановки закройте это окно или нажмите Ctrl+C")

    if "--open" in sys.argv:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nСервер остановлен.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
