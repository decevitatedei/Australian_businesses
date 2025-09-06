import asyncio
import pandas as pd
import os
from playwright.async_api import async_playwright

URLS = ["https://australia.chamberofcommerce.com/business-directory/queensland/albion/beauty-spas/#google_vignette"]

OUTPUT_FILE = "company_links.xlsx"
CARD_SELECTOR = "a.card.white-card.card-hover-shadow"

async def scrape_links(page, url):
    print(f"Открываем {url}")
    await page.goto(url, wait_until="domcontentloaded")

    # Прокрутка страницы для подгрузки всех карточек
    last_height = await page.evaluate("() => document.body.scrollHeight")
    while True:
        await page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
        await page.wait_for_timeout(1500)
        new_height = await page.evaluate("() => document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height

    # Получаем ссылки карточек
    cards = await page.query_selector_all(CARD_SELECTOR)
    links = []
    for card in cards:
        href = await card.get_attribute("href")
        if href:
            if href.startswith("http"):
                links.append(href)
            else:
                links.append("https://australia.chamberofcommerce.com" + href)
    print(f"Найдено {len(links)} карточек")
    return links

def save_links(new_links, filename):
    new_df = pd.DataFrame({"Link": new_links})

    if os.path.exists(filename):
        old_df = pd.read_excel(filename)
        combined_df = pd.concat([old_df, new_df], ignore_index=True).drop_duplicates()
    else:
        combined_df = new_df.drop_duplicates()

    combined_df.to_excel(filename, index=False)
    print(f"Файл {filename} обновлён. Всего ссылок: {len(combined_df)}")

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=False,
            args=["--disable-blink-features=AutomationControlled"]
        )
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115 Safari/537.36"
        )
        page = await context.new_page()

        all_links = []
        for url in URLS:
            links = await scrape_links(page, url)
            all_links.extend(links)

        # Сохраняем все ссылки, добавляя к существующим
        save_links(all_links, OUTPUT_FILE)

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())