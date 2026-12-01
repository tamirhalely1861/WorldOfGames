"""Score web service for World of Games.

Serves the saved score as an HTML page. Games are still played in the console;
this service only reads the score, fresh on every request, through Score.py.

Start it with:  py MainScores.py
"""

import logging
import os

from flask import Flask, render_template

import Score

app = Flask(__name__)
logger = logging.getLogger(__name__)

# The page lives in templates/score.html. It shows the score, or a red error
# message when `error` is given; Flask escapes both values.
SCORE_TEMPLATE = "score.html"

# Messages shown to the browser. They are fixed sentences, so file paths and
# other details of the machine are never sent in the page; the full error is
# written to the server log instead.
ERROR_MESSAGES = {
    Score.ScoreFileMissingError: "ERROR: No score has been saved yet.",
    Score.ScoreFileInvalidError: "ERROR: The saved score is not valid.",
    Score.ScoreFileUnreadableError: "ERROR: The score could not be read.",
}
DEFAULT_ERROR_MESSAGE = "ERROR: The score is unavailable."

HTML_HEADERS = {
    "Content-Type": "text/html; charset=utf-8",
    # The score can change between requests, so the page must not be cached.
    "Cache-Control": "no-store",
}


def render_error(message):
    """Return an HTML error page with `message` shown in red."""
    return render_template(SCORE_TEMPLATE, error=message)


@app.route("/", methods=["GET"])
def score_server():
    """Read the current score and return it as an HTML page.

    The score is read from storage on every request. If it cannot be read or
    is invalid, a red error message is returned with HTTP status 500.
    """
    try:
        score = Score.read_score(missing_ok=False)
    except Score.ScoreError as error:
        logger.error("Could not serve the score: %s", error)
        message = ERROR_MESSAGES.get(type(error), DEFAULT_ERROR_MESSAGE)
        return render_error(message), 500, HTML_HEADERS
    except Exception:
        logger.exception("Unexpected error while serving the score")
        return render_error(DEFAULT_ERROR_MESSAGE), 500, HTML_HEADERS

    return render_template(SCORE_TEMPLATE, score=score), 200, HTML_HEADERS


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    # Defaults to this machine only; the container sets WOG_HOST=0.0.0.0.
    host = os.environ.get("WOG_HOST", "127.0.0.1")
    port = int(os.environ.get("WOG_PORT", "5000"))
    app.run(host=host, port=port, debug=False)
