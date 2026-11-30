"""Exercise the bilingual example board in the GitHub runner's Chrome browser."""
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

options = webdriver.ChromeOptions()
options.add_argument("--headless=new")
options.add_argument("--no-sandbox")
with webdriver.Chrome(options=options) as browser:
    browser.set_window_size(390, 844)
    browser.get("http://localhost:5000/?demo")
    wait = WebDriverWait(browser,15)
    wait.until(lambda d: len(d.find_elements(By.CSS_SELECTOR,".kortti")) == 4)
    assert "65 g" in browser.find_element(By.CSS_SELECTOR,".kortti:nth-child(2) .warning").text
    browser.find_element(By.CSS_SELECTOR,"#history summary").click()
    wait.until(lambda d: "Viimeisimmät työt" in d.find_element(By.ID,"history").text)
    assert browser.find_element(By.CSS_SELECTOR,"header #lang").is_displayed()
    assert browser.find_element(By.CSS_SELECTOR,"footer #mode").is_displayed()
    assert browser.find_element(By.CSS_SELECTOR,"footer #alerts").get_attribute("aria-pressed") == "false"
    browser.find_element(By.ID,"lang").click()
    wait.until(lambda d: d.find_element(By.ID,"title").text == "3D printer board")
    browser.find_element(By.ID,"wall").click()
    wait.until(lambda d: "wall" in d.find_element(By.TAG_NAME,"body").get_attribute("class"))
    browser.find_element(By.ID,"wall").click()
    browser.find_element(By.ID,"mode").click()
    wait.until(lambda d: d.find_element(By.ID,"title").text == "3D printer board" and "demo" not in d.current_url)

    browser.get("http://localhost:8080/tilataulu/?preview")
    wait.until(lambda d: len(d.find_elements(By.CSS_SELECTOR,".kortti")) == 4)
    browser.find_element(By.CSS_SELECTOR,".kortti details summary").click()
    wait.until(lambda d: "Anturikotelo.stl" in d.find_element(By.CSS_SELECTOR,".kortti").text and
               "Kotelo.stl" in d.find_element(By.CSS_SELECTOR,".kortti details").text)
    assert browser.execute_script("return document.documentElement.scrollWidth <= innerWidth")

    browser.get("http://localhost:8080/")
    def click_simulator_control(button):
        browser.execute_script(
            "arguments[0].scrollIntoView({behavior: 'instant', block: 'center'})", button
        )
        button.click()

    loimu = browser.find_element(By.CSS_SELECTOR, '[aria-label="Mark collected on Loimu"]')
    click_simulator_control(loimu)
    assert browser.find_element(By.XPATH, "//div[contains(@class,'printer-top') and contains(.,'Loimu')]/following-sibling::strong").text == "Available"
    run = browser.find_element(By.ID, "run-demo")
    pickup = browser.find_element(By.CSS_SELECTOR, "#demo-printer .pickup")
    click_simulator_control(run)
    assert not pickup.is_displayed()
    WebDriverWait(browser, 25).until(lambda d: pickup.is_displayed())
    click_simulator_control(pickup)
    assert browser.find_element(By.ID, "demo-status").text == "Available"
    assert not browser.find_element(By.ID, "demo-bar").is_displayed()
    assert "SensorHousing.stl" not in browser.find_element(By.ID, "demo-printer").text
    click_simulator_control(run)
    assert browser.find_element(By.ID, "demo-status").text == "Printing"
