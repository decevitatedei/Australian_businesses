import asyncio
import pandas as pd
import random
from playwright.async_api import async_playwright

INPUT_FILE = "company_links.xlsx"
OUTPUT_FILE = "company_data.xlsx"

NAME_SELECTOR = "h1.fw-bold.fs-3.pe-lg-5"
PHONE_SELECTOR = 'a[selector-type="Phone"]'
ADDRESS_SELECTORS = [
    "span[selector-type='Address1']",
    "span[selector-type='Address2']",
    "span[selector-type='City']",
    "span[selector-type='State']",
    "span[selector-type='Zip']"
]

async def random_human_like_actions(page):
    # Случайные движения мыши
    for _ in range(random.randint(3, 6)):
        await page.mouse.move(random.randint(100, 800), random.randint(100, 600))
        await page.wait_for_timeout(random.randint(500, 1500))

async def scrape_company(context, url):
    page = await context.new_page()
    try:
        await page.goto(url, wait_until="domcontentloaded")
        await random_human_like_actions(page)

        # Название
        name_el = await page.query_selector(NAME_SELECTOR)
        name = await name_el.inner_text() if name_el else ""

        # Телефон
        phone_el = await page.query_selector(PHONE_SELECTOR)
        phone = await phone_el.inner_text() if phone_el else ""

        # Адрес
        address_parts = []
        for sel in ADDRESS_SELECTORS:
            el = await page.query_selector(sel)
            if el:
                text = (await el.inner_text()).strip()
                if text:
                    address_parts.append(text)
        address = ", ".join(address_parts)

        return {"Name": name, "Address": address, "Phone": phone, "URL": url}
    except Exception as e:
        print(f"Ошибка при обработке {url}: {e}")
        return {"Name": "", "Address": "", "Phone": "", "URL": url}
    finally:
        await page.close()

async def main():
    df_links = pd.read_excel(INPUT_FILE)
    urls = df_links['Link'].tolist()

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, args=["--disable-blink-features=AutomationControlled"])
        all_data = []

        for i, url in enumerate(urls, 1):
            print(f"[{i}/{len(urls)}] Scraping {url}")
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                           "AppleWebKit/537.36 (KHTML, like Gecko) "
                           "Chrome/115 Safari/537.36"
            )
            data = await scrape_company(context, url)
            all_data.append(data)
            await context.close()
            await asyncio.sleep(random.randint(2, 5))  # Случайная задержка между страницами

        await browser.close()

    # Сохраняем данные
    df = pd.DataFrame(all_data)
    df.to_excel(OUTPUT_FILE, index=False)
    print(f"Сохранено {len(all_data)} записей в {OUTPUT_FILE}")

if __name__ == "__main__":
    asyncio.run(main())