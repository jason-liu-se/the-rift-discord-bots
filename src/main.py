import signal
import subprocess
import sys
import time
from pathlib import Path
from types import FrameType

from helpers.logger import Logger
from rich.traceback import install

BOT_SCRIPT = Path(__file__).with_name("bot_main.py")
RESTART_DELAY_SECONDS = 60
SHUTDOWN_TIMEOUT_SECONDS = 10


def start_bot() -> subprocess.Popen:
    # A new session keeps the terminal's Ctrl+C from reaching the bot directly,
    # so stop_bot sends it exactly one interrupt.
    return subprocess.Popen([sys.executable, str(BOT_SCRIPT)], start_new_session=True)


def stop_bot(bot_process: subprocess.Popen) -> None:
    """Interrupt the bot as Ctrl+C would, killing it if it hasn't exited in time."""
    if bot_process.poll() is not None:
        return

    bot_process.send_signal(signal.SIGINT)
    try:
        bot_process.wait(timeout=SHUTDOWN_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        Logger.warn("Bot did not stop in time; killing it")
        bot_process.kill()
        bot_process.wait()


def run_with_restarts() -> None:
    while True:
        Logger.info("Starting bot subprocess")
        bot_process = start_bot()
        try:
            exit_code = bot_process.wait()
        finally:
            stop_bot(bot_process)

        Logger.error(
            f"Bot exited with code {exit_code}; restarting in {RESTART_DELAY_SECONDS} seconds"
        )
        time.sleep(RESTART_DELAY_SECONDS)


def interrupt_on_sigterm(signum: int, frame: FrameType | None) -> None:
    raise KeyboardInterrupt


if __name__ == "__main__":
    install()
    # Hosts such as Koyeb stop the app with SIGTERM; treat it like Ctrl+C.
    signal.signal(signal.SIGTERM, interrupt_on_sigterm)
    try:
        run_with_restarts()
    except KeyboardInterrupt:
        Logger.info("Bot stopped")
