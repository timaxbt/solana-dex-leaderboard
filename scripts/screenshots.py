"""1920x1080 screenshots of the running app (run the server with DL_SNAPSHOT_TTL=7200 to freeze one snapshot)."""
import asyncio, sys
from playwright.async_api import async_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8798"
OUT = "media/screenshots/"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome")
        pg = await b.new_page(viewport={"width": 1920, "height": 1080})
        await pg.goto(BASE); await pg.wait_for_selector("#board tbody tr.dex", timeout=60000); await pg.wait_for_timeout(1200)
        await pg.screenshot(path=OUT + "01-leaderboard.png")
        await pg.click("tr.dex[data-id=pumpswap]"); await pg.wait_for_timeout(500)
        await pg.evaluate("document.querySelector('tr.dex[data-id=pumpswap]').scrollIntoView({block:'start'}); scrollBy(0,-170)"); await pg.wait_for_timeout(400)
        await pg.screenshot(path=OUT + "02-pumpswap-pools.png")
        await pg.click("tr.dex[data-id=pumpswap]"); await pg.click("#board th[data-k=raw24]"); await pg.wait_for_timeout(300)
        await pg.click("tr.dex[data-id=meteora-damm-v2]"); await pg.wait_for_timeout(500)
        await pg.evaluate("scrollTo(0,0)"); await pg.wait_for_timeout(300)
        await pg.screenshot(path=OUT + "03-floor-vs-reported.png")
        print(await pg.inner_text("#asof"))
        await b.close()
asyncio.run(main())
