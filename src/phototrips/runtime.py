from __future__ import annotations

import json
import logging
import os
import shutil
import sqlite3
import sys
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path


@dataclass(frozen=True, slots=True)
class AppPaths:
    root: Path
    database: Path
    cache: Path
    backups: Path
    logs: Path
    lock: Path


def app_paths(root: Path | None = None) -> AppPaths:
    if root is None:
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        root = Path(base) / "PhotoTrips"
    root = root.resolve()
    return AppPaths(root, root / "data" / "phototrips.db", root / "cache" / "thumbnails", root / "backups", root / "logs", root / "phototrips.lock")


def ensure_app_paths(paths: AppPaths) -> None:
    for directory in (paths.database.parent, paths.cache, paths.backups, paths.logs):
        directory.mkdir(parents=True, exist_ok=True)


def configure_logging(paths: AppPaths) -> logging.Logger:
    ensure_app_paths(paths)
    logger = logging.getLogger("phototrips")
    logger.setLevel(logging.INFO)
    if not any(isinstance(handler, RotatingFileHandler) for handler in logger.handlers):
        handler = RotatingFileHandler(paths.logs / "phototrips.log", maxBytes=2_000_000, backupCount=5, encoding="utf-8")
        handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(name)s %(message)s'))
        logger.addHandler(handler)
    return logger


def backup_database(database: Path, destination: Path, keep: int = 7) -> Path | None:
    if not database.is_file():
        return None
    destination.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target = destination / f"phototrips-{stamp}.db"
    source = sqlite3.connect(f"{database.resolve().as_uri()}?mode=ro", uri=True)
    backup = sqlite3.connect(target)
    try:
        source.backup(backup)
        if backup.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise sqlite3.DatabaseError("backup integrity check failed")
    finally:
        backup.close(); source.close()
    for old in sorted(destination.glob("phototrips-*.db"), reverse=True)[keep:]:
        old.unlink()
    return target


class SingleInstance(AbstractContextManager):
    def __init__(self, path: Path): self.path = path; self.handle = None
    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.handle = self.path.open("a+b")
        try:
            if os.name == "nt":
                import msvcrt
                self.handle.seek(0); msvcrt.locking(self.handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.handle.close(); self.handle = None
            raise RuntimeError("PhotoTrips is already running")
        self.handle.seek(0); self.handle.truncate(); self.handle.write(str(os.getpid()).encode()); self.handle.flush()
        return self
    def __exit__(self, *args):
        if self.handle:
            try:
                if os.name == "nt":
                    import msvcrt
                    self.handle.seek(0); msvcrt.locking(self.handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.handle.fileno(), fcntl.LOCK_UN)
            finally: self.handle.close()
        return False


def install_exception_logging(logger: logging.Logger) -> None:
    def report(exc_type, value, traceback):
        logger.critical("uncaught exception", exc_info=(exc_type, value, traceback))
        sys.__excepthook__(exc_type, value, traceback)
    sys.excepthook = report
