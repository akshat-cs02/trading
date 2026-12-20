#!/usr/bin/env python3
"""DOM/CSS-level visual QA audit (no headless browser available here:
only /opt/meta-chromium/chrome, whose headless startup is blocked by
'Hatch WebGL domain policy is required for browser startup'; no
playwright/puppeteer/selenium/wkhtmltoimage). Checks built standalone
+ server index structure, tap-target CSS, replay-bar order/adjacency,
viewport, external references, embedded-data cutoffs."""
import json
import re
from datetime import datetime, timezone

TP = "/home/hatch/workspace/trading-platform"
html = open(f"{TP}/platform/standalone.html").read()
index = open(f"{TP}/platform/index.html").read()
css = open(f"{TP}/platform/style.css").read()
checks = []


def chk(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    print(("PASS" if ok else "FAIL"), name, detail)


# standalone structure
for el in ["sym", "tfs", "zoomout", "zoomin", "autofit", "jumpDate", "jumpBtn",
           "replay", "ovBtn", "ovPanel", "tools", "legend", "cv", "replayBar",
           "stepbBar", "stepb", "modeLive", "modeBar", "play", "skip",
           "stepf", "speed", "scrub", "replayInfo", "hint"]:
    chk(f"standalone #{el} present", f'id="{el}"' in html)
order = [html.index(f'id="{i}"') for i in
         ["stepbBar", "stepb", "modeLive", "modeBar", "play", "skip", "stepf", "speed", "scrub"]]
chk("replay bar order: bar|sub|Live|Bar-by-bar|Play|Skip|sub|speed|scrub",
    order == sorted(order))
chk("Skip immediately after Play in DOM",
    html.index('id="play"') < html.index('id="skip"') < html.index('id="stepf"'))
chk("viewport meta width=device-width", 'name="viewport"' in html and "width=device-width" in html)
chk("no external http(s) resources in standalone",
    not re.findall(r'(?:src|href)\s*=\s*"https?://', html))
chk("no unreplaced placeholders", "__DATA__" not in html and "__OVERLAYS__" not in html
    and "__SCALE_MATH__" not in html and "__META__" not in html)
for pat, name in [(r"#replayBar button,#replayBar select\{min-height:48px", "replay buttons 48px"),
                  (r"#tools button\{width:44px;height:44px", "tool buttons 44x44"),
                  (r"#ovPanel button\{min-height:44px", "overlay toggles 44px"),
                  (r"#top select\{[^}]*min-height:44px", "symbol select 44px"),
                  (r"#replayBar\{display:flex;flex-wrap:wrap", "replay bar wraps (mobile)"),
                  (r"#top\{display:flex;flex-wrap:wrap", "top bar wraps (mobile)"),
                  (r"canvas\{display:block;touch-action:none\}", "canvas touch-action none")]:
    chk(f"standalone CSS: {name}", re.search(pat, html))
chk("standalone resize accounts top/replay/overlay/hint heights",
    "window.innerHeight-$(\"top\").offsetHeight-barH-ovH" in html)
# server index/css
for el in ["ovBar", "ovToggle"]:
    chk(f"server index #{el} present", f'id="{el}"' in index)
chk("server replay buttons 44px / mobile 48px",
    "#replayControls button, #replayControls select { min-height: 44px" in css
    and "#replayControls button, #replayControls select { min-height: 48px" in css)
chk("server mobile media query 640px", "@media (max-width: 640px)" in css)
# embedded data cutoffs
payload = json.load(open(f"{TP}/platform/data_payload.json"))
for sym, meta in payload["meta"].items():
    lasts = {tf: meta[tf]["last"] for tf in ["W1", "D1", "H4", "H1", "M15", "M5"]}
    print("EMBED", sym, lasts)
fx_last = payload["meta"]["EURUSD"]["M15"]["last"]
cr_last = payload["meta"]["BTC"]["M15"]["last"]
chk("embedded forex M15 cutoff Fri 2026-12-11 21:45", fx_last == "2026-12-11 21:45:00", fx_last)
chk("embedded crypto M15 cutoff Sat 2026-12-12 23:45", cr_last == "2026-12-12 23:45:00", cr_last)
chk("embedded XAUUSD M5 cutoff 2026-12-11 21:55",
    payload["meta"]["XAUUSD"]["M5"]["last"] == "2026-12-11 21:55:00")
chk("embedded BTC M5 cutoff 2026-12-12 23:55",
    payload["meta"]["BTC"]["M5"]["last"] == "2026-12-12 23:55:00")
# last embedded bar timestamps sanity (epoch -> UTC)
for sym in ["EURUSD", "XAUUSD", "BTC"]:
    ts = payload["data"][sym]["D1"][-1][0]
    print("LAST D1", sym, datetime.fromtimestamp(ts, timezone.utc), payload["data"][sym]["D1"][-1][1:])

fails = [c for c in checks if not c[1]]
print(f"DOM AUDIT: {len(checks) - len(fails)}/{len(checks)} pass")
raise SystemExit(1 if fails else 0)
