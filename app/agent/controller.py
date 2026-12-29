
from typing import Any
from pathlib import Path
import platform
import shutil
import subprocess


PROJECTS_ROOT = Path.home() / "Projects"

ALLOWED_APPS = {
    "vscode": ["code"],
    "brave": ["flatpak", "run", "com.brave.Browser"],
    "files": ["nautilus"],
    "terminal": ["ghostty"],
    "calculator": ["gnome-calculator"],
}


class AgentController:

    def __init__(self):
        self.available_actions = {
            "get_system_info": self.get_system_info,
            "list_directory": self.list_directory,
            "open_application": self.open_application,
        }

    def get_available_actions(self) -> list[str]:
        return list(self.available_actions.keys())

    def get_system_info(self) -> dict[str, Any]:
        return {
            "system": platform.system(),
            "release": platform.release(),
            "architecture": platform.machine(),
            "disk_free_gb": round(
                shutil.disk_usage("/").free / (1024 ** 3), 2
            ),
        }

    def list_directory(self, relative_path: str = "") -> dict[str, Any]:
        root = PROJECTS_ROOT.resolve()
        target = (root / relative_path).resolve()

        try:
            target.relative_to(root)
        except ValueError:
            raise ValueError(
                "Akses hanya diizinkan di dalam folder Projects."
            )

        if not target.exists() or not target.is_dir():
            raise ValueError("Folder tidak ditemukan.")

        entries = []

        for item in target.iterdir():
            if item.name.startswith(".") or item.is_symlink():
                continue

            entries.append({
                "name": item.name,
                "type": "folder" if item.is_dir() else "file",
            })

            if len(entries) >= 100:
                break

        return {
            "path": str(target),
            "count": len(entries),
            "items": entries,
        }

    def open_application(self, app_name: str) -> dict[str, Any]:

        if app_name not in ALLOWED_APPS:
            raise ValueError(
                "Aplikasi tidak termasuk daftar yang diizinkan."
            )

        command = ALLOWED_APPS[app_name]
        executable = shutil.which(command[0])

        if not executable:
            raise ValueError(
                f"Aplikasi {app_name} tidak ditemukan."
            )

        subprocess.Popen(
            [executable, *command[1:]],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )

        return {
            "message": f"Aplikasi {app_name} berhasil diminta untuk dibuka.",
            "application": app_name,
        }

