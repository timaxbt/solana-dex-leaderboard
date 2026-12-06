"""Edit the real recordings (media/raw/*.mp4) into silent 1920x1080 H.264 videos:
post1, post2, post3, demo.

Cards and captions are drawn with Pillow in the dashboard's style; ffmpeg does the rest.
Every number on a card or caption must appear in media/src/scenes.json; seen() enforces that.
"""
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
RAW, BUILD, OUT = ROOT/"media/raw", ROOT/"media/build", ROOT/"media"
BUILD.mkdir(parents=True, exist_ok=True)
W, H, FPS = 1920, 1080, 30
BG = (8, 7, 11); LINE2 = (46, 39, 57)
FG = (239, 234, 246); FG2 = (166, 157, 179); FG3 = (102, 94, 115)
HOT = (255, 77, 109); WARM = (255, 159, 67); POS = (62, 224, 143); VIO = (167, 139, 250); CYAN = (56, 217, 245)
INTER = str(ROOT/"static/fonts/Inter-Variable.ttf"); MONO = str(ROOT/"static/fonts/JetBrainsMono-Variable.ttf")
SCENES = json.loads((ROOT/"media/src/scenes.json").read_text())
_DUMP = json.dumps(SCENES, ensure_ascii=False)

def seen(*texts):
    for t in texts:
        if t not in _DUMP:
            raise SystemExit(f"not seen on screen: {t!r}")
    return texts[0]

_fc = {}
def font(kind, size, wght=400):
    k = (kind, size, wght)
    if k not in _fc:
        f = ImageFont.truetype(INTER if kind == "i" else MONO, size)
        try:
            vals = []
            for a in f.get_variation_axes():
                n = a["name"].decode() if isinstance(a["name"], bytes) else str(a["name"])
                vals.append(min(max(size, a["minimum"]), a["maximum"]) if "ptical" in n else wght)
            f.set_variation_by_axes(vals)
        except Exception:
            pass
        _fc[k] = f
    return _fc[k]

def tw(d, s, f): return d.textlength(s, font=f)

def wrap(d, text, f, maxw):
    out = []
    for para in text.split("\n"):
        line = ""
        for w in para.split(" "):
            t = (line + " " + w).strip()
            if tw(d, t, f) <= maxw: line = t
            else: out.append(line); line = w
        out.append(line)
    return out

LOGO = Image.open(ROOT/"static/brand/coingecko-api-lockup-dark.png").convert("RGBA")

def badge(img, x_right=W-48, y_bottom=H-40):
    d = ImageDraw.Draw(img); f = font("i", 17, 500)
    lg = LOGO.resize((int(LOGO.width*26/LOGO.height), 26), Image.LANCZOS)
    label = "Data by"; w = int(tw(d, label, f)) + 12 + lg.width + 32; h = 46
    x0, y0 = x_right - w, y_bottom - h
    d.rounded_rectangle([x0, y0, x0+w, y0+h], 10, fill=(12, 10, 16, 235), outline=LINE2 + (255,))
    d.text((x0+16, y0+h/2), label, font=f, fill=FG2, anchor="lm")
    img.alpha_composite(lg, (int(x0+16+tw(d, label, f)+12), int(y0+(h-lg.height)/2)))

def brandmark(img, x=72, y=56):
    d = ImageDraw.Draw(img)
    # three rising bars, same as the page logo
    for i, (h, c) in enumerate(((16, CYAN), (24, VIO), (32, HOT))):
        d.rounded_rectangle([x + i*13, y + 32 - h, x + i*13 + 10, y + 32], 2, fill=c)
    f = font("m", 22, 700)
    d.text((x+52, y+16), "SOLANA", font=f, fill=FG, anchor="lm")
    d.text((x+52+tw(d, "SOLANA ", f)+2, y+16), "DEX", font=f, fill=HOT, anchor="lm")
    d.text((x+52+tw(d, "SOLANA DEX ", f)+4, y+16), "LEADERBOARD", font=f, fill=FG, anchor="lm")

