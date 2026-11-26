import getpass
import json
import os
import platform
import sys
from datetime import datetime
from pathlib import Path


class InstanceGuard:
    """Exclusión mutua entre instancias que comparten el mismo archivo de datos."""

    def __init__(self, lock_path):
        self.lock_path = Path(lock_path)
        self.handle = None
        self.active_info = {}
        self.error = ""

    def acquire(self):
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            descriptor = os.open(self.lock_path, os.O_RDWR | os.O_CREAT, 0o600)
            self.handle = os.fdopen(descriptor, "r+b")
            self.handle.seek(0, os.SEEK_END)
            if self.handle.tell() == 0:
                self.handle.write(b"\0")
                self.handle.flush()
            self.active_info = self._read_info()
            self.handle.seek(0)
            self._lock()
            self._write_info()
            return True
        except (OSError, ImportError) as error:
            self.error = str(error)
            self._close_handle()
            return False

    def release(self):
        if not self.handle:
            return
        try:
            self.handle.seek(0)
            self._unlock()
        except (OSError, ImportError):
            pass
        self._close_handle()

    def _lock(self):
        if sys.platform == "win32":
            import msvcrt
            msvcrt.locking(self.handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(self.handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    def _unlock(self):
        if sys.platform == "win32":
            import msvcrt
            msvcrt.locking(self.handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(self.handle.fileno(), fcntl.LOCK_UN)

    def _read_info(self):
        try:
            self.handle.seek(1)
            value = self.handle.read(4096).decode("utf-8")
            return json.loads(value) if value else {}
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return {}

    def _write_info(self):
        info = {
            "computer": platform.node(),
            "windows_user": getpass.getuser(),
            "started_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        }
        self.handle.seek(1)
        self.handle.truncate(1)
        self.handle.write(json.dumps(info, ensure_ascii=False).encode("utf-8"))
        self.handle.flush()

    def _close_handle(self):
        if self.handle:
            try:
                self.handle.close()
            finally:
                self.handle = None
