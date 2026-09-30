"""Move the pre-rename data dir (~/.local/share/transcriptor) to
~/.local/share/lexiflow and point the database and config at it.

Steps (each is safe to re-run):
  1. move the old data dir to the new location
  2. rename transcriptor.db -> lexiflow.db and transcriptor-*.tar.gz backups
  3. snapshot the DB to backups/before-migration.tar.gz
  4. rewrite jobs.job_path values under any .../.local/share/transcriptor
     (or the given old dir) to the new dir
  5. rewrite config base_dir the same way

Usage: python -m lexiflow.migrate_data_dir [--dry-run]
"""

import argparse
import re
import shutil
import sqlite3
import sys
import tarfile
from pathlib import Path
from typing import Optional

import yaml
from platformdirs import user_data_dir

from lexiflow.api import DB_FILE_NAME, LEGACY_DB_FILE_NAME
from lexiflow.backup import BACKUP_PREFIX, LEGACY_BACKUP_PREFIX
from lexiflow.config import DATA_APP_NAME, LEGACY_APP_NAME, default_config_path

SNAPSHOT_NAME = "before-migration.tar.gz"


class MigrationError(Exception):
    pass


def _log(msg: str) -> None:
    print(msg)


def _path_re(old_dir: Path) -> re.Pattern:
    # Matches the old dir itself or any home's .local/share/transcriptor
    # (job paths recorded under a previous username).
    return re.compile(
        rf"^(?:{re.escape(str(old_dir))}|.*/\.local/share/{LEGACY_APP_NAME})(?=/|$)"
    )


def _rewrite(value: str, pattern: re.Pattern, new_dir: Path) -> str:
    return pattern.sub(lambda _: str(new_dir), value, count=1)


def _move_dir(old_dir: Path, new_dir: Path, dry_run: bool) -> None:
    if not old_dir.exists():
        return
    if new_dir.exists():
        if any(new_dir.iterdir()):
            raise MigrationError(
                f"{new_dir} already exists and is not empty; "
                "move or merge it manually first."
            )
        if not dry_run:
            new_dir.rmdir()
    _log(f"move {old_dir} -> {new_dir}")
    if not dry_run:
        new_dir.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(old_dir), str(new_dir))


def _rename_files(data_dir: Path, dry_run: bool) -> None:
    legacy_db = data_dir / LEGACY_DB_FILE_NAME
    db = data_dir / DB_FILE_NAME
    if legacy_db.exists() and not db.exists():
        _log(f"rename {legacy_db.name} -> {db.name}")
        if not dry_run:
            legacy_db.rename(db)

    for backup in sorted((data_dir / "backups").glob(f"{LEGACY_BACKUP_PREFIX}*")):
        target = backup.with_name(
            BACKUP_PREFIX + backup.name.removeprefix(LEGACY_BACKUP_PREFIX)
        )
        if target.exists():
            continue
        _log(f"rename backups/{backup.name} -> {target.name}")
        if not dry_run:
            backup.rename(target)


def _snapshot_db(db: Path) -> None:
    snapshot = db.parent / "backups" / SNAPSHOT_NAME
    if snapshot.exists():  # keep the pre-migration state from the first run
        return
    snapshot.parent.mkdir(exist_ok=True)
    with tarfile.open(snapshot, "w:gz") as tar:
        tar.add(db, arcname=db.name)


def _update_job_paths(
    db: Path, pattern: re.Pattern, new_dir: Path, dry_run: bool
) -> None:
    con = sqlite3.connect(db)
    try:
        rows = con.execute("SELECT id, job_path FROM jobs").fetchall()
        updates = [
            (new, id_)
            for id_, path in rows
            if (new := _rewrite(path, pattern, new_dir)) != path
        ]
        _log(f"update {len(updates)} of {len(rows)} job paths")
        if not dry_run and updates:
            with con:
                con.executemany("UPDATE jobs SET job_path = ? WHERE id = ?", updates)
    finally:
        con.close()


def _update_config(
    config_file: Path, pattern: re.Pattern, new_dir: Path, dry_run: bool
) -> None:
    if not config_file.exists():
        return
    data = yaml.safe_load(config_file.read_text()) or {}
    base_dir = data.get("base_dir")
    if not isinstance(base_dir, str):
        return
    new_base = _rewrite(base_dir, pattern, new_dir)
    if new_base == base_dir:
        return
    _log(f"config base_dir: {base_dir} -> {new_base}")
    if not dry_run:
        data["base_dir"] = new_base
        config_file.write_text(yaml.dump(data))


def migrate_data_dir(
    old_dir: Path, new_dir: Path, config_file: Path, dry_run: bool = False
) -> None:
    old_dir, new_dir, config_file = Path(old_dir), Path(new_dir), Path(config_file)
    pattern = _path_re(old_dir)

    _move_dir(old_dir, new_dir, dry_run)
    # In a dry run nothing moved: inspect the files where they still are.
    data_dir = old_dir if dry_run and old_dir.exists() else new_dir
    if data_dir.exists():
        _rename_files(data_dir, dry_run)
        db = data_dir / DB_FILE_NAME
        if dry_run and not db.exists():
            db = data_dir / LEGACY_DB_FILE_NAME
        if db.exists():
            if not dry_run:
                _snapshot_db(db)
            _update_job_paths(db, pattern, new_dir, dry_run)
    _update_config(config_file, pattern, new_dir, dry_run)


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Move LexiFlow data from the old Transcriptor data dir."
    )
    parser.add_argument("--old-dir", type=Path, default=Path(user_data_dir(LEGACY_APP_NAME)))
    parser.add_argument("--new-dir", type=Path, default=Path(user_data_dir(DATA_APP_NAME)))
    parser.add_argument("--config", type=Path, default=default_config_path())
    parser.add_argument(
        "--dry-run", action="store_true", help="show what would change, touch nothing"
    )
    args = parser.parse_args(argv)
    try:
        migrate_data_dir(args.old_dir, args.new_dir, args.config, args.dry_run)
    except (MigrationError, OSError, sqlite3.Error) as e:
        print(f"migration failed: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