def background():
    img = Image.new("RGBA", (W, H), BG + (255,))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
    g.ellipse([1150, -520, 2500, 480], fill=HOT + (30,)); g.ellipse([-520, 620, 700, 1520], fill=CYAN + (24,))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(160)))
    tex = Image.new("RGBA", (W, H), (0, 0, 0, 0)); t = ImageDraw.Draw(tex)
    # faint leaderboard bars on the right
    for i, (c, a, w) in enumerate(((POS, 40, 220), (POS, 28, 140), (HOT, 50, 280), (POS, 22, 90), (HOT, 36, 160), (VIO, 24, 70), (CYAN, 20, 110), (HOT, 18, 50))):
        y0 = 220 + i*78
        t.rounded_rectangle([1480, y0, 1480+w, y0+16], 4, fill=c + (a,))
        t.rounded_rectangle([1480+w, y0, 1760, y0+16], 4, fill=(46, 39, 57, 40))
    img.alpha_composite(tex)
    return img

def save(img, name):
    p = BUILD/name; img.save(p); return p

def card(name, eyebrow, title, body=(), rows=(), mono_rows=False, foot=None, title_size=84, accent=HOT, cta=None):
    bg = background(); brandmark(bg); badge(bg)
    txt = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(txt)
    x, maxw = 140, 1280
    fe, ft, fb = font("m", 22, 600), font("i", title_size, 700), font("i", 36, 400)
    tl = wrap(d, title, ft, maxw)
    bl = [l for b in body for l in (wrap(d, b, fb, 1240) + [""])]
    fr = font("m" if mono_rows else "i", 28 if mono_rows else 32, 500)
    est = 40 + len(tl)*int(title_size*1.12) + 30 + len(bl)*50 + len(rows)*62 + (90 if cta else 0)
    y = max(190, (H - est)//2)
    d.rectangle([x, y+6, x+6, y+28], fill=accent)
    d.text((x+22, y+17), eyebrow, font=fe, fill=accent, anchor="lm"); y += 72
    for l in tl:
        d.text((x, y), l, font=ft, fill=FG); y += int(title_size*1.12)
    y += 40
    for l in bl:
        if l: d.text((x, y), l, font=fb, fill=FG2)
        y += 50 if l else 16
    for r in rows:
        d.rounded_rectangle([x, y+9, x+12, y+21], 3, fill=accent if accent != HOT else VIO)
        d.text((x+32, y), r, font=fr, fill=FG); y += 62
    if cta:
        y += 18
        fc = font("m", 34, 600); w = tw(d, cta, fc) + 60
        d.rounded_rectangle([x, y, x+w, y+74], 12, fill=HOT + (30,), outline=HOT + (255,), width=2)
        d.text((x+30, y+37), cta, font=fc, fill=FG, anchor="lm"); y += 74
    if foot:
        d.text((x, H-150), foot, font=font("m", 20, 400), fill=FG3)
    return save(bg, f"{name}_bg.png"), save(txt, f"{name}_txt.png")

def caption(name, eyebrow, head, sub=None, accent=HOT):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    fe, fh, fs = font("m", 19, 600), font("i", 34, 650), font("m", 20, 450)
    maxw = 1280
    hl = wrap(d, head, fh, maxw); sl = wrap(d, sub, fs, maxw) if sub else []
    w = int(max([tw(d, eyebrow, fe)] + [tw(d, l, fh) for l in hl] + [tw(d, l, fs) for l in sl])) + 64
    h = 30 + 26 + len(hl)*44 + (12 + len(sl)*28 if sl else 0) + 26
    x0, y0 = 48, H - 40 - h
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([x0, y0+10, x0+w, y0+h+10], 14, fill=(0, 0, 0, 160))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, y0, x0+w, y0+h], 14, fill=(13, 11, 18, 240), outline=LINE2 + (255,))
    d.rectangle([x0, y0+18, x0+4, y0+h-18], fill=accent)
    y = y0 + 28
    d.text((x0+32, y), eyebrow, font=fe, fill=accent); y += 34
    for l in hl: d.text((x0+32, y), l, font=fh, fill=FG); y += 44
    if sl:
        y += 8
        for l in sl: d.text((x0+32, y), l, font=fs, fill=CYAN); y += 28
    badge(img)
    return save(img, f"{name}_cap.png")

X264 = ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-level", "4.1",
        "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", "60", "-bf", "2", "-movflags", "+faststart", "-an"]
