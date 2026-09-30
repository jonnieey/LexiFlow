import tarfile
from datetime import datetime, timedelta
from pathlib import Path

from lexiflow.api import LEGACY_DB_FILE_NAME, resolve_db_file

BACKUP_PREFIX = "lexiflow-"
LEGACY_BACKUP_PREFIX = "transcriptor-"
BACKUP_SUFFIX = ".tar.gz"


def _backup_stamp(path: Path) -> str:
    name = path.name.removesuffix(BACKUP_SUFFIX)
    for prefix in (BACKUP_PREFIX, LEGACY_BACKUP_PREFIX):
        if name.startswith(prefix):
            return name.removeprefix(prefix)
    return name


class Backup:
    def __init__(self, base_dir: Path, backup_dir_name: str = "backups"):
        self.base_dir = base_dir
        self.backup_dir = self.base_dir / backup_dir_name
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        self.db_file = resolve_db_file(self.base_dir)

    def get_last_backup_time(self) -> datetime | None:
        backups = self.list_backups()
        if not backups:
            return None

        try:
            return datetime.strptime(_backup_stamp(backups[-1]), "%Y%m%d%H%M%S")
        except ValueError:
            return None

    def should_auto_backup(self) -> bool:
        last_backup_time = self.get_last_backup_time()

        if not last_backup_time:
            return True

        return datetime.now() - last_backup_time > timedelta(days=7)

    def create_backup(self, backup_name: str | None = None) -> Path:
        if not self.db_file.exists():
            raise FileNotFoundError("Database file not found.")

        if backup_name is None:
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            backup_name = f"{BACKUP_PREFIX}{timestamp}{BACKUP_SUFFIX}"

        backup_path = self.backup_dir / backup_name

        with tarfile.open(backup_path, "w:gz") as tar:
            tar.add(self.db_file, arcname=self.db_file.name)

        return backup_path

    def list_backups(self) -> list[Path]:
        backups = [
            *self.backup_dir.glob(f"{BACKUP_PREFIX}*{BACKUP_SUFFIX}"),
            *self.backup_dir.glob(f"{LEGACY_BACKUP_PREFIX}*{BACKUP_SUFFIX}"),
        ]
        return sorted(backups, key=_backup_stamp)

    def cleanup_old_backups(self, keep_count: int = 10) -> None:
        """Keep only the most recent backups."""
        backups = self.list_backups()
        if len(backups) > keep_count:
            to_delete = backups[:-keep_count]
            for backup in to_delete:
                backup.unlink()

    def restore_backup(self, backup_path: Path) -> None:
        if not backup_path.exists():
            raise FileNotFoundError("Backup file not found.")

        self.create_backup(backup_name="before-restore.tar.gz")

        with tarfile.open(backup_path, "r:gz") as tar:
            members = tar.getmembers()
            # Pre-rename backups hold transcriptor.db: restore it as the
            # current database file.
            for member in members:
                if member.name == LEGACY_DB_FILE_NAME:
                    member.name = self.db_file.name
            tar.extractall(path=self.base_dir, members=members, filter="data")
