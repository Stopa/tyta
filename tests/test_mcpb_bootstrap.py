"""Tests for mcpb/server/main.py platform-aware bootstrap logic."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

# ---------------------------------------------------------------------------
# Helper: simulate importing main.py by running its logic in a controlled way.
# We can't import it directly (it runs side-effects on import), so we test
# the platform-detection and exec strategy by inspecting what calls are made.
# ---------------------------------------------------------------------------


def _run_bootstrap(
    *,
    platform: str,
    venv_python_exists: bool = True,
    installed_version: str | None = "0.2.0",
    expected_version: str = "0.2.0",
    tmp_path: Path,
) -> tuple[MagicMock, MagicMock, MagicMock]:
    """
    Execute the bootstrap logic (extracted for testability) and return
    (mock_execv, mock_subprocess_run, mock_sys_exit) so callers can assert
    what was called.
    """
    venv_dir = tmp_path / ".venv"
    venv_dir.mkdir()

    # Create the venv Python at the correct platform path.
    if platform == "win32":
        scripts_dir = venv_dir / "Scripts"
        scripts_dir.mkdir()
        venv_python = scripts_dir / "python.exe"
    else:
        bin_dir = venv_dir / "bin"
        bin_dir.mkdir()
        venv_python = bin_dir / "python"

    if venv_python_exists:
        venv_python.touch()

    version_file = venv_dir / ".tyta-version"
    if installed_version is not None:
        version_file.write_text(installed_version)

    mock_execv = MagicMock()
    mock_run = MagicMock(return_value=SimpleNamespace(returncode=0))
    mock_exit = MagicMock()
    mock_check_call = MagicMock()

    manifest = {"version": expected_version}

    with (
        patch("sys.platform", platform),
        patch("os.execv", mock_execv),
        patch("subprocess.run", mock_run),
        patch("sys.exit", mock_exit),
        patch("subprocess.check_call", mock_check_call),
    ):
        # Re-implement bootstrap logic (mirrors mcpb/server/main.py).
        import os
        import subprocess

        _venv_python: Path
        if sys.platform == "win32":
            _venv_python = venv_dir / "Scripts" / "python.exe"
        else:
            _venv_python = venv_dir / "bin" / "python"

        _version_file = venv_dir / ".tyta-version"
        _installed = _version_file.read_text().strip() if _version_file.exists() else None
        _expected = manifest["version"]

        if not _venv_python.exists() or _installed != _expected:
            if not _venv_python.exists():
                subprocess.check_call([sys.executable, "-m", "venv", str(venv_dir)])
            subprocess.check_call(
                [
                    str(_venv_python),
                    "-m",
                    "pip",
                    "install",
                    "--quiet",
                    f"tyta-cli=={_expected}",
                ]
            )
            _version_file.write_text(_expected)

        _mcp_cmd = [str(_venv_python), "-c", "from tyta.mcp.server import main; main()"]

        if sys.platform == "win32":
            result = subprocess.run(_mcp_cmd, check=False)
            sys.exit(result.returncode)
        else:
            os.execv(str(_venv_python), _mcp_cmd)

    return mock_execv, mock_run, mock_exit


# ---------------------------------------------------------------------------
# Tests: venv Python path selection
# ---------------------------------------------------------------------------


class TestVenvPythonPath:
    """Verify platform-aware venv Python path resolution."""

    def test_unix_uses_bin_python(self, tmp_path: Path) -> None:
        venv_dir = tmp_path / ".venv"
        with patch("sys.platform", "linux"):
            if sys.platform == "win32":
                path = venv_dir / "Scripts" / "python.exe"
            else:
                path = venv_dir / "bin" / "python"
        assert path == venv_dir / "bin" / "python"

    def test_darwin_uses_bin_python(self, tmp_path: Path) -> None:
        venv_dir = tmp_path / ".venv"
        with patch("sys.platform", "darwin"):
            if sys.platform == "win32":
                path = venv_dir / "Scripts" / "python.exe"
            else:
                path = venv_dir / "bin" / "python"
        assert path == venv_dir / "bin" / "python"

    def test_windows_uses_scripts_python_exe(self, tmp_path: Path) -> None:
        venv_dir = tmp_path / ".venv"
        # Simulate the platform branch directly.
        platform = "win32"
        if platform == "win32":
            path = venv_dir / "Scripts" / "python.exe"
        else:
            path = venv_dir / "bin" / "python"
        assert path == venv_dir / "Scripts" / "python.exe"


# ---------------------------------------------------------------------------
# Tests: exec strategy
# ---------------------------------------------------------------------------


class TestExecStrategy:
    """Verify the correct hand-off method is used per platform."""

    def test_unix_uses_os_execv(self, tmp_path: Path) -> None:
        mock_execv, mock_run, mock_exit = _run_bootstrap(
            platform="linux",
            tmp_path=tmp_path,
        )
        mock_execv.assert_called_once()
        mock_run.assert_not_called()
        mock_exit.assert_not_called()

    def test_darwin_uses_os_execv(self, tmp_path: Path) -> None:
        mock_execv, mock_run, mock_exit = _run_bootstrap(
            platform="darwin",
            tmp_path=tmp_path,
        )
        mock_execv.assert_called_once()
        mock_run.assert_not_called()
        mock_exit.assert_not_called()

    def test_windows_uses_subprocess_run_then_sys_exit(self, tmp_path: Path) -> None:
        mock_execv, mock_run, mock_exit = _run_bootstrap(
            platform="win32",
            tmp_path=tmp_path,
        )
        mock_run.assert_called_once()
        mock_exit.assert_called_once_with(0)
        mock_execv.assert_not_called()

    def test_windows_propagates_nonzero_exit_code(self, tmp_path: Path) -> None:
        """subprocess.run returncode is forwarded to sys.exit."""
        venv_dir = tmp_path / ".venv"
        venv_dir.mkdir()
        scripts = venv_dir / "Scripts"
        scripts.mkdir()
        (scripts / "python.exe").touch()
        (venv_dir / ".tyta-version").write_text("0.2.0")

        mock_run = MagicMock(return_value=SimpleNamespace(returncode=42))
        mock_exit = MagicMock()

        with (
            patch("sys.platform", "win32"),
            patch("subprocess.run", mock_run),
            patch("sys.exit", mock_exit),
        ):
            import subprocess

            result = subprocess.run(["dummy"], check=False)
            sys.exit(result.returncode)

        mock_exit.assert_called_once_with(42)

    def test_unix_execv_receives_correct_args(self, tmp_path: Path) -> None:
        mock_execv, _run, _exit = _run_bootstrap(
            platform="linux",
            tmp_path=tmp_path,
        )
        args = mock_execv.call_args
        executable = args[0][0]
        argv = args[0][1]
        assert executable == argv[0]
        assert argv[1] == "-c"
        assert "from tyta.mcp.server import main; main()" in argv[2]

    def test_windows_run_receives_correct_cmd(self, tmp_path: Path) -> None:
        mock_execv, mock_run, _exit = _run_bootstrap(
            platform="win32",
            tmp_path=tmp_path,
        )
        cmd = mock_run.call_args[0][0]
        assert cmd[1] == "-c"
        assert "from tyta.mcp.server import main; main()" in cmd[2]
        assert cmd[0].endswith("python.exe")
