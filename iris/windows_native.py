"""Windows-only adapter. No shell, elevation, hooks, automation or retry.

Identity checks are observations, not atomic window-lifetime guarantees.
Windows can recycle an HWND between final validation and WM_CLOSE.
"""

from __future__ import annotations

import ctypes
import os
import re
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path
from typing import Any

import psutil

from iris.capabilities.windows_actions import (
    MAX_WINDOWS,
    Effect,
    WindowIdentity,
    safe_title,
)


class NativeWindows:
    def __init__(self) -> None:
        self._user: Any = None
        self._kernel: Any = None

    def _load(self) -> None:
        if sys.platform != "win32":
            raise OSError("Windows required")
        if self._user is not None:
            return
        self._user = ctypes.__dict__["WinDLL"]("user32", use_last_error=True)
        self._kernel = ctypes.__dict__["WinDLL"]("kernel32", use_last_error=True)
        u = self._user
        u.GetWindowThreadProcessId.argtypes = [
            wintypes.HWND,
            ctypes.POINTER(wintypes.DWORD),
        ]
        u.GetWindowThreadProcessId.restype = wintypes.DWORD
        for name in ("IsWindow", "IsWindowVisible", "IsWindowEnabled"):
            getattr(u, name).argtypes = [wintypes.HWND]
            getattr(u, name).restype = wintypes.BOOL
        for name in ("GetWindowTextW", "GetClassNameW"):
            getattr(u, name).argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
            getattr(u, name).restype = ctypes.c_int
        u.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
        u.GetWindow.restype = wintypes.HWND
        u.PostMessageW.argtypes = [
            wintypes.HWND,
            wintypes.UINT,
            wintypes.WPARAM,
            wintypes.LPARAM,
        ]
        u.PostMessageW.restype = wintypes.BOOL

    def _system(self) -> Path:
        self._load()
        buf = ctypes.create_unicode_buffer(32768)
        size = self._kernel.GetSystemDirectoryW(buf, len(buf))
        if not 0 < size < len(buf):
            raise OSError("system directory unavailable")
        return Path(buf.value)

    def launch(self, application: str) -> Effect:
        names = {"calculator": "calc.exe", "notepad": "notepad.exe"}
        if application not in names:
            return Effect.BLOCKED
        try:
            path = self._system() / names[application]
            subprocess.Popen([str(path)], shell=False, cwd=str(path.parent))
            # A launcher can hand off to an existing or packaged process.
            return Effect.DISPATCHED
        except OSError:
            return Effect.FAILED

    def _application(self, executable: str) -> str | None:
        path = Path(executable)
        system = self._system()
        if path == system / "notepad.exe":
            return "notepad"
        # Match OS-protected package installations, not executable basenames.
        buf = ctypes.create_unicode_buffer(32768)
        shell = ctypes.__dict__["WinDLL"]("shell32", use_last_error=True)
        if shell.SHGetFolderPathW(None, 0x26, None, 0, buf) != 0:
            return None
        root = Path(buf.value) / "WindowsApps"
        try:
            relative = path.relative_to(root).as_posix()
        except ValueError:
            return None
        if re.fullmatch(
            r"Microsoft.WindowsCalculator_[0-9.]+_(?:x64|x86|arm64)__8wekyb3d8bbwe/CalculatorApp.exe",
            relative,
            re.IGNORECASE,
        ):
            return "calculator"
        if re.fullmatch(
            r"Microsoft.WindowsNotepad_[0-9.]+_(?:x64|x86|arm64)__8wekyb3d8bbwe/Notepad/Notepad.exe",
            relative,
            re.IGNORECASE,
        ):
            return "notepad"
        return None

    def inspect(self, hwnd: int) -> WindowIdentity | None:
        self._load()
        if hwnd <= 0 or hwnd == 0xFFFF:
            return None
        u = self._user
        if (
            not u.IsWindow(hwnd)
            or not u.IsWindowVisible(hwnd)
            or not u.IsWindowEnabled(hwnd)
            or u.GetWindow(hwnd, 4)
        ):
            return None
        pid = wintypes.DWORD()
        thread = int(u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid)))
        if not thread or pid.value in (0, 4, os.getpid()):
            return None
        try:
            process = psutil.Process(pid.value)
            executable = process.exe()
            created = process.create_time()
            application = self._application(executable)
            if application is None or not process.is_running():
                return None
            window_class = ctypes.create_unicode_buffer(256)
            title = ctypes.create_unicode_buffer(161)
            if not u.GetClassNameW(hwnd, window_class, len(window_class)):
                return None
            u.GetWindowTextW(hwnd, title, len(title))
            return WindowIdentity(
                hwnd,
                pid.value,
                created,
                thread,
                window_class.value,
                executable,
                application,
                safe_title(title.value),
            )
        except (psutil.Error, ValueError, OSError):
            return None

    def enumerate(self) -> tuple[tuple[WindowIdentity, ...], bool]:
        self._load()
        values: list[WindowIdentity] = []
        started = time.monotonic()
        visited = 0
        limited = False
        failed = False
        callback_type = ctypes.__dict__.get("WINFUNCTYPE", ctypes.CFUNCTYPE)(
            wintypes.BOOL, wintypes.HWND, wintypes.LPARAM
        )

        def visit(hwnd: int, unused: int) -> bool:
            nonlocal visited, limited, failed
            visited += 1
            if (
                visited > 1024
                or len(values) >= MAX_WINDOWS
                or time.monotonic() - started >= 1.0
            ):
                limited = True
                return False
            try:
                value = self.inspect(hwnd)
            except Exception:
                failed = True
                return False
            if value is not None:
                values.append(value)
            return True

        callback = callback_type(visit)
        self._user.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
        self._user.EnumWindows.restype = wintypes.BOOL
        completed = self._user.EnumWindows(callback, 0)
        if failed or (not completed and not limited):
            raise OSError("enumeration failed")
        return tuple(values), limited

    def close(self, identity: WindowIdentity) -> Effect:
        self._load()
        current = self.inspect(identity.hwnd)
        if current is None or not identity.same_target(current):
            return Effect.MISMATCH
        # No unrelated work between final inspection and this single WM_CLOSE.
        if not self._user.PostMessageW(identity.hwnd, 0x0010, 0, 0):
            return Effect.FAILED
        for _ in range(10):
            time.sleep(0.05)
            if not self._user.IsWindow(identity.hwnd):
                return Effect.ABSENT
            current = self.inspect(identity.hwnd)
            if current is None or not identity.same_target(current):
                return Effect.INDETERMINATE
        return Effect.DISPATCHED
