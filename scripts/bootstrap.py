#!/usr/bin/env python3
"""Cross-platform bootstrap for CodeDebunker.

Detect the operating system, ensure Python/Node prerequisites, install project
dependencies through the existing launcher, and open the application.
"""
from __future__ import annotations

import argparse
import os
import platform
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


class BootstrapError(RuntimeError):
    pass


def operating_system() -> str:
    name = platform.system().lower()
    if name.startswith("darwin"):
        return "macos"
    if name.startswith("windows"):
        return "windows"
    if name.startswith("linux"):
        return "linux"
    return name or "unknown"


def run(command: list[str], *, description: str) -> bool:
    print(description, flush=True)
    try:
        return subprocess.run(command, cwd=ROOT).returncode == 0
    except (OSError, subprocess.SubprocessError) as error:
        print(f"Could not run {command[0]}: {error}", file=sys.stderr)
        return False


def python_version_ok() -> bool:
    return sys.version_info >= (3, 11)


def node_version_ok() -> bool:
    node = shutil.which("node")
    if not node:
        return False
    try:
        version = subprocess.check_output([node, "--version"], text=True).strip()
        return int(version.lstrip("v").split(".")[0]) >= 20
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return False


def install_linux_prerequisites(*, node_required: bool) -> list[str]:
    missing: list[str] = []
    if not python_version_ok():
        missing.append("Python 3.11+")
    if node_required and not node_version_ok():
        missing.append("Node.js 20+")

    if not missing:
        return []

    commands: list[list[str]] = []
    if shutil.which("apt-get"):
        packages = []
        if not python_version_ok():
            packages += ["python3", "python3-venv", "python3-pip"]
        if node_required and not node_version_ok():
            packages += ["nodejs", "npm"]
        if packages:
            commands = [["sudo", "apt-get", "update"], ["sudo", "apt-get", "install", "-y", *packages]]
            if not shutil.which("sudo"):
                commands = [["apt-get", "update"], ["apt-get", "install", "-y", *packages]]
    elif shutil.which("dnf"):
        packages = []
        if not python_version_ok(): packages += ["python3", "python3-pip"]
        if node_required and not node_version_ok(): packages += ["nodejs", "npm"]
        if packages:
            commands = [["sudo", "dnf", "install", "-y", *packages]] if shutil.which("sudo") else [["dnf", "install", "-y", *packages]]
    elif shutil.which("pacman"):
        packages = []
        if not python_version_ok(): packages += ["python", "python-pip"]
        if node_required and not node_version_ok(): packages += ["nodejs", "npm"]
        if packages:
            commands = [["sudo", "pacman", "-S", "--needed", "--noconfirm", *packages]] if shutil.which("sudo") else [["pacman", "-S", "--needed", "--noconfirm", *packages]]

    for command in commands:
        if not run(command, description="Installing system prerequisites: " + " ".join(command)):
            raise BootstrapError("Prerequisite installation failed. Install " + ", ".join(missing) + " manually, then retry.")
    return missing


def install_macos_prerequisites(*, node_required: bool) -> list[str]:
    missing = []
    if not python_version_ok(): missing.append("Python 3.11+")
    if node_required and not node_version_ok(): missing.append("Node.js 20+")
    if not missing:
        return []
    if not shutil.which("brew"):
        raise BootstrapError("Homebrew is required for automatic macOS setup. Install it from https://brew.sh/, then retry.")
    packages = []
    if not python_version_ok(): packages.append("python@3.13")
    if node_required and not node_version_ok(): packages.append("node")
    if not run(["brew", "install", *packages], description="Installing macOS prerequisites with Homebrew"):
        raise BootstrapError("macOS prerequisite installation failed. Install " + ", ".join(missing) + " manually, then retry.")
    return missing


def install_windows_prerequisites(*, node_required: bool) -> list[str]:
    missing = []
    if not python_version_ok(): missing.append("Python 3.11+")
    if node_required and not node_version_ok(): missing.append("Node.js 20+")
    if not missing:
        return []
    winget = shutil.which("winget")
    if not winget:
        raise BootstrapError("Windows Package Manager (winget) is unavailable. Install Python 3.11+ and Node.js 20+, then retry.")
    packages = []
    if not python_version_ok(): packages.append("Python.Python.3.13")
    if node_required and not node_version_ok(): packages.append("OpenJS.NodeJS.LTS")
    for package in packages:
        if not run([winget, "install", "--id", package, "-e", "--accept-package-agreements", "--accept-source-agreements"],
                   description=f"Installing {package} with winget"):
            raise BootstrapError("Windows prerequisite installation failed. Install " + ", ".join(missing) + " manually, then retry.")
    return missing


def ensure_prerequisites(os_name: str, *, node_required: bool) -> None:
    if os_name == "linux":
        missing = install_linux_prerequisites(node_required=node_required)
    elif os_name == "macos":
        missing = install_macos_prerequisites(node_required=node_required)
    elif os_name == "windows":
        missing = install_windows_prerequisites(node_required=node_required)
    else:
        missing = (["Python 3.11+"] if not python_version_ok() else [])
        if node_required and not node_version_ok(): missing.append("Node.js 20+")
        if missing:
            raise BootstrapError("Unsupported OS. Install " + ", ".join(missing) + " manually, then retry.")

    if missing:
        print("Prerequisites were installed. Restart this launcher so the new PATH is available.")
        raise BootstrapError("Restart required")


def launcher_command() -> list[str]:
    if os.name == "nt":
        candidate = ROOT / "backend" / ".venv" / "Scripts" / "python.exe"
    else:
        candidate = ROOT / "backend" / ".venv" / "bin" / "python"
    python = str(candidate) if candidate.is_file() else sys.executable
    return [python, str(ROOT / "scripts" / "launcher.py")]


def main() -> int:
    parser = argparse.ArgumentParser(description="Detect OS and prepare CodeDebunker")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    os_name = operating_system()
    print(f"Detected platform: {os_name}", flush=True)
    try:
        ensure_prerequisites(os_name, node_required=True)
        command = launcher_command()
        if args.no_browser:
            command.append("--no-browser")
        return subprocess.call(command, cwd=ROOT)
    except BootstrapError as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
