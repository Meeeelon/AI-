from __future__ import annotations

import argparse
import csv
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
EXPORT_NAME = "信任天平V5_数据库导出_20260614"
TABLES = (
    "meta",
    "scenarios",
    "form_usage",
    "sessions",
    "session_scenarios",
    "results",
)
GENERATED_FILES = (
    "trust_balance_v5_snapshot.db",
    "trust_balance_v5_snapshot.db-shm",
    "trust_balance_v5_snapshot.db-wal",
    "trust_balance_v5_clean.db",
    "trust_balance_v5_clean.db-shm",
    "trust_balance_v5_clean.db-wal",
    "schema_v5.sql",
    "scenarios_v5.csv",
    "form_usage_v5.csv",
    "scenarios_v5.json",
    "rationales_v5.json",
    "manifest.json",
    "README.md",
    "SHA256SUMS.txt",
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


def clean_database(snapshot_path: Path, clean_path: Path) -> None:
    backup_database(snapshot_path, clean_path)
    with closing(connect(clean_path)) as connection:
        connection.execute("DELETE FROM results")
        connection.execute("DELETE FROM session_scenarios")
        connection.execute("DELETE FROM sessions")
        connection.execute("UPDATE form_usage SET assigned_count = 0")
        connection.commit()
        connection.execute("VACUUM")


def finalize_database(path: Path) -> None:
    with closing(connect(path)) as connection:
        connection.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
        connection.execute("PRAGMA journal_mode = DELETE")
        result = connection.execute("PRAGMA integrity_check").fetchone()[0]
        if result != "ok":
            raise ValueError(f"Integrity check failed for {path}: {result}")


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
            "SELECT value FROM meta WHERE key = 'schema_version'"
        ).fetchone()
    return "" if row is None else str(row["value"])


def export_schema(snapshot_path: Path, output_path: Path) -> None:
    with closing(connect(snapshot_path)) as connection:
        rows = connection.execute(
            """
            SELECT type, name, sql
            FROM sqlite_master
            WHERE sql IS NOT NULL
              AND name NOT LIKE 'sqlite_%'
            ORDER BY
              CASE type WHEN 'table' THEN 0 WHEN 'index' THEN 1 ELSE 2 END,
              name
            """
        ).fetchall()
    statements = [
        f"-- {row['type']}: {row['name']}\n{row['sql'].rstrip(';')};"
        for row in rows
    ]
    output_path.write_text(
        "-- 信任天平 V5 SQLite schema\n\n"
        + "\n\n".join(statements)
        + "\n",
        encoding="utf-8",
    )


def export_table_csv(
    snapshot_path: Path,
    table: str,
    output_path: Path,
) -> None:
    with closing(connect(snapshot_path)) as connection:
        rows = connection.execute(f'SELECT * FROM "{table}"').fetchall()
        columns = [
            str(row["name"])
            for row in connection.execute(
                f'PRAGMA table_info("{table}")'
            ).fetchall()
        ]
    with output_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        for row in rows:
            writer.writerow([row[column] for column in columns])


def write_readme(
    output_dir: Path,
    source_path: Path,
    snapshot_counts: dict[str, int],
    clean_counts: dict[str, int],
) -> None:
    exported_at = datetime.now().astimezone().isoformat(timespec="seconds")
    content = f"""# 信任天平 V5 数据库导出

导出时间：{exported_at}

源数据库：`{source_path}`

## 文件说明

- `trust_balance_v5_snapshot.db`：导出时的完整 SQLite 快照，包含当时已有的会话记录。
- `trust_balance_v5_clean.db`：可直接交付和重新部署的干净数据库，保留题库，清除会话、答题、结果，并将表单使用次数归零。
- `schema_v5.sql`：SQLite 表和索引结构。
- `scenarios_v5.csv`：88 个情境的扁平表格导出。
- `form_usage_v5.csv`：11 套表单的分配计数。
- `scenarios_v5.json`：网页后端使用的 V5 情境资料。
- `rationales_v5.json`：176 组带来源追溯字段的情境化理由资料。
- `manifest.json`：版本、文件和表记录数清单。

## 数据库版本

`5`

## 完整快照记录数

```json
{json.dumps(snapshot_counts, ensure_ascii=False, indent=2)}
```

## 干净数据库记录数

```json
{json.dumps(clean_counts, ensure_ascii=False, indent=2)}
```

## 使用方式

将 `trust_balance_v5_clean.db` 放到项目 `data/trust_balance.db`，或设置环境变量：

```powershell
$env:TRUST_BALANCE_DB='数据库绝对路径'
```

随后启动 FastAPI 服务即可。不要同时复制旧的 `.db-wal` 或 `.db-shm` 文件。
"""
    (output_dir / "README.md").write_text(content, encoding="utf-8")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description="Export the latest Trust Balance V5 database package."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_EXPORT_ROOT / EXPORT_NAME,
    )
    args = parser.parse_args()

    source_path = database_path()
    if not source_path.exists():
        raise FileNotFoundError(f"Database not found: {source_path}")

    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    for filename in GENERATED_FILES:
        target = output_dir / filename
        if target.exists():
            target.unlink()

    snapshot_path = output_dir / "trust_balance_v5_snapshot.db"
    clean_path = output_dir / "trust_balance_v5_clean.db"
    backup_database(source_path, snapshot_path)
    clean_database(snapshot_path, clean_path)
    finalize_database(snapshot_path)
    finalize_database(clean_path)

    version = schema_version(snapshot_path)
    if version != "5":
        raise ValueError(f"Expected schema version 5, found {version}.")

    export_schema(snapshot_path, output_dir / "schema_v5.sql")
    export_table_csv(
        snapshot_path,
        "scenarios",
        output_dir / "scenarios_v5.csv",
    )
    export_table_csv(
        snapshot_path,
        "form_usage",
        output_dir / "form_usage_v5.csv",
    )

    shutil.copy2(
        DATA_DIR / "scenarios.json",
        output_dir / "scenarios_v5.json",
    )
    shutil.copy2(
        DATA_DIR / "rationales_v5.json",
        output_dir / "rationales_v5.json",
    )

    snapshot_counts = table_counts(snapshot_path)
    clean_counts = table_counts(clean_path)
    manifest = {
        "product": "信任天平",
        "version": "V5",
        "schema_version": version,
        "source_database": str(source_path),
        "snapshot_counts": snapshot_counts,
        "clean_counts": clean_counts,
        "files": sorted(
            filename
            for filename in GENERATED_FILES
            if not filename.endswith((".db-shm", ".db-wal"))
        ),
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    write_readme(
        output_dir,
        source_path,
        snapshot_counts,
        clean_counts,
    )

    print(output_dir)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
