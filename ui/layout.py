"""Базовый HTML-шаблон, навигация и CSS-стили интерфейса."""

from __future__ import annotations

from ui.helpers import esc

NAV_TABS = [
    ("home", "/", "Главная"),
    ("employees", "/employees", "Сотрудники"),
    ("positions", "/positions", "Должности"),
    ("vacations", "/vacations", "Отпуска"),
    ("search", "/search", "Поиск"),
    ("report", "/report", "Отчёт"),
]


def render_page(title: str, active_tab: str, body: str, msg: str = "", msg_type: str = "ok") -> bytes:
    nav_html = "".join(
        f'<a href="{url}" class="nav-link{" active" if key == active_tab else ""}">{label}</a>'
        for key, url, label in NAV_TABS
    )

    alert_html = ""
    if msg:
        cls = "alert-err" if msg_type == "err" else "alert-ok"
        alert_html = f'<div class="alert {cls}">{esc(msg)}</div>'

    doc = f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)} — Кадровый учёт</title>
<style>
  :root {{
    --bg: #f5f7fa;
    --surface: #ffffff;
    --border: #e2e8f0;
    --text: #1e293b;
    --muted: #64748b;
    --primary: #2563eb;
    --primary-hover: #1d4ed8;
    --danger: #dc2626;
    --radius: 10px;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.5;
  }}
  header {{
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    position: sticky;
    top: 0;
    z-index: 10;
  }}
  .header-inner {{
    max-width: 1120px;
    margin: 0 auto;
    padding: 0 20px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    min-height: 60px;
    flex-wrap: wrap;
  }}
  .brand {{
    font-weight: 700;
    font-size: 18px;
    color: var(--text);
    text-decoration: none;
    display: flex;
    align-items: center;
    gap: 8px;
  }}
  .brand-dot {{
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: var(--primary);
    display: inline-block;
  }}
  nav {{ display: flex; gap: 6px; flex-wrap: wrap; }}
  .nav-link {{
    text-decoration: none;
    color: var(--muted);
    font-weight: 500;
    font-size: 14px;
    padding: 8px 14px;
    border-radius: 8px;
    transition: background .15s, color .15s;
  }}
  .nav-link:hover {{ background: #f1f5f9; color: var(--text); }}
  .nav-link.active {{ background: #eff6ff; color: var(--primary); }}

  main {{
    max-width: 1120px;
    margin: 24px auto 48px;
    padding: 0 20px;
  }}
  h1 {{ font-size: 24px; margin: 0 0 18px; }}
  h2 {{ font-size: 17px; margin: 0 0 14px; }}

  .card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 20px;
    margin-bottom: 20px;
  }}
  .alert {{
    padding: 12px 16px;
    border-radius: 8px;
    margin-bottom: 18px;
    font-size: 14px;
    font-weight: 500;
  }}
  .alert-ok {{ background: #ecfdf5; color: #065f46; border: 1px solid #a7f3d0; }}
  .alert-err {{ background: #fef2f2; color: #991b1b; border: 1px solid #fecaca; }}

  .form-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 12px 16px;
    align-items: end;
  }}
  .field {{ display: flex; flex-direction: column; gap: 5px; }}
  .field label {{ font-size: 13px; font-weight: 500; color: var(--muted); }}
  input, select {{
    padding: 9px 11px;
    border: 1px solid #cbd5e1;
    border-radius: 7px;
    font-size: 14px;
    font-family: inherit;
    background: #fff;
    color: var(--text);
  }}
  input:focus, select:focus {{
    outline: none;
    border-color: var(--primary);
    box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
  }}

  .btn {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    padding: 9px 16px;
    border: none;
    border-radius: 7px;
    font-size: 14px;
    font-weight: 500;
    cursor: pointer;
    text-decoration: none;
    font-family: inherit;
    transition: background .15s;
  }}
  .btn-primary {{ background: var(--primary); color: #fff; }}
  .btn-primary:hover {{ background: var(--primary-hover); }}
  .btn-secondary {{ background: #f1f5f9; color: var(--text); }}
  .btn-secondary:hover {{ background: #e2e8f0; }}
  .btn-danger {{ background: #fee2e2; color: var(--danger); }}
  .btn-danger:hover {{ background: #fecaca; }}
  .btn-sm {{ padding: 5px 10px; font-size: 13px; }}

  .table-wrap {{ overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
  th, td {{
    padding: 11px 12px;
    text-align: left;
    border-bottom: 1px solid var(--border);
    vertical-align: middle;
  }}
  th {{
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    color: var(--muted);
    background: #f8fafc;
    font-weight: 600;
  }}
  tr:last-child td {{ border-bottom: none; }}
  .num {{ text-align: right; white-space: nowrap; }}
  .actions {{ display: flex; gap: 6px; flex-wrap: nowrap; }}
  .actions form {{ margin: 0; }}

  .badge {{
    display: inline-block;
    padding: 3px 9px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 600;
    white-space: nowrap;
  }}
  .badge-green {{ background: #dcfce7; color: #166534; }}
  .badge-amber {{ background: #fef3c7; color: #92400e; }}
  .badge-blue {{ background: #dbeafe; color: #1e40af; }}
  .badge-gray {{ background: #f1f5f9; color: #475569; }}

  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 14px;
    margin-bottom: 20px;
  }}
  .kpi {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 16px 18px;
  }}
  .kpi-label {{ font-size: 13px; color: var(--muted); margin-bottom: 6px; }}
  .kpi-value {{ font-size: 24px; font-weight: 700; color: var(--text); }}

  .menu-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
    gap: 16px;
  }}
  .menu-card {{
    display: block;
    text-decoration: none;
    color: inherit;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 20px;
    transition: border-color .15s, box-shadow .15s;
  }}
  .menu-card:hover {{
    border-color: var(--primary);
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.08);
  }}
  .menu-card h3 {{ margin: 0 0 6px; font-size: 17px; color: var(--primary); }}
  .menu-card p {{ margin: 0; font-size: 14px; color: var(--muted); }}

  .toolbar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 16px;
  }}
  .empty {{
    text-align: center;
    color: var(--muted);
    padding: 28px 12px;
    font-size: 14px;
  }}

  @media print {{
    header, .no-print {{ display: none !important; }}
    body {{ background: #fff; }}
    main {{ margin: 0; padding: 0; max-width: 100%; }}
    .card, .kpi {{ border: 1px solid #ccc; break-inside: avoid; }}
  }}
</style>
</head>
<body>
<header>
  <div class="header-inner">
    <a href="/" class="brand"><span class="brand-dot"></span>Кадровый учёт</a>
    <nav>{nav_html}</nav>
  </div>
</header>
<main>
  {alert_html}
  {body}
</main>
</body>
</html>"""
    return doc.encode("utf-8")
