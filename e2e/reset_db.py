"""Drops and recreates the *_e2e database from the project's own SQL files."""
import os
from pathlib import Path

import pymysql
from pymysql.constants import CLIENT

name = os.environ["E2E_DB_NAME"]
assert name.endswith("_e2e"), "refusing to drop a database that is not *_e2e"
try:
    con = pymysql.connect(
        host=os.environ["E2E_DB_HOST"], port=int(os.environ["E2E_DB_PORT"]),
        user=os.environ["E2E_DB_USER"], password=os.environ["E2E_DB_PASSWORD"],
        client_flag=CLIENT.MULTI_STATEMENTS, autocommit=True,
    )
except pymysql.Error as error:
    raise SystemExit(f"Cannot log in to MySQL: {error}\nSee the one-time setup in e2e/README.md")
sql_dir = Path(os.environ["E2E_ROOT"]) / "backend" / "sql"
with con.cursor() as cur:
    cur.execute(f"DROP DATABASE IF EXISTS `{name}`")
    for file in ("schema.sql", "upgrade_v3.sql"):
        cur.execute((sql_dir / file).read_text().replace("smart_library_db", name))
        while cur.nextset():
            pass
