"""ci_notify.py - Posts a Jenkins build result to the team's Webex room."""

import logging
import os
import sys

import requests

import webex_api

log = logging.getLogger(__name__)

RESULT_LABELS = {
    "SUCCESS": ("✅", "passed"),
    "FAILURE": ("❌", "failed"),
}


def format_build_message(result, job, build, commit, url):
    """Build the Markdown message for one Jenkins build."""
    result = (result or "").upper()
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
    """Read the job name, build number, commit and build URL that Jenkins sets."""
    job = environ.get("JOB_NAME") or "mapquest-enhanced"
    build = environ.get("BUILD_NUMBER") or "local"
    commit = environ.get("GIT_COMMIT") or ""
    url = environ.get("BUILD_URL") or ""
    return job, build, commit, url


def notify(result, environ):
    """Post the build result to Webex. Never raises."""
    if not webex_api.WEBEX_TOKEN or not webex_api.WEBEX_ROOM_ID:
        return False
    job, build, commit, url = read_build_info(environ)
    try:
        return webex_api.post_message(format_build_message(result, job, build, commit, url))
    except requests.exceptions.RequestException as error:
        log.warning("Could not reach Webex: %s", type(error).__name__)
        return False


def main(argv=None):
    """Command-line entry point. Always returns 0 so Webex can never fail a build."""
    argv = sys.argv[1:] if argv is None else argv
    result = argv[0] if argv else "SUCCESS"
    sent = notify(result, os.environ)
    print("Webex build notice sent" if sent else "Webex build notice skipped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
