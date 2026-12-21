import os

import pytest
from selenium import webdriver

SCREENSHOT_DIR = os.getenv("SCREENSHOT_DIR", "/reports/screenshots")


@pytest.fixture
def driver():
    opts = webdriver.ChromeOptions()
    for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--window-size=1400,900"):
        opts.add_argument(arg)
    drv = webdriver.Remote(command_executor=os.getenv("SELENIUM_URL", "http://selenium:4444/wd/hub"), options=opts)
    drv.implicitly_wait(5)
    yield drv
    drv.quit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Save a browser screenshot for every failed test (and attach it to the HTML report)."""
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed and "driver" in item.funcargs:
        os.makedirs(SCREENSHOT_DIR, exist_ok=True)
        path = os.path.join(SCREENSHOT_DIR, f"FAILED_{item.name}.png")
        item.funcargs["driver"].save_screenshot(path)
        html = item.config.pluginmanager.getplugin("html")
        if html:
            extras = getattr(report, "extras", [])
            extras.append(html.extras.png(item.funcargs["driver"].get_screenshot_as_base64()))
            report.extras = extras
