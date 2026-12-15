"""Offline checks for the post-publication Marketplace job."""

import io
import json
import runpy
from pathlib import Path

import pytest

check = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / ".github" / "check_marketplace.py")
)
main = check["main"]
listing_status = check["listing_status"]
TAG = "v1.2.3"


def page(latest=TAG, picker=TAG, owner="craigmccart", prerelease=False):
    payload = {
        "repository": {"owner": owner, "name": "ward"},
        "releaseData": {
            "latestRelease": {"tagName": latest, "isPrerelease": prerelease},
            "releases": [{"tagName": picker, "isPrerelease": prerelease}],
        },
        "readmeHtml": f"uses: craigmccart/ward@{TAG}",
    }
    return (
        '<script type="application/json" data-target="react-app.embeddedData">'
        + json.dumps({"payload": payload})
        + "</script>"
    )


def test_requires_both_marketplace_signals():
    assert listing_status(page(), TAG) is None
    assert "Latest" in listing_status(page(latest="v1.2.2"), TAG)
    assert "picker" in listing_status(page(picker="v1.2.2"), TAG)
    assert listing_status(page(owner="other"), TAG)
    assert listing_status(page(prerelease=True), TAG)
    assert listing_status(f"<p>{TAG}</p>", TAG)


def test_retries_until_indexed(monkeypatch):
    responses = iter(["unavailable", page(picker="v1.2.2"), page()])
    monkeypatch.setattr("time.sleep", lambda _: None)
    monkeypatch.setitem(
        main.__globals__, "urlopen", lambda *a, **kw: io.BytesIO(next(responses).encode())
    )
    assert main(TAG) == 0


def test_stale_listing_points_to_editor(monkeypatch, capsys):
    monkeypatch.setattr("time.sleep", lambda _: None)
    monkeypatch.setitem(
        main.__globals__, "urlopen", lambda *a, **kw: io.BytesIO(page(picker="v1.2.2").encode())
    )
    assert main(TAG) == 1
    assert f"/releases/edit/{TAG}" in capsys.readouterr().out


def test_rejects_prerelease():
    with pytest.raises(ValueError):
        main(f"{TAG}-rc1")
