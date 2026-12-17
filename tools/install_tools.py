#!/usr/bin/env python3
"""
Installs the free helper packages the NaloxBox map tools need (requirements.txt).

Setup Map (.command / .bat) runs this automatically before opening the wizard.
From the project folder you can also run:

    python tools/install_tools.py --if-needed   # install only if something is missing
    python tools/install_tools.py               # check everything and install what's missing

The Setup Wizard uses the same functions for its "Check / install helper tools" button.
This file only uses the Python standard library so it can run before anything is installed.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import site
import subprocess
import sys
from pathlib import Path
from typing import Callable, Optional

TOOLS_DIR = Path(__file__).resolve().parent
REQUIREMENTS = TOOLS_DIR / "requirements.txt"
# Import names of the packages listed in requirements.txt
REQUIRED_PACKAGES = ("pandas", "openpyxl", "geojson", "requests")

_NETWORK_HINTS = (
    "failed to establish a new connection",
    "temporary failure in name resolution",
    "name or service not known",
    "nodename nor servname provided",
    "getaddrinfo failed",
    "connection refused",
    "connectionerror",
    "readtimeouterror",
    "could not fetch url",
    "(from versions: none)",  # pip couldn't see any packages at all, almost always no connection
)
_SSL_HINTS = ("certificate_verify_failed", "sslerror", "ssl: ")

Output = Callable[[str], None]


class InstallError(RuntimeError):
    """Raised with a plain-language explanation when installing fails."""


def missing_packages() -> list[str]:
    """Names of required packages this Python can't find."""
    importlib.invalidate_caches()
    return [name for name in REQUIRED_PACKAGES if importlib.util.find_spec(name) is None]


def _in_virtualenv() -> bool:
    return sys.prefix != getattr(sys, "base_prefix", sys.prefix)


def _run(cmd: list[str], on_output: Output) -> tuple[int, str]:
    """Run a command, passing each output line to on_output. Returns (exit code, all output)."""
    env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
    proc = subprocess.Popen(
        cmd,
        cwd=str(TOOLS_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        # Don't flash a black console window when called from the wizard on Windows
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    lines: list[str] = []
    assert proc.stdout is not None
    for raw in proc.stdout:
        line = raw.rstrip()
        lines.append(line)
        if line:
            on_output(line)
    return proc.wait(), "\n".join(lines)


def _last_lines(output: str, count: int = 4) -> str:
    return "\n".join([line for line in output.splitlines() if line.strip()][-count:])


def _looks_like_network_problem(output: str) -> bool:
    text = output.lower()
    return any(hint in text for hint in _NETWORK_HINTS + _SSL_HINTS)


def _explain_failure(output: str) -> str:
    text = output.lower()
    if any(hint in text for hint in _SSL_HINTS):
        return (
            "The download was blocked by a security check on this network "
            "(common on work or government networks).\n\n"
            "Try again on a different network, or ask your IT team to allow downloads from pypi.org."
        )
    if any(hint in text for hint in _NETWORK_HINTS):
        return "Could not download the helper tools.\n\nCheck your internet connection and try again."
    if "permission denied" in text or "access is denied" in text:
        return (
            "This computer did not allow the install (permission denied).\n\n"
            "Ask your IT team to install the packages listed in tools/requirements.txt, "
            "or try on a computer where you are an administrator."
        )
    return "The helper tools could not be installed.\n\nLast message from the installer:\n" + _last_lines(output)


def _ensure_pip(on_output: Output) -> None:
    code, _ = _run([sys.executable, "-m", "pip", "--version"], lambda _line: None)
    if code == 0:
        return
    on_output("Setting up pip (Python's package installer)...")
    for extra in ([], ["--user"]):
        code, _ = _run([sys.executable, "-m", "ensurepip", "--upgrade", *extra], on_output)
        if code == 0:
            return
    raise InstallError(
        "This copy of Python is missing its package installer (pip).\n\n"
        "Reinstall Python from https://www.python.org/downloads/ and try again."
    )


def _refresh_import_paths() -> None:
    """Let the already-running program see packages that were just installed."""
    if site.ENABLE_USER_SITE:
        user_site = site.getusersitepackages()
        if os.path.isdir(user_site) and user_site not in sys.path:
            site.addsitedir(user_site)
    importlib.invalidate_caches()


def install_requirements(on_output: Output = print) -> None:
    """Install everything in requirements.txt into the Python running this code.

    Raises InstallError with a plain-language message if it doesn't work.
    """
    _ensure_pip(on_output)

    targets = ["-r", str(REQUIREMENTS)] if REQUIREMENTS.exists() else list(REQUIRED_PACKAGES)
    base = [
        sys.executable, "-m", "pip", "install",
        "--disable-pip-version-check", "--no-input", "--progress-bar", "off",
        *targets,
    ]

    on_output("Installing helper tools: " + ", ".join(REQUIRED_PACKAGES))
    code, output = _run(base, on_output)

    if code != 0 and not _in_virtualenv() and not _looks_like_network_problem(output):
        # Usual causes: Python was installed for all users (no permission to change it), or
        # Homebrew's Python refuses system-wide installs. Installing just for this user's
        # account works in both cases and doesn't touch the shared Python.
        extra = ["--user"]
        if "externally-managed-environment" in output:
            extra.append("--break-system-packages")
        on_output("Trying again, installing just for your user account...")
        code, output = _run(base + extra, on_output)

    if code != 0:
        raise InstallError(_explain_failure(output))

    _refresh_import_paths()

    # Confirm the packages actually load (catches half-finished or broken installs)
    code, output = _run([sys.executable, "-c", "import " + ", ".join(REQUIRED_PACKAGES)], lambda _line: None)
    if code != 0:
        raise InstallError(
            "The helper tools were downloaded but did not load correctly.\n\n"
            "Try again. If it keeps happening, reinstall Python from https://www.python.org/downloads/\n\n"
            + _last_lines(output)
        )
    on_output("All helper tools are installed.")


def main(argv: Optional[list[str]] = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if "--if-needed" in args:
        missing = missing_packages()
        if not missing:
            print("Helper tools are already installed.")
            return 0
        print("First-time setup: installing helper tools (" + ", ".join(missing) + ").")

    print("This needs an internet connection and can take a few minutes. Please keep this window open.\n")
    try:
        install_requirements()
    except InstallError as exc:
        print("\n" + str(exc), file=sys.stderr)
        return 1
    print("\nDone.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
