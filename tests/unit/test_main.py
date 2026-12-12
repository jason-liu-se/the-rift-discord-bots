import signal
import subprocess
import sys

import pytest

import main

SLEEP_FOREVER = "import time; time.sleep(60)"
IGNORE_INTERRUPTS = (
    "import signal, time; signal.signal(signal.SIGINT, signal.SIG_IGN); "
    "print('ready', flush=True); time.sleep(60)"
)


def start_child(code: str) -> subprocess.Popen:
    return subprocess.Popen(
        [sys.executable, "-c", code], stdout=subprocess.PIPE, text=True
    )


@pytest.mark.unit
class TestStopBot:
    def test_interrupts_running_bot(self):
        bot_process = start_child(SLEEP_FOREVER)
        main.stop_bot(bot_process)
        assert bot_process.returncode == -signal.SIGINT

    def test_kills_bot_that_ignores_interrupt(self, monkeypatch, quiet_logger):
        monkeypatch.setattr(main, "SHUTDOWN_TIMEOUT_SECONDS", 0.5)
        bot_process = start_child(IGNORE_INTERRUPTS)
        bot_process.stdout.readline()
        main.stop_bot(bot_process)
        assert bot_process.returncode == -signal.SIGKILL
        quiet_logger.warn.assert_called_once()

    def test_leaves_exited_bot_alone(self):
        bot_process = start_child("pass")
        bot_process.wait()
        main.stop_bot(bot_process)
        assert bot_process.returncode == 0


@pytest.mark.unit
def test_bot_script_path_does_not_depend_on_working_directory():
    assert main.BOT_SCRIPT.is_absolute()
    assert main.BOT_SCRIPT.exists()
