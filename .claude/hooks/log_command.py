"""PostToolUse / PostToolUseFailure hook for Bash: appends each command Claude
runs to .claude/logs/commands.log (gitignored) with its time and outcome."""

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path


def main() -> None:
    hook_input = json.load(sys.stdin)
    project_dir = Path(os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd()))
    log_dir = project_dir / ".claude" / "logs"

    outcome = (
        "FAILED" if hook_input["hook_event_name"] == "PostToolUseFailure" else "ok"
    )
    # Keep one command per line so the log stays easy to grep.
    command = re.sub(r"\s*\n\s*", " ⏎ ", hook_input["tool_input"]["command"])
    line = "\t".join(
        [
            datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            hook_input["session_id"][:8],
            outcome,
            command,
        ]
    )

    log_dir.mkdir(parents=True, exist_ok=True)
    with open(log_dir / "commands.log", "a", encoding="utf-8") as log_file:
        log_file.write(f"{line}\n")


if __name__ == "__main__":
    main()
