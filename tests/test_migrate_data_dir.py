"""Data dir migration: ~/.local/share/transcriptor -> ~/.local/share/lexiflow."""

import sqlite3
import tarfile
from pathlib import Path

import pytest
import yaml

from lexiflow.migrate_data_dir import MigrationError, main, migrate_data_dir


def _make_db(path: Path, job_paths: list[str]) -> None:
    con = sqlite3.connect(path)
    con.execute(
        "CREATE TABLE jobs (id INTEGER PRIMARY KEY, job_path VARCHAR NOT NULL)"
    )
    con.executemany("INSERT INTO jobs (job_path) VALUES (?)", [(p,) for p in job_paths])
    con.commit()
    con.close()


def _job_paths(db: Path) -> list[str]:
    con = sqlite3.connect(db)
    rows = [r[0] for r in con.execute("SELECT job_path FROM jobs ORDER BY id")]
    con.close()
    return rows


@pytest.fixture
def legacy(tmp_path):
    """A pre-rename data dir, a new dir location, and a config pointing at it."""
    home = tmp_path / "home" / "me"
    old = home / ".local" / "share" / "transcriptor"
    new = home / ".local" / "share" / "lexiflow"
    (old / "clients" / "Acme" / "2024" / "May" / "01_Wed_1_DUE_02_Thu").mkdir(
        parents=True
    )
    (old / "backups").mkdir()
    (old / "backups" / "transcriptor-20240101000000.tar.gz").write_bytes(b"x")
    (old / "profile.yaml").write_text("name: me\n")
    _make_db(
        old / "transcriptor.db",
        [
            f"{old}/clients/Acme/2024/May/01_Wed_1_DUE_02_Thu",
            "/home/olduser/.local/share/transcriptor/clients/Acme/2023/March/x",
            "/somewhere/else/job",
        ],
    )
    config = tmp_path / "config" / "config.yaml"
    config.parent.mkdir()
    config.write_text(
        yaml.dump(
            {
                "base_dir": str(old),
                "date_format": "%Y-%m-%d",
                "notebooklm_prompt_file": "/home/me/.config/lexiflow/prompt.md",
            }
        )
    )
    return old, new, config


def test_moves_data_dir_and_renames_db(legacy):
    old, new, config = legacy

    migrate_data_dir(old, new, config)

    assert not old.exists()
    assert (new / "lexiflow.db").exists()
    assert not (new / "transcriptor.db").exists()
    assert (new / "profile.yaml").read_text() == "name: me\n"
    assert (new / "clients" / "Acme" / "2024" / "May").is_dir()


def test_rewrites_job_paths_to_new_dir(legacy):
    old, new, config = legacy

    migrate_data_dir(old, new, config)

    assert _job_paths(new / "lexiflow.db") == [
        f"{new}/clients/Acme/2024/May/01_Wed_1_DUE_02_Thu",
        f"{new}/clients/Acme/2023/March/x",
        "/somewhere/else/job",
    ]


def test_updates_config_base_dir_only(legacy):
    old, new, config = legacy

    migrate_data_dir(old, new, config)

    data = yaml.safe_load(config.read_text())
    assert data["base_dir"] == str(new)
    assert data["date_format"] == "%Y-%m-%d"
    assert data["notebooklm_prompt_file"] == "/home/me/.config/lexiflow/prompt.md"


def test_renames_legacy_backups_and_snapshots_db_first(legacy):
    old, new, config = legacy

    migrate_data_dir(old, new, config)

    backups = new / "backups"
    assert (backups / "lexiflow-20240101000000.tar.gz").exists()
    assert not list(backups.glob("transcriptor-*"))
    snapshot = backups / "before-migration.tar.gz"
    with tarfile.open(snapshot) as tar:
        assert tar.getnames() == ["lexiflow.db"]


def test_dry_run_changes_nothing(legacy):
    old, new, config = legacy
    before = config.read_text()

    migrate_data_dir(old, new, config, dry_run=True)

    assert old.exists() and not new.exists()
    assert config.read_text() == before
    assert _job_paths(old / "transcriptor.db")[0].startswith(str(old))


def test_refuses_non_empty_target(legacy):
    old, new, config = legacy
    new.mkdir(parents=True)
    (new / "stray").touch()

    with pytest.raises(MigrationError):
        migrate_data_dir(old, new, config)
    assert (old / "transcriptor.db").exists()


def test_rerun_after_move_is_idempotent(legacy):
    old, new, config = legacy
    migrate_data_dir(old, new, config)

    migrate_data_dir(old, new, config)

    assert _job_paths(new / "lexiflow.db")[0].startswith(str(new))
    assert yaml.safe_load(config.read_text())["base_dir"] == str(new)


def test_main_cli(legacy, capsys):
    old, new, config = legacy

    rc = main(["--old-dir", str(old), "--new-dir", str(new), "--config", str(config)])

    assert rc == 0
    assert (new / "lexiflow.db").exists()
    assert capsys.readouterr().err == ""


def test_rerun_keeps_original_snapshot(legacy):
    old, new, config = legacy
    migrate_data_dir(old, new, config)
    snapshot = new / "backups" / "before-migration.tar.gz"
    first = snapshot.read_bytes()

    migrate_data_dir(old, new, config)

    assert snapshot.read_bytes() == first


def test_installed_as_console_script():
    import tomllib

    pyproject = Path(__file__).parents[1] / "pyproject.toml"
    scripts = tomllib.loads(pyproject.read_text())["project"]["scripts"]
    assert scripts["lexiflow-migrate-data"] == "lexiflow.migrate_data_dir:main"
