# whatsapp_autoreply_selenium.py
# Replies once per contact — only to incoming messages
# Ignores groups, doesn't reply to your own texts

import time, re, random
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, TimeoutException

PROFILE_PATH = r"C:\whatsapp-bot\chrome-profile"
SCAN_INTERVAL = 3
DEBUG = True

AUTO_REPLIES = [
    "Hey 👋! The user isn’t here right now — he’ll reply soon 😊",
    "Hi there! 👋 He’s away at the moment but will get back to you shortly.",
    "Hello! 😊 The user is currently offline — he’ll message you as soon as he’s back.",
    "Hey! 👋 He’s a bit busy right now but will reply to you soon."
]

def sanitize_text(t: str) -> str:
    return re.sub(r"[^\u0000-\uFFFF]", "", t or "")

def choose_reply() -> str:
    return random.choice(AUTO_REPLIES)

def launch_whatsapp():
    opts = webdriver.ChromeOptions()
    opts.add_argument(f"--user-data-dir={PROFILE_PATH}")
    opts.add_argument("--disable-notifications")
    opts.add_argument("--disable-gpu")
    driver = webdriver.Chrome(options=opts)
    driver.get("https://web.whatsapp.com")
    print("🔑 Scan the QR code if needed...")
    WebDriverWait(driver, 120).until(
        EC.presence_of_element_located((By.XPATH, "//div[@aria-label='Chat list']"))
    )
    print("✅ WhatsApp Web loaded and ready.")
    return driver

def find_unread_rows(d):
    sels = [
        "span[aria-label*='unread message']",
        "span[aria-label*='unread messages']",
        "div[aria-label*='unread message']",
        "div[aria-label*='unread messages']"
    ]
    badges = []
    for s in sels:
        badges.extend(d.find_elements(By.CSS_SELECTOR, s))
    rows = []
    for b in badges:
        try:
            r = b.find_element(By.XPATH, "./ancestor::div[@role='row']")
        except NoSuchElementException:
            try:
                r = b.find_element(By.XPATH, "./ancestor::div[@role='listitem']")
            except NoSuchElementException:
                continue
        if r not in rows:
            rows.append(r)
    return rows

def open_row(d, r):
    d.execute_script("arguments[0].scrollIntoView({block:'center'});", r)
    r.click()
    WebDriverWait(d, 10).until(
        EC.presence_of_element_located((By.XPATH, "//header//span[@dir='auto']"))
    )
    time.sleep(0.5)

def is_group_chat(d) -> bool:
    return bool(d.find_elements(By.XPATH, "//header//*[@data-icon='group' or @data-icon='community']"))

def current_name(d) -> str:
    try:
        return d.find_element(By.XPATH, "//header//span[@dir='auto']").text
    except NoSuchElementException:
        return "Unknown"

def last_incoming_message(d) -> str:
    """
    Get the latest incoming (from them) message.
    This ensures we ignore your own (outgoing) messages.
    """
    bubbles = d.find_elements(By.XPATH, "//div[contains(@class,'message-in')]")
    if not bubbles:
        return ""
    last = bubbles[-1]
    spans = last.find_elements(
        By.XPATH, ".//span[contains(@class,'selectable-text') or @data-lexical-text='true']"
    )
    text = "\n".join([s.text for s in spans if s.text]).strip() if spans else last.text.strip()
    return text

def send_message(d, text) -> bool:
    safe = sanitize_text(text)
    try:
        box = WebDriverWait(d, 10).until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "footer div[contenteditable='true'][role='textbox']")
            )
        )
        box.click()
        box.send_keys(safe)
        box.send_keys(Keys.ENTER)
        return True
    except TimeoutException:
        print("⚠️ message box timeout")
        return False

def main():
    driver = launch_whatsapp()

    # keep track of users we've already auto-replied to
    replied_contacts = set()

    print("🤖 Bot running — replies once per new contact (only to incoming messages).")
    try:
        while True:
            unread_chats = find_unread_rows(driver)
            for row in unread_chats:
                try:
                    open_row(driver, row)
                except TimeoutException:
                    continue

                if is_group_chat(driver):
                    if DEBUG: print("🚫 Skipped group chat.")
                    continue

                name = current_name(driver)
                if name in replied_contacts:
                    if DEBUG: print(f"⏭️ Already replied to {name}.")
                    continue

                incoming = last_incoming_message(driver)
                if not incoming:
                    # If last message was outgoing, skip
                    if DEBUG: print(f"🙅 Skipping {name} — last message was sent by you.")
                    continue

                reply = choose_reply()
                if send_message(driver, reply):
                    replied_contacts.add(name)
                    print(f"✅ Sent auto-reply to {name}: {reply}")

            time.sleep(SCAN_INTERVAL)

    except KeyboardInterrupt:
        print("\n🛑 Bot stopped.")
    finally:
        try:
            driver.quit()
        except Exception:
            pass

if __name__ == "__main__":
    main()
