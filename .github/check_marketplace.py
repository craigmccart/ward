"""Check Ward's public Marketplace page after the release has been published."""

import json
import re
import sys
import time
from urllib.request import urlopen

LISTING = "https://github.com/marketplace/actions/ward-pre-agent-metadata-scanner"
REPO = "https://github.com/craigmccart/ward"


def listing_status(page: str, tag: str) -> str | None:
    # GitHub renders the badge and version picker from different fields.
    # Searching all page text would also match the examples in Ward's README.
    match = re.search(
        r'<script\b[^>]*\bdata-target="react-app\.embeddedData"[^>]*>(.*?)</script>',
        page,
        re.DOTALL,
    )
    if not match:
        return "Missing Marketplace data"
    payload = json.loads(match[1])["payload"]
    repo = payload["repository"]
    if (repo["owner"], repo["name"]) != ("craigmccart", "ward"):
        return "Unexpected Marketplace repository"

    data = payload["releaseData"]
    latest = data["latestRelease"]
    if latest["tagName"] != tag or latest["isPrerelease"] is not False:
        return "Latest does not match the stable release"
    if not any(r["tagName"] == tag and r["isPrerelease"] is False for r in data["releases"]):
        return "Version missing from the Marketplace picker"
    return None


def main(tag: str) -> int:
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag):
        raise ValueError("Expected a stable Ward tag")

    print(f"Checking {LISTING} for {tag}", flush=True)
    for delay in (0, 15, 45, 90, 150):
        time.sleep(delay)
        try:
            with urlopen(LISTING, timeout=20) as response:
                problem = listing_status(response.read().decode(), tag)
        except (OSError, ValueError, KeyError, TypeError):
            problem = "Could not retrieve or interpret the Marketplace page"
        if problem is None:
            print(f"Marketplace shows {tag} as Latest and in the version picker.")
            return 0
        print(problem, flush=True)

    print(
        f"::error::{problem} for {tag}. PyPI and GitHub already published. "
        f"Check {LISTING} and {REPO}/releases/edit/{tag}. Rerun only the failed job."
    )
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
