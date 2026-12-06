"""Record the live app (Chrome DevTools screencast) against the frozen 15:59 UTC snapshot.

Segments -> JPEG frames with real timestamps -> 30 fps H.264 in media/raw/.
Also writes media/src/scenes.json with the text that was actually on screen
so cards and posts only quote numbers that were visible.

usage: python scripts/record.py [base_url] [segments,comma,separated]
segments: overview pumpswap damm floor method
"""
import asyncio, base64, json, subprocess, sys, time
from pathlib import Path
from playwright.async_api import async_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8798"
ONLY = set(sys.argv[2].split(",")) if len(sys.argv) > 2 and sys.argv[2] else None
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "media" / "raw"; SRC = ROOT / "media" / "src"
RAW.mkdir(parents=True, exist_ok=True); SRC.mkdir(parents=True, exist_ok=True)
SCENES = json.loads((SRC / "scenes.json").read_text()) if (SRC / "scenes.json").exists() else {}

CURSOR_JS = """
document.addEventListener('DOMContentLoaded', () => {
  if (document.getElementById('__cur')) return;
  const c = document.createElement('div'); c.id='__cur';
  Object.assign(c.style,{position:'fixed',left:'0',top:'0',width:'22px',height:'22px',margin:'-11px 0 0 -11px',
    borderRadius:'50%',border:'2px solid rgba(239,234,246,.85)',background:'rgba(255,77,109,.22)',
    boxShadow:'0 0 0 6px rgba(255,77,109,.08)',pointerEvents:'none',zIndex:99999,transition:'opacity .3s',opacity:'0'});
  document.documentElement.appendChild(c);
  addEventListener('mousemove', e => { c.style.opacity='1'; c.style.transform=`translate(${e.clientX}px,${e.clientY}px)`; }, true);
});
"""
SCROLL_JS = """
async ([sel, offset, ms]) => {
  const el = typeof sel === 'number' ? null : document.querySelector(sel);
  const start = scrollY;
  let target = el ? (start + el.getBoundingClientRect().top - offset) : sel;
  target = Math.max(0, Math.min(target, document.documentElement.scrollHeight - innerHeight));
  const t0 = performance.now();
  const ease = t => t < .5 ? 4*t*t*t : 1 - Math.pow(-2*t+2, 3)/2;
  await new Promise(res => { const step = now => { const t = Math.min(1,(now-t0)/ms);
    scrollTo(0, start + (target-start)*ease(t)); t < 1 ? requestAnimationFrame(step) : res(); }; requestAnimationFrame(step); });
}
"""
HIDE = "html{scrollbar-width:none}::-webkit-scrollbar{display:none}"
ZOOM = "1.12"


async def center(page, sel, nth=0):
    return await page.evaluate("""([s,n]) => { const e=document.querySelectorAll(s)[n]; if(!e) return null;
      const r=e.getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2]; }""", [sel, nth])

async def hover(page, sel, nth=0, steps=30, dx=0, dy=0):
    c = await center(page, sel, nth)
    if c: await page.mouse.move(c[0] + dx, c[1] + dy, steps=steps)

async def click(page, sel, nth=0, steps=28):
    c = await center(page, sel, nth)
    if c and not (60 < c[1] < 1020):
        await page.evaluate(SCROLL_JS, [sel, 420, 1100]); await page.wait_for_timeout(250)
    await hover(page, sel, nth, steps); await page.wait_for_timeout(260)
    await page.mouse.down(); await page.wait_for_timeout(70); await page.mouse.up()

async def scroll(page, sel, offset=24, ms=1400):
    await page.evaluate(SCROLL_JS, [sel, offset, ms])

async def ready(page, timeout=60000):
    await page.wait_for_selector("#board tbody tr.dex", timeout=timeout); await page.wait_for_timeout(400)

async def snap(page, label):
    d = await page.evaluate("""() => {
      const T = e => (e && e.innerText || '').replace(/\\s+/g,' ').trim();
      const rows = s => [...document.querySelectorAll(s)].map(r => [...r.children].map(T));
      return {asof: T(document.querySelector('#asof')), url: location.href,
        floor: T(document.querySelector('#floor .on')),
        kpis: [...document.querySelectorAll('.kpi')].map(T),
        floorNote: T(document.querySelector('#floor-note')),
        board: rows('#board tbody tr.dex'),
        open: T(document.querySelector('tr.dex.open')),
        pools: rows('.sub-in tbody tr'),
        subNote: T(document.querySelector('.sub-note')),
        method: T(document.querySelector('.method')),
        foot: T(document.querySelector('#foot-meta'))};
    }""")
    SCENES[label] = d
    (SRC / "scenes.json").write_text(json.dumps(SCENES, indent=1))
    print(f"snap {label}: asof={d.get('asof')} open={d.get('open','')[:60]}", flush=True)


