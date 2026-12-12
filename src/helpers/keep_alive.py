import os
from flask import Flask
from threading import Thread

from helpers.logger import Logger
from helpers.validate import is_development

app = Flask(__name__)


@app.route("/")
def home():
    if is_development():
        Logger.info("pinged")

    return "Pong"


if is_development():

    def run():
        app.run(host="0.0.0.0", port=8080)

else:

    def run():
        from waitress import serve

        port = int(os.environ.get("PORT", 8080))
        serve(app, host="0.0.0.0", port=port)


def keep_alive() -> None:
    # Daemon, so the process can exit once bot.run() returns instead of
    # waiting forever on the web server.
    Thread(target=run, daemon=True).start()