FADE = 0.35
def run(args): subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + args, check=True)

def seg_card(name, dur, bg, txt):
    out = BUILD/f"seg_{name}.mp4"
    fc = (f"[0:v]format=rgba[b];[1:v]format=rgba,fade=t=in:st=0.15:d=0.6:alpha=1[t];"
          f"[b][t]overlay=0:0:format=auto,fade=t=in:st=0:d={FADE},fade=t=out:st={dur-FADE}:d={FADE},format=yuv420p[v]")
    run(["-loop", "1", "-t", str(dur), "-framerate", str(FPS), "-i", str(bg),
         "-loop", "1", "-t", str(dur), "-framerate", str(FPS), "-i", str(txt),
         "-filter_complex", fc, "-map", "[v]", "-t", str(dur)] + X264 + [str(out)])
    return out

def seg_rec(name, src, ss, dur, cap):
    out = BUILD/f"seg_{name}.mp4"
    fc = (f"[0:v]fps={FPS},format=rgba[s];[1:v]format=rgba,fade=t=in:st=0.4:d=0.5:alpha=1[c];"
          f"[s][c]overlay=0:0,fade=t=in:st=0:d={FADE},fade=t=out:st={dur-FADE}:d={FADE},format=yuv420p[v]")
    run(["-ss", str(ss), "-t", str(dur), "-i", str(RAW/f"{src}.mp4"),
         "-loop", "1", "-t", str(dur), "-framerate", str(FPS), "-i", str(cap),
         "-filter_complex", fc, "-map", "[v]", "-t", str(dur)] + X264 + [str(out)])
    return out

def concat(segs, outname):
    lst = BUILD/f"{outname}.txt"; lst.write_text("".join(f"file '{s}'\n" for s in segs))
    out = OUT/outname
    run(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(out)])
    return out

# ------------------------------------------------------------------ facts ----
HACK = "superteam.fun/earn/hackathon/long-tail"
SNAP = seen("snapshot 2026-12-06 15:59 UTC").replace("snapshot ", "")
WHEN = f"Snapshot {SNAP}"
seen("$625M", "$1.64B", "62%", "$1.01B", "Orca", "37%")
seen("$233M", "$234M", "$80.0M", "$597M", "87%", "$15.9M", "5/40")
seen("5 of 40 pools pass the $10k floor", "FEPE / SOL", "$34.5M", "<$1", "MOTES / SOL", "$20.7M", "$144.3K")
seen("$7.2M", "$412M", "98%", "$386M", "$801M", "reserve not believable")
seen("24 of 40 listed by the API", "$10k", "PumpSwap", "Meteora DAMM V2")
seen("$1.22B")  # floor set to Any

def cta_card(name, dur=5.5, title="Try it. Fork it. Build on the long tail."):
    return seg_card(name, dur, *card(name, "SUPERTEAM × COINGECKO · LONG TAIL", title, [],
        rows=["Live   solana-dex-leaderboard.vercel.app",
              "Code   github.com/timaxbt/solana-dex-leaderboard",
              "Data   CoinGecko API  ·  /onchain/networks/solana/dexes"],
        mono_rows=True, title_size=68, cta=HACK,
        foot="Not financial advice · just building in public · snapshot "+SNAP))

def post1():
    S = []
    S.append(seg_card("a01", 4.0, *card("a01", "BUILDING IN PUBLIC", "Who actually has the volume on Solana?",
        ["A leaderboard of DEXes, ranked on their top 40 pools, with and without a $10k reserve floor."], title_size=76)))
    S.append(seg_rec("a02", "overview", 0.3, 12.8, caption("a02", "LIVE · COINGECKO ONCHAIN DATA",
        "Counted 24h volume: $625M. Reported: $1.64B. 62% left out.", "Orca leads, with $233M · 37% of counted volume · " + SNAP)))
    S.append(seg_card("a03", 8.0, *card("a03", "THE FIRST READ", "Orca leads. The rest of the board is a different story.",
        ["$625M counted against $1.64B reported. $1.01B, 62% of the reported volume, sits in pools the $10k floor left out."],
        title_size=70, foot=WHEN + " · CoinGecko onchain data", accent=VIO)))
    return concat(S, "solana-dex-leaderboard-x-post1.mp4")