class Rec:
    def __init__(self, page): self.page = page
    async def start(self, name):
        self.name, self.frames = name, []
        self.cdp = await self.page.context.new_cdp_session(self.page)
        def on(p):
            self.frames.append((p["metadata"]["timestamp"], p["data"]))
            asyncio.ensure_future(self.cdp.send("Page.screencastFrameAck", {"sessionId": p["sessionId"]}))
        self.cdp.on("Page.screencastFrame", on)
        self.t0 = time.time()
        await self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 95, "maxWidth": 1920, "maxHeight": 1080, "everyNthFrame": 1})
    async def stop(self):
        t1 = time.time()
        await self.cdp.send("Page.stopScreencast"); await asyncio.sleep(0.2)
        d = RAW / self.name; d.mkdir(exist_ok=True)
        for f in d.glob("*.jpg"): f.unlink()
        fr = sorted(self.frames)
        lines = ["ffconcat version 1.0"]
        for i, (ts, data) in enumerate(fr):
            p = d / f"{i:05d}.jpg"; p.write_bytes(base64.b64decode(data))
            nxt = fr[i + 1][0] if i + 1 < len(fr) else t1
            start = max(ts, self.t0) if i == 0 else ts
            lines += [f"file '{p.name}'", f"duration {max(0.001, nxt - start):.4f}"]
        if fr:
            lines.append(f"file '{(len(fr)-1):05d}.jpg'")
        (d / "list.ffconcat").write_text("\n".join(lines) + "\n")
        out = RAW / f"{self.name}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(d / "list.ffconcat"),
                        "-vf", "fps=30,scale=1920:1080:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-crf", "14", "-preset", "medium",
                        "-t", f"{t1 - self.t0:.3f}", str(out)], check=True)
        print(f"{self.name}: {len(fr)} frames over {t1 - self.t0:.1f}s", flush=True)


def want(s): return ONLY is None or s in ONLY


async def fresh(page):
    await page.goto(BASE + "/", wait_until="domcontentloaded")
    await page.add_style_tag(content=HIDE + "body{zoom:" + ZOOM + "}")
    await ready(page); await scroll(page, 0, ms=10)
    await page.mouse.move(1500, 640); await page.wait_for_timeout(500)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome")
        ctx = await b.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        await ctx.add_init_script(CURSOR_JS)
        page = await ctx.new_page()
        r = Rec(page)

        if want("overview"):
            await fresh(page)
            await r.start("overview")
            await page.wait_for_timeout(700)
            for i in range(5):
                await hover(page, ".kpi", i, steps=18); await page.wait_for_timeout(700)
            await hover(page, "tr.dex[data-id=orca]", 0, dx=200, steps=28); await page.wait_for_timeout(1600)
            await hover(page, "tr.dex[data-id=meteora]", 0, dx=200, steps=18); await page.wait_for_timeout(900)
            await hover(page, "tr.dex[data-id=pumpswap]", 0, dx=280, steps=22); await page.wait_for_timeout(2000)
            await hover(page, ".kpi", 3, steps=24); await page.wait_for_timeout(1400)
            await r.stop(); await snap(page, "overview")

        if want("pumpswap"):
            await fresh(page)
            await r.start("pumpswap")
            await page.wait_for_timeout(500)
            await hover(page, "tr.dex[data-id=pumpswap]", 0, dx=200, steps=26); await page.wait_for_timeout(900)
            await click(page, "tr.dex[data-id=pumpswap]")
            await page.wait_for_selector(".sub-in tbody tr", timeout=5000); await page.wait_for_timeout(400)
            await page.evaluate(SCROLL_JS, ["tr.dex[data-id=pumpswap]", 170, 900]); await page.wait_for_timeout(800)
            await hover(page, ".sub-in tbody tr", 0, steps=24, dx=-80); await page.wait_for_timeout(1400)
            await hover(page, ".sub-in tbody tr", 3, steps=18, dx=-80); await page.wait_for_timeout(1600)
            await hover(page, ".sub-note", 0, steps=16); await page.wait_for_timeout(1800)
            await r.stop(); await snap(page, "pumpswap")

        if want("damm"):
            await fresh(page)
            await r.start("damm")
            await page.wait_for_timeout(400)
            await click(page, "#board th[data-k=raw24]"); await page.wait_for_timeout(1100)
            await hover(page, "tr.dex[data-id=pumpswap]", 0, dx=200, steps=20); await page.wait_for_timeout(700)
            await hover(page, "tr.dex[data-id=meteora-damm-v2]", 0, dx=200, steps=22); await page.wait_for_timeout(900)
            await click(page, "tr.dex[data-id=meteora-damm-v2]")
            await page.wait_for_selector(".sub-in tbody tr", timeout=5000); await page.wait_for_timeout(400)
            await page.evaluate(SCROLL_JS, ["tr.dex[data-id=meteora-damm-v2]", 160, 900]); await page.wait_for_timeout(700)
            await hover(page, ".sub-in tbody tr", 0, steps=26, dx=-60); await page.wait_for_timeout(2200)
            await hover(page, ".sub-in tbody tr", 1, steps=16, dx=-60); await page.wait_for_timeout(1400)
            await r.stop(); await snap(page, "damm")

        if want("floor"):
            await fresh(page)
            await r.start("floor")
            await page.wait_for_timeout(500)
            await click(page, "#floor button[data-v='0']"); await page.wait_for_timeout(2200)
            await snap(page, "floor_any")
            await click(page, "#floor button[data-v='50000']"); await page.wait_for_timeout(2000)
            await snap(page, "floor_50k")
            await click(page, "#floor button[data-v='10000']"); await page.wait_for_timeout(1800)
            await r.stop(); await snap(page, "floor_10k")

        if want("method"):
            await fresh(page)
            await r.start("method")
            await page.wait_for_timeout(400)
            await scroll(page, ".method", 140, ms=1800); await page.wait_for_timeout(1500)
            await hover(page, ".method p", 1, steps=22, dx=-200); await page.wait_for_timeout(1400)
            await scroll(page, 99999, 0, ms=1400); await hover(page, "footer .credit", steps=22); await page.wait_for_timeout(2000)
            await r.stop(); await snap(page, "method")

        await b.close()

asyncio.run(main())
