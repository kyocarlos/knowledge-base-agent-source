"""Server-rendered pages. Every value goes through escape(); there is no script on any page."""
from __future__ import annotations

from datetime import datetime, timezone
from html import escape

CATEGORY_LABELS = {"CsitStaff": "CSIT 內部", "RdApplicant": "外部 RD（其他部門同事）"}
LEVEL_LABELS = {"ReadOnly": "唯讀", "Editor": "可編輯"}

STYLE = """
:root{--mint:#5eead4;--line:rgba(94,234,212,.22);--muted:#93a7b5}*{box-sizing:border-box}
body{margin:0;min-height:100vh;color:#eef7fa;background:radial-gradient(circle at 0 0,#123247,transparent 38%),radial-gradient(circle at 100% 100%,#0b2f30,transparent 40%),#08111e;font:15px/1.6 "Noto Sans TC","Microsoft JhengHei",system-ui,sans-serif}
a{color:var(--mint)}h1{margin:0;font-size:25px;line-height:1.3}h2{margin:26px 0 8px;font-size:18px}
.center{display:grid;place-items:center;min-height:100vh;padding:20px}.card{width:min(470px,100%);padding:34px;border:1px solid var(--line);border-radius:24px;background:rgba(17,29,45,.94);box-shadow:0 24px 70px rgba(0,0,0,.4)}
.brand{display:flex;gap:16px;align-items:center;margin-bottom:22px}.mark{display:grid;place-items:center;flex:none;width:54px;height:54px;border-radius:15px;background:#0f766e;font-weight:800}.eyebrow{color:#5fd7ee;font-size:12px;font-weight:700;letter-spacing:.08em}
.muted{color:var(--muted);font-size:13px}.note,.error,.done{margin:0 0 16px;padding:10px 13px;border-radius:12px;border:1px solid var(--line);font-size:13px}.error{border-color:#f08a8a;color:#ffd0d0}.done{border-color:var(--mint)}
label{display:block;margin:13px 0 5px;font-size:13px;font-weight:700}input,select{width:100%;padding:12px 14px;border:1px solid rgba(147,167,181,.3);border-radius:12px;color:inherit;background:#050c16;font:inherit}input:focus,select:focus,button:focus-visible,a:focus-visible{outline:2px solid var(--mint);outline-offset:1px}
button,.button{display:inline-block;padding:11px 18px;border:0;border-radius:12px;color:#fff;background:linear-gradient(90deg,#0f766e,#0d8f92);font:inherit;font-weight:700;text-decoration:none;cursor:pointer}.wide{width:100%;margin-top:22px}.plain{border:1px solid var(--line);background:transparent;color:#d5e6ea}.danger{background:#9f3434}
.page{max-width:1120px;margin:auto;padding:28px 20px 60px}.top{display:flex;flex-wrap:wrap;gap:12px;justify-content:space-between;align-items:center;margin-bottom:20px}.top form,.row form{display:inline}.panel{padding:20px;border:1px solid var(--line);border-radius:18px;background:rgba(17,29,45,.8);margin-bottom:18px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:0 18px}.row{display:flex;flex-wrap:wrap;gap:10px;align-items:end;margin-top:14px}.row select{width:auto}.check{display:flex;gap:9px;align-items:center}.check input{width:auto}
.scroll{overflow-x:auto}table{width:100%;border-collapse:collapse}th,td{padding:10px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}.secret{display:block;margin:8px 0;font:700 21px ui-monospace,monospace;letter-spacing:.04em;user-select:all}
"""


