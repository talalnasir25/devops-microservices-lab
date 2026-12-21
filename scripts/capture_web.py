"""Takes website screenshots in a VISIBLE Chromium window (Playwright).

The browser profile (logins) is kept OUTSIDE the project: ~/.devops-lab-secrets/pw-profile.
When a page needs a login, the script waits until the person has signed in themselves.

usage: python scripts/capture_web.py shots.json
shots.json: [{"name": "07-03-grafana-dashboard", "url": "...", "wait_for": "text or css (optional)",
              "login_marker": "text that only shows on the login page (optional)",
              "full_page": false, "delay": 3, "zoom": 1.0, "click": ["css", ...], "scroll_to": "text"}]
"""
import json
import os
import sys
import time

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROFILE = os.path.join(os.path.expanduser("~"), ".devops-lab-secrets", "pw-profile")
OUT = os.path.join(ROOT, "screenshots")


def wait_for_login(page, marker, timeout=900):
    """If the login marker is visible, wait (up to 15 min) for the person to sign in."""
    if not marker:
        return
    t0 = time.time()
    while page.get_by_text(marker, exact=False).count() > 0 or "login" in page.url.lower() or "signin" in page.url.lower():
        if time.time() - t0 > timeout:
            raise TimeoutError("login not completed")
        print("  waiting for you to sign in in the browser window...", flush=True)
        page.wait_for_timeout(5000)


def main(spec_file):
    shots = json.load(open(spec_file, encoding="utf-8"))
    os.makedirs(PROFILE, exist_ok=True)
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(PROFILE, headless=False, viewport={"width": 1440, "height": 900},
                                                   device_scale_factor=1)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        for s in shots:
            print(f"-> {s['name']}: {s['url']}", flush=True)
            page.goto(s["url"], wait_until="domcontentloaded", timeout=60000)
            wait_for_login(page, s.get("login_marker"))
            if page.url.rstrip("/") != s["url"].rstrip("/") and s.get("revisit", True):
                page.goto(s["url"], wait_until="domcontentloaded", timeout=60000)
            if s.get("wait_for"):
                page.get_by_text(s["wait_for"], exact=False).first.wait_for(timeout=60000)
            for css in s.get("click", []):
                page.locator(css).first.click()
                page.wait_for_timeout(1000)
            if s.get("scroll_to"):
                page.get_by_text(s["scroll_to"], exact=False).first.scroll_into_view_if_needed()
            if s.get("zoom"):
                page.evaluate(f"document.body.style.zoom='{s['zoom']}'")
            page.wait_for_timeout(int(s.get("delay", 3) * 1000))
            path = os.path.join(OUT, s["name"] + ".png")
            page.screenshot(path=path, full_page=s.get("full_page", False))
            print(f"   saved {path}", flush=True)
        ctx.close()


if __name__ == "__main__":
    main(sys.argv[1])
