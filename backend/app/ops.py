import argparse
import asyncio
import json
import sqlite3
import sys

from .budget import Budget
from .config import load_config
from .db.store import Database, delete_account_rows
from .settings import BACKEND_DIR, load_settings


async def _run(command: str, action: str | None) -> None:
    settings = load_settings()
    config = load_config(BACKEND_DIR / "config")
    db = Database(
        settings.db_path, config.app.retention, config.app.quotas.window_hours
    )
    try:
        budget = Budget(db, config.providers)
        if command == "accounts":
            # F8: delete every account and its data when the demo ends.
            async with db.transaction() as connection:
                ids = [r["id"] for r in connection.execute("SELECT id FROM accounts")]
                for account_id in ids:
                    delete_account_rows(connection, account_id)
            print(json.dumps({"deleted_accounts": len(ids)}))
        elif command == "usage":
            print(json.dumps(await budget.usage_today()))
        else:
            if action in {"on", "off"}:
                await budget.set_kill_switch(action == "on")
            print("on" if await budget.kill_switch() else "off")
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    kill_switch = commands.add_parser("kill-switch")
    kill_switch.add_argument("action", choices=["on", "off", "status"])
    commands.add_parser("usage")
    accounts = commands.add_parser("accounts")
    accounts.add_argument("action", choices=["purge"])
    arguments = parser.parse_args()
    try:
        asyncio.run(_run(arguments.command, getattr(arguments, "action", None)))
    except (RuntimeError, sqlite3.Error, OSError):
        print("Unable to read or update FinMirror operations state.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