def layout(title: str, body: str) -> str:
    return (f'<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{escape(title)}</title><style>{STYLE}</style></head><body>{body}</body></html>")


def _hidden(**values: str) -> str:
    return "".join(f'<input type="hidden" name="{escape(k)}" value="{escape(v)}">' for k, v in values.items())


def _message(error: str = "", done: str = "") -> str:
    return (f'<p class="error" role="alert">{escape(error)}</p>' if error else "") + (f'<p class="done" role="status">{escape(done)}</p>' if done else "")


def _card(name: str, title: str, intro: str, content: str) -> str:
    return layout(f"{title}｜{name}", f'<main class="center"><section class="card"><div class="brand"><div class="mark" aria-hidden="true">島</div><div>'
                  f'<div class="eyebrow">獨立登入服務</div><h1>{escape(name)}</h1><div class="muted">{escape(intro)}</div></div></div>{content}</section></main>')


def login(name: str, csrf: str, return_to: str, account: str = "", error: str = "") -> str:
    return _card(name, "登入", f"請使用{name}帳號登入", _message(error) +
                 f'<p class="note">這裡和 CSIT 系統是分開的帳號，請不要輸入 CSIT 的密碼。</p><form method="post" action="/account/login">{_hidden(csrf=csrf, return_to=return_to)}'
                 f'<label for="account">帳號</label><input id="account" name="account" value="{escape(account)}" autocomplete="username" maxlength="100" required autofocus>'
                 f'<label for="password">密碼</label><input id="password" name="password" type="password" autocomplete="current-password" maxlength="256" required>'
                 f'<button class="wide">登入</button></form><p class="muted">忘記密碼時，請聯絡帳號管理者重新核發。</p>')


def change_password(name: str, csrf: str, return_to: str, forced: bool, error: str = "") -> str:
    intro = "第一次登入，請先更換臨時密碼" if forced else "更換密碼"
    return _card(name, "更換密碼", intro, _message(error) + f'<form method="post" action="/account/password">{_hidden(csrf=csrf, return_to=return_to)}'
                 '<label for="current">目前的密碼</label><input id="current" name="current" type="password" autocomplete="current-password" maxlength="256" required autofocus>'
                 '<label for="new">新密碼（至少 12 個字元）</label><input id="new" name="new" type="password" autocomplete="new-password" minlength="12" maxlength="256" required>'
                 '<label for="again">再輸入一次新密碼</label><input id="again" name="again" type="password" autocomplete="new-password" minlength="12" maxlength="256" required>'
                 '<button class="wide">更換密碼</button></form>')


def notice(name: str, title: str, text: str, action: str = "") -> str:
    return _card(name, title, title, f"<p>{escape(text)}</p>{action}")


def logout(name: str, csrf: str, target: str) -> str:
    return notice(name, "登出", "要結束登入嗎？", f'<form method="post" action="/account/logout">{_hidden(csrf=csrf, return_to=target)}<button class="wide">登出</button></form>')


def home(name: str, csrf: str, account: dict) -> str:
    admin = '<p><a class="button" href="/admin/accounts">帳號管理</a></p>' if account["is_admin"] else ""
    return notice(name, "已登入", f"{account['display_name']}（{account['account']}）",
                  f'{admin}<p><a href="/account/password">更換密碼</a></p><form method="post" action="/account/logout">{_hidden(csrf=csrf, return_to="/account/login")}<button class="plain">登出</button></form>')


def _options(values, selected: str, labels: dict | None = None) -> str:
    return '<option value="">請選擇</option>' + "".join(
        f'<option value="{escape(v)}"{" selected" if v == selected else ""}>{escape((labels or {}).get(v, v))}</option>' for v in values)


def _profile_fields(values: dict, departments, creating: bool) -> str:
    def text(name, label, required=True, extra=""):
        return (f'<div><label for="{name}">{label}{" *" if required else ""}</label><input id="{name}" name="{name}" value="{escape(str(values.get(name) or ""))}"'
                f' maxlength="100" {"required" if required else ""} {extra}></div>')

    # A department removed from the settings stays selectable for the accounts that still have it.
    known = list(departments) + ([values["department"]] if values.get("department") and values["department"] not in departments else [])

    def select(name, label, options, labels=None):
        return f'<div><label for="{name}">{label} *</label><select id="{name}" name="{name}" required>{_options(options, values.get(name) or "", labels)}</select></div>'

    return ('<div class="grid">' + (text("account", "帳號", extra='autocomplete="off"') if creating else "") + text("employee_no", "工號") + text("display_name", "姓名")
            + select("department", "部門", known) + text("team", "團隊", False) + text("position", "職稱") + text("email", "Email", extra='type="email"') + text("extension", "分機", False)
            + select("category", "身分類別", CATEGORY_LABELS, CATEGORY_LABELS) + select("data_access_level", "資料操作權限", LEVEL_LABELS, LEVEL_LABELS)
            + f'</div><label class="check"><input type="checkbox" name="is_admin" value="1"{" checked" if values.get("is_admin") else ""}>可以管理帳號（不等於 KM 管理者）</label>')


def _km_label(row: dict) -> str:
    return {"NotConfigured": "未開通", "Disabled": "已撤銷"}.get(row["km_status"]) or {"User": "一般使用者", "Admin": "KM 管理者"}[row["km_role"]]


def _admin(name: str, csrf: str, title: str, content: str) -> str:
    return layout(f"{title}｜{name}", f'<main class="page"><header class="top"><div><div class="eyebrow">{escape(name)}</div><h1>{escape(title)}</h1></div><div>'
                  f'<a class="button plain" href="/account/password">更換密碼</a> <form method="post" action="/account/logout">{_hidden(csrf=csrf, return_to="/account/login")}<button class="plain">登出</button></form></div></header>{content}</main>')


def accounts(name: str, csrf: str, rows: list[dict], departments, form: dict | None = None, error: str = "", done: str = "") -> str:
    body = "".join(f'<tr><td><a href="/admin/accounts/{escape(r["subject"])}">{escape(r["account"])}</a></td><td>{escape(r["display_name"])}</td><td>{escape(r["department"])}</td>'
                   f'<td>{CATEGORY_LABELS[r["category"]]}</td><td>{"啟用" if r["status"] == "Active" else "停用"}</td><td>{_km_label(r)}</td><td>{"是" if r["is_admin"] else ""}</td></tr>' for r in rows)
    return _admin(name, csrf, "帳號管理", _message(error, done) + f'<section class="panel"><h2>建立帳號</h2><form method="post" action="/admin/accounts">{_hidden(csrf=csrf)}'
                  f'{_profile_fields(form or {}, departments, True)}<button class="wide">建立帳號</button></form><p class="muted">建立後還要另外開通 KM 使用資格，才能進入知識群島。</p></section>'
                  f'<section class="panel"><h2>所有帳號（{len(rows)}）</h2><div class="scroll"><table><thead><tr><th>帳號</th><th>姓名</th><th>部門</th><th>身分類別</th><th>狀態</th><th>KM 資格</th><th>帳號管理者</th></tr></thead><tbody>{body}</tbody></table></div></section>')


def account(name: str, csrf: str, row: dict, departments, own: bool, error: str = "", done: str = "", form: dict | None = None) -> str:
    base = f'/admin/accounts/{escape(row["subject"])}'
    expiry = ""
    if row["must_change_password"] and row["temporary_expires_at"]:
        expiry = f'<p class="muted">尚未更換臨時密碼，有效至 {datetime.fromtimestamp(row["temporary_expires_at"], timezone.utc):%Y-%m-%d %H:%M} UTC。</p>'
    head = f'<p><a href="/admin/accounts">返回所有帳號</a></p>{_message(error, done)}<p>狀態：{"啟用" if row["status"] == "Active" else "停用"}　KM 資格：{_km_label(row)}</p>{expiry}'
    if own:
        return _admin(name, csrf, row["account"], head + '<p class="note">這是你自己的帳號，資料與權限要由另一位帳號管理者變更。</p>')
    disable = row["status"] == "Active"
    role = "".join(f'<option value="{v}"{" selected" if v == row["km_role"] and row["km_status"] == "Active" else ""}>{t}</option>' for v, t in (("User", "一般使用者"), ("Admin", "KM 管理者"), ("", "不開放")))
    return _admin(name, csrf, row["account"], head +
                  f'<section class="panel"><h2>KM 使用資格</h2><form class="row" method="post" action="{base}/km-access">{_hidden(csrf=csrf)}<label for="role">角色</label><select id="role" name="role">{role}</select><button>儲存資格</button></form></section>'
                  f'<section class="panel"><h2>帳號資料</h2><form method="post" action="{base}">{_hidden(csrf=csrf)}{_profile_fields(form or row, departments, False)}<button class="wide">儲存資料</button></form></section>'
                  f'<section class="panel"><h2>登入</h2><p class="muted">重新核發密碼或停用帳號後，對方會立即登出。</p><div class="row"><form method="post" action="{base}/password">{_hidden(csrf=csrf)}<button class="plain">重新核發臨時密碼</button></form>'
                  f'<form method="post" action="{base}/status">{_hidden(csrf=csrf, active="0" if disable else "1")}<button class="{"danger" if disable else ""}">{"停用帳號" if disable else "啟用帳號"}</button></form></div></section>')


def issued(name: str, csrf: str, subject: str, account_name: str, password: str, hours: int) -> str:
    return _admin(name, csrf, "臨時密碼", f'<section class="panel"><p>帳號 <strong>{escape(account_name)}</strong> 的臨時密碼：</p><code class="secret">{escape(password)}</code>'
                  f'<p class="note">只顯示這一次，請安全地交給本人。{hours} 小時內有效，第一次登入必須更換。</p><a class="button" href="/admin/accounts/{escape(subject)}">前往帳號設定</a></section>')
