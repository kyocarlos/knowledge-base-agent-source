"""建立第一位帳號管理者：python -m km_identity.bootstrap --account ... （臨時密碼只顯示一次）"""
from __future__ import annotations

import argparse
import sys

from .app import ACCOUNT_PATTERN
from .config import IdentityConfigError, IdentitySettings
from .store import IdentityError, IdentityStore


def main() -> int:
    parser = argparse.ArgumentParser(description="建立第一位帳號管理者；已有管理者時會拒絕")
    for option, label in (("account", "帳號"), ("employee-no", "工號"), ("name", "姓名"), ("department", "部門"), ("position", "職稱"), ("email", "Email")):
        parser.add_argument("--" + option, required=True, help=label)
    args = parser.parse_args()
    try:
        settings, account = IdentitySettings.from_environment(), args.account.strip().lower()
        if not ACCOUNT_PATTERN.fullmatch(account):
            raise IdentityError("帳號格式不正確。")
        if args.department not in settings.departments:
            raise IdentityError("部門不在 KM_IDENTITY_DEPARTMENTS_JSON 清單內。")
        profile = {"employee_no": args.employee_no, "display_name": args.name, "department": args.department, "team": "", "position": args.position,
                   "email": args.email, "extension": "", "category": "CsitStaff", "data_access_level": "Editor"}
        _, password = IdentityStore(settings.database_url).bootstrap_admin(account, profile, settings.temporary_password_seconds)
    except (IdentityError, IdentityConfigError) as exc:
        print(exc, file=sys.stderr)
        return 1
    print(f"帳號：{account}\n臨時密碼（只顯示這一次，第一次登入必須更換）：{password}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
