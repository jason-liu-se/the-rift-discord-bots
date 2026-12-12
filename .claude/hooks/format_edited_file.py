"""PostToolUse hook: runs Black on the single Python file Claude just edited, so
formatting stays Black's without reformatting the whole repo. Exit code 2 sends
Black's error (e.g. a syntax error) back to Claude."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

VENV_PYTHONS = (
    ".venv/bin/python",
    "venv/bin/python",
    ".venv/Scripts/python.exe",
    "venv/Scripts/python.exe",
)


def find_black_command(project_dir: Path) -> list[str] | None:
    for venv_python in VENV_PYTHONS:
        python_path = project_dir / venv_python
        if python_path.exists():
            return [str(python_path), "-m", "black"]

    black_path = shutil.which("black")
    return [black_path] if black_path else None


def main() -> int:
    file_path = json.load(sys.stdin).get("tool_input", {}).get("file_path")
    project_dir = Path(os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd())).resolve()

    if not file_path or not file_path.endswith(".py"):
        return 0

    edited_file = Path(file_path).resolve()
    if not edited_file.is_relative_to(project_dir):
        return 0

    black_command = find_black_command(project_dir)
    if black_command is None:
        print("Black isn't installed; skipped formatting.", file=sys.stderr)
        return 0

    result = subprocess.run(
        [*black_command, "--quiet", str(edited_file)],
        cwd=project_dir,
        capture_output=True,
        text=True,
    )
    # Black exits 1 without a module named black in the venv; don't block on that.
    if result.returncode != 0 and "No module named black" not in result.stderr:
        print(f"Black failed on {file_path}:\n{result.stderr}", file=sys.stderr)
        return 2

    return 0


if __name__ == "__main__":
    sys.exit(main())
