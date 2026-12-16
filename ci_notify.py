"""
ci_notify.py - Posts a Jenkins build result to the team's Webex room.

Owner: Jarrel (TKT-503)

The Jenkinsfile runs this at the end of every build:

    python ci_notify.py SUCCESS      (or FAILURE, UNSTABLE, ABORTED)

Jenkins passes the bot token and room ID as the environment variables
WEBEX_TOKEN and WEBEX_ROOM_ID (from its stored credentials), and sets
JOB_NAME, BUILD_NUMBER, GIT_COMMIT and BUILD_URL itself. The message is
posted with webex_api.post_message, the same function that sends the trip
summaries (F9).

This script never fails a build: if Webex is not set up or can't be reached,
it prints one line and still exits with code 0.

Test it by hand (uses your .env):  py ci_notify.py SUCCESS
"""

import logging
import os
import sys

import requests

import webex_api

log = logging.getLogger(__name__)

# How each Jenkins result is shown in Webex: (icon, word).
RESULT_LABELS = {
    "SUCCESS": ("✅", "passed"),
    "FAILURE": ("❌", "failed"),
}


def format_build_message(result, job, build, commit, url):
    """Build the Markdown message for one Jenkins build.

    Args:
        result (str): Jenkins' currentBuild.currentResult, e.g. "SUCCESS".
        job (str): job name, e.g. "mapquest-enhanced".
        build (str): build number, e.g. "12".
        commit (str): full or short Git commit hash; may be empty.
        url (str): link to the build page; may be empty.

    Returns:
        str: for example
            ✅ **Jenkins build #12 passed** · mapquest-enhanced
            Commit `abc1234` · [Open build](http://localhost:8080/job/mapquest-enhanced/12/)
    """
    result = (result or "").upper()
    # UNSTABLE, ABORTED and anything unexpected get a warning sign.
    icon, word = RESULT_LABELS.get(result, ("⚠️", result.lower() or "unknown"))
    lines = [f"{icon} **Jenkins build #{build} {word}** · {job}"]

    details = []
    if commit:
        details.append(f"Commit `{commit[:7]}`")
    if url:
        details.append(f"[Open build]({url})")
    if details:
        lines.append(" · ".join(details))

    return "\n".join(lines)


def read_build_info(environ):
    """Read the job name, build number, commit and build URL that Jenkins sets.

    Args:
        environ (dict): the environment, normally os.environ.

    Returns:
        tuple: (job, build, commit, url). Defaults make a manual run work:
               ("mapquest-enhanced", "local", "", "").
    """
    job = environ.get("JOB_NAME") or "mapquest-enhanced"
    build = environ.get("BUILD_NUMBER") or "local"
    commit = environ.get("GIT_COMMIT") or ""
    url = environ.get("BUILD_URL") or ""
    return job, build, commit, url


def notify(result, environ):
    """Post the build result to Webex. Never raises.

    Returns:
        bool: True if the message was posted. False if WEBEX_TOKEN or
              WEBEX_ROOM_ID is empty (no network call is made) or if
              posting failed.
    """
    if not webex_api.WEBEX_TOKEN or not webex_api.WEBEX_ROOM_ID:
        return False
    job, build, commit, url = read_build_info(environ)
    try:
        return webex_api.post_message(format_build_message(result, job, build, commit, url))
    except requests.exceptions.RequestException as error:
        # Only the class name: the full error text could include request details.
        log.warning("Could not reach Webex: %s", type(error).__name__)
        return False


def main(argv=None):
    """Command-line entry point. Always returns 0 so Webex can never fail a build.

    Args:
        argv (list): command-line arguments without the script name;
                     the first one is the build result (default "SUCCESS").
    """
    argv = sys.argv[1:] if argv is None else argv
    result = argv[0] if argv else "SUCCESS"
    sent = notify(result, os.environ)
    # Plain ASCII only: the Jenkins console on Windows may not print emoji.
    print("Webex build notice sent" if sent else "Webex build notice skipped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