def post2():
    S = []
    S.append(seg_card("b01", 4.2, *card("b01", "ONE DEX, TWO NUMBERS", "PumpSwap reports $597M. $80.0M passes the floor.",
        ["That's 87% of its reported 24h volume left out."], title_size=72, foot=WHEN)))
    S.append(seg_rec("b02", "pumpswap", 0.4, 9.8, caption("b02", "PUMPSWAP · TOP POOLS",
        "5 of 40 pools pass the $10k floor", "FEPE / SOL: $34.5M volume, <$1 reserve · MOTES / SOL counts: $20.7M on $144.3K")))
    S.append(seg_card("b03", 10.6, *card("b03", "WHAT THE ROW HIDES", "Most of that $597M sits in pools you could barely trade against.",
        ["FEPE / SOL: $34.5M of 24h volume and under $1 of reserve. MOTES / SOL is one of the five that count: $20.7M on $144.3K reserve. Buy share on the counted pools is 58%, by transaction count."],
        title_size=68, accent=WARM, foot=WHEN + " · 5/40 pools · CoinGecko onchain data")))
    return concat(S, "solana-dex-leaderboard-x-post2.mp4")

def post3():
    S = []
    S.append(seg_card("c01", 3.6, *card("c01", "SHIPPED · BUILDING IN PUBLIC", "One pool can dominate a DEX's reported volume.",
        [], title_size=74)))
    S.append(seg_rec("c02", "damm", 0.3, 11.2, caption("c02", "METEORA DAMM V2 · SORTED BY REPORTED VOLUME",
        "Reports $412M. $7.2M counts. 98% left out.", "One pool: $386M of 24h volume, $801M reserve, flagged reserve not believable · " + SNAP, accent=WARM)))
    S.append(cta_card("c03", 10.0, title="Solana DEX Leaderboard. Built for the long tail."))
    return concat(S, "solana-dex-leaderboard-x-post3.mp4")

def demo():
    S = []
    S.append(seg_card("d01", 6.5, *card("d01", "SUPERTEAM × COINGECKO · LONG TAIL HACKATHON", "Solana DEX Leaderboard",
        ["Volume, liquidity and flow across each DEX's top pools.", "Built on the CoinGecko API: /onchain/networks/solana/dexes and /dexes/{dex}/pools."], title_size=96)))
    S.append(seg_rec("d02", "overview", 0.3, 12.8, caption("d02", "THE SNAPSHOT",
        "24 of 40 DEXes ranked · $625M counted vs $1.64B reported", "Orca leads with $233M, 37% of counted volume · " + SNAP)))
    S.append(seg_rec("d03", "floor", 0.3, 8.5, caption("d03", "SAME SNAPSHOT · MOVE THE FLOOR",
        "Any → $50k → $10k, on the live board", "No floor: counted volume $1.22B. The $100M reserve cap still applies.", accent=WARM)))
    S.append(seg_rec("d04", "pumpswap", 0.4, 9.8, caption("d04", "EXPAND A ROW · PUMPSWAP",
        "Reports $597M. $80.0M passes the $10k floor. 87% left out.", "5 of 40 pools pass · FEPE / SOL: $34.5M volume, <$1 reserve")))
    S.append(seg_rec("d05", "damm", 0.3, 11.2, caption("d05", "EXPAND A ROW · METEORA DAMM V2",
        "Reports $412M. $7.2M counts. 98% left out.", "One pool: $386M volume and $801M reserve, flagged reserve not believable", accent=WARM)))
    S.append(seg_rec("d06", "method", 0.4, 8.6, caption("d06", "OPEN METHOD",
        "Every number traces back to a CoinGecko endpoint", "Top 40 pools per DEX, by 24h volume. A DEX with more is undercounted, not totalled.")))
    S.append(cta_card("d07", 8.5, title="Solana DEX Leaderboard. Built for the long tail."))
    return concat(S, "solana-dex-leaderboard-demo.mp4")

if __name__ == "__main__":
    for w in (sys.argv[1:] or ["post1", "post2", "post3", "demo"]):
        print(globals()[w]())
