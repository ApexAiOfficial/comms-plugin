"""Runs a real host program (``claude``, ``codex``) in an empty configuration, as a first-time user has it."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

KEY = "throwaway-key-for-the-stand-in"


class Host:
    """One host program with its own home. It sees none of the caller's settings or credentials."""

    def __init__(self, program: str, home: Path, **environment: str) -> None:
        found = shutil.which(program)
        if not found or not sys.platform.startswith("linux"):
            if os.environ.get("REQUIRE_HOSTS") == "1":
                pytest.fail(f"{program} is needed here, on Linux")
            pytest.skip(f"{program} is not installed, or this is not Linux")
        self.program, self.home, self.said = found, home, ""
        self.work = home / "work"                     # commands run here, not in the checkout
        self.work.mkdir(parents=True)
        self.environment = {"PATH": os.environ["PATH"], "HOME": str(home), "TMPDIR": str(home), "TERM": "dumb",
                            "DISABLE_AUTOUPDATER": "1", "DISABLE_TELEMETRY": "1", **environment}

    def __call__(self, *arguments: str, stdin: str = "") -> str:
        done = subprocess.run([self.program, *arguments], cwd=self.work, env=self.environment, input=stdin,
                              capture_output=True, text=True, timeout=90)
        self.said += done.stdout + done.stderr
        assert done.returncode == 0, (arguments, done.stdout[-800:], done.stderr[-800:])
        return done.stdout

    def files_with(self, text: str) -> list[str]:
        """Every file under the host's home that holds a text."""
        return sorted(str(path.relative_to(self.home)) for path in self.home.rglob("*")
                      if path.is_file() and not path.is_symlink() and text.encode() in path.read_bytes())
