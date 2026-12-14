"""Optional end-to-end test for the offline listening page."""

import os

import pytest

playwright = pytest.importorskip("playwright.sync_api")


def test_blind_session(listening_session):
    folder, report = listening_session
    with playwright.sync_playwright() as client:
        browser = client.chromium.launch(
            channel=os.getenv("BROWSER_CHANNEL"), args=["--mute-audio"]
        )
        page = browser.new_page(viewport={"width": 850, "height": 770})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(6000)
        page.goto((folder / "index.html").as_uri())

        def click(label):
            page.get_by_role("button", name=label, exact=True).click()

        def ready():
            page.wait_for_function("document.querySelector('audio')?.readyState >= 3")

        def playing():
            page.wait_for_function("!document.querySelector('audio').paused")

        def source():
            return page.locator("audio").get_attribute("src")

        ready()
        assert page.inner_text("#round") == "Round 1 of 3"
        assert all(take["name"] not in page.inner_text("body") for take in report["takes"])
        if os.getenv("PLAYER_SCREENSHOT"):
            page.screenshot(path=os.environ["PLAYER_SCREENSHOT"])
        click("Play A then B")
        playing()
        a = source()
        page.locator("audio").evaluate("a => a.currentTime = a.duration - 0.12")
        page.wait_for_function("document.querySelector('#track').textContent.startsWith('Take B')")
        playing()
        b = source()
        assert a != b
        page.locator("audio").evaluate("a => {a.pause(); a.currentTime = 1.3}")
        click("Vocals only")
        ready()
        assert source() == b.replace("mix/", "solo/")
        assert page.locator("audio").evaluate("a => a.currentTime") == pytest.approx(1.3, abs=0.03)
        click("Hear original")
        ready()
        assert source() == "solo/reference.wav"
        click("In the song")
        click("Keep B")
        ready()
        c = source()
        assert c not in (a, b)
        page.reload()
        ready()
        assert source() == c and page.inner_text("#round") == "Round 2 of 3"
        click("Keep A")
        click("Listen to B")
        ready()
        d = source()
        assert len({a, b, c, d}) == 4
        click("Keep A")
        assert page.locator("#result").is_visible()
        assert page.locator("#full").get_attribute("href") == c
        assert page.locator("#rows tr").count() == 4
        page.reload()
        ready()
        assert source() == c
        page.set_viewport_size({"width": 320, "height": 700})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        click("Undo last pick")
        assert page.inner_text("#round") == "Round 3 of 3"
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.once("dialog", lambda dialog: dialog.accept())
        click("Shuffle and restart")
        assert page.inner_text("#round") == "Round 1 of 3"
        assert not errors
        browser.close()
