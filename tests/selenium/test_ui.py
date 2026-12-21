"""Selenium functional tests: full user workflow through the web page."""
import os
import uuid

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select

BASE_URL = os.getenv("BASE_URL", "http://frontend:5000")
RUN = uuid.uuid4().hex[:6]


def test_home_page_loads(driver):
    driver.get(BASE_URL)
    assert driver.title == "Mini Shop"
    assert driver.find_element(By.ID, "version").text.startswith("v")


def test_add_user(driver):
    driver.get(BASE_URL)
    driver.find_element(By.ID, "user-name").send_keys(f"Ali-{RUN}")
    driver.find_element(By.ID, "user-email").send_keys(f"ali{RUN}@example.com")
    driver.find_element(By.ID, "add-user").click()
    assert f"User Ali-{RUN} added" in driver.find_element(By.ID, "message").text
    assert f"Ali-{RUN}" in driver.find_element(By.ID, "users-table").text


def test_add_product(driver):
    driver.get(BASE_URL)
    driver.find_element(By.ID, "product-name").send_keys(f"Pen-{RUN}")
    driver.find_element(By.ID, "product-price").send_keys("2.50")
    driver.find_element(By.ID, "add-product").click()
    assert f"Pen-{RUN}" in driver.find_element(By.ID, "products-table").text


def test_place_order_uses_all_services(driver):
    driver.get(BASE_URL)
    Select(driver.find_element(By.ID, "order-user")).select_by_visible_text(f"Ali-{RUN}")
    Select(driver.find_element(By.ID, "order-product")).select_by_visible_text(f"Pen-{RUN}")
    qty = driver.find_element(By.ID, "order-qty")
    qty.clear()
    qty.send_keys("4")
    driver.find_element(By.ID, "place-order").click()
    assert "Order placed, total 10.00" in driver.find_element(By.ID, "message").text


def test_invalid_product_shows_error(driver):
    driver.get(BASE_URL)
    driver.find_element(By.ID, "product-name").send_keys("Broken")
    driver.find_element(By.ID, "product-price").send_keys("-1")
    driver.find_element(By.ID, "add-product").click()
    assert "positive price" in driver.find_element(By.ID, "message").text
