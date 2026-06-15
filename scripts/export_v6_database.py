from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import sqlite3
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import DATA_DIR, database_path


DEFAULT_EXPORT_ROOT = ROOT / "exports"
TABLES = (
    "meta",
    "scenarios",
    "form_usage",
    "projects",
    "sessions",
    "session_scenarios",
    "results",
)


def connect(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def backup_database(source_path: Path, target_path: Path) -> None:
    if target_path.exists():
        target_path.unlink()
    with closing(connect(source_path)) as source, closing(
        connect(target_path)
    ) as target:
        source.backup(target)


def clean_database(source_path: Path, clean_path: Path) -> None:
    backup_database(source_path, clean_path)
    with closing(connect(clean_path)) as connection:
        connection.execute("DELETE FROM results")
        connection.execute("DELETE FROM session_scenarios")
        connection.execute("DELETE FROM sessions")
        connection.execute("DELETE FROM projects")
        connection.execute("UPDATE form_usage SET assigned_count = 0")
        connection.commit()
        connection.execute("VACUUM")
        connection.execute("PRAGMA journal_mode = DELETE")
        result = connection.execute("PRAGMA integrity_check").fetchone()[0]
        if result != "ok":
            raise ValueError(f"Integrity check failed: {result}")


def table_counts(path: Path) -> dict[str, int]:
    with closing(connect(path)) as connection:
        return {
            table: int(
                connection.execute(
                    f'SELECT COUNT(*) AS count FROM "{table}"'
                ).fetchone()["count"]
            )
            for table in TABLES
        }


def schema_version(path: Path) -> str:
    with closing(connect(path)) as connection:
        row = connection.execute(
            "SELECT value FROM meta WHERE key='schema_version'"
        ).fetchone()
    return "" if row is None else str(row["value"])


def export_schema(database: Path, output: Path) -> None:
    with closing(connect(database)) as connection:
        rows = connection.execute(
            """
            SELECT type, name, sql
            FROM sqlite_master
            WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%'
            ORDER BY
              CASE type WHEN 'table' THEN 0 WHEN 'index' THEN 1 ELSE 2 END,
              name
            """
        ).fetchall()
    statements = [
        f"-- {row['type']}: {row['name']}\n{row['sql'].rstrip(';')};"
        for row in rows
    ]
    output.write_text(
        "-- 信任天平 V6.1 SQLite schema\n\n"
        + "\n\n".join(statements)
        + "\n",
        encoding="utf-8",
    )


def export_table_csv(database: Path, table: str, output: Path) -> None:
    with closing(connect(database)) as connection:
        rows = connection.execute(f'SELECT * FROM "{table}"').fetchall()
        columns = [
            str(row["name"])
            for row in connection.execute(
                f'PRAGMA table_info("{table}")'
            ).fetchall()
        ]
    with output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        writer.writerows(
            [[row[column] for column in columns] for row in rows]
        )


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description="Export a clean Trust Balance V6 database package."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_EXPORT_ROOT / "信任天平V6_数据库导出",
    )
    args = parser.parse_args()

    source_path = database_path()
    if not source_path.exists():
        raise FileNotFoundError(f"Database not found: {source_path}")

    output_dir = args.output_dir.resolve()
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True)

    clean_path = output_dir / "trust_balance_v6_clean.db"
    clean_database(source_path, clean_path)
    version = schema_version(clean_path)
    if version != "6.1":
        raise ValueError(f"Expected schema version 6.1, found {version}.")

    export_schema(clean_path, output_dir / "schema_v6.sql")
    export_table_csv(
        clean_path, "scenarios", output_dir / "scenarios_v6.csv"
    )
    export_table_csv(
        clean_path, "form_usage", output_dir / "form_usage_v6.csv"
    )
    shutil.copy2(DATA_DIR / "scenarios.json", output_dir / "scenarios_v6.json")
    shutil.copy2(DATA_DIR / "source_v6.xlsx", output_dir / "source_v6.xlsx")

    counts = table_counts(clean_path)
    manifest = {
        "product": "信任天平",
        "product_version": "V6",
        "schema_version": version,
        "exported_at": datetime.now().astimezone().isoformat(
            timespec="seconds"
        ),
        "counts": counts,
        "notes": [
            "数据库已移除项目、会话、回答、结果和管理员口令。",
            "题库保留内部 reasoning，但公开 Reveal 接口不会返回该字段。",
            "source_v6.xlsx 是 96 题源数据，scenarios_v6.json 是运行时题库。",
        ],
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (output_dir / "README.md").write_text(
        "# 信任天平 V6 数据库导出\n\n"
        "- `trust_balance_v6_clean.db`：可直接运行的干净 SQLite 数据库。\n"
        "- `source_v6.xlsx`：96 题原始资料表。\n"
        "- `scenarios_v6.json`：后端运行时题库。\n"
        "- `scenarios_v6.csv`：便于人工查看的扁平导出。\n"
        "- `schema_v6.sql`：数据库表和索引结构。\n"
        "- `form_usage_v6.csv`：12 组初始使用次数。\n\n"
        "干净数据库不包含测试会话、项目口令或个人答题记录。\n",
        encoding="utf-8",
    )

    files = [
        path
        for path in output_dir.iterdir()
        if path.is_file() and path.name != "SHA256SUMS.txt"
    ]
    (output_dir / "SHA256SUMS.txt").write_text(
        "\n".join(f"{sha256(path)}  {path.name}" for path in sorted(files))
        + "\n",
        encoding="utf-8",
    )
    print(output_dir)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
