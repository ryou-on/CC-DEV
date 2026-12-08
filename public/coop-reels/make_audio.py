# make_audio.py — index.html の効果音の台本（window.SFX）を読んで WAV を合成する（外部素材なし）
# 使い方: python3 make_audio.py "<クエリ>" <出力.wav> [HTML]   例) python3 make_audio.py "?reel=1" out/reel1-nayami-30s.wav
#        HTML を省略すると同じフォルダの index.html（例：../coop-vertical/index.html も指定できる）
# 出力名を動画と同じにすると、../motion-kit/render.py が自動で動画に合成する
import os, sys, pathlib, wave
import numpy as np
from scipy.signal import butter, lfilter
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent
query, out_path = sys.argv[1], pathlib.Path(sys.argv[2])
html = pathlib.Path(sys.argv[3]) if len(sys.argv) > 3 else HERE / "index.html"
SR = 44100
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
    pg = b.new_page(); pg.goto(html.resolve().as_uri() + query); pg.evaluate("window.READY")
    dur = pg.evaluate("window.DURATION"); events = pg.evaluate("window.SFX"); b.close()

rng = np.random.default_rng(11)
n = int(dur * SR); mix = np.zeros(n)
def lp(x, fc): bb, aa = butter(2, fc / (SR / 2), "low"); return lfilter(bb, aa, x)
def hp(x, fc): bb, aa = butter(2, fc / (SR / 2), "high"); return lfilter(bb, aa, x)
def T(sec): return np.arange(int(sec * SR)) / SR
def tone(f, t): return np.sin(2 * np.pi * np.cumsum(np.broadcast_to(f, t.shape)) / SR)
def noise(m): return rng.standard_normal(m)

# ---- 音の部品（すべて短い配列を返す） ----
def s_peta(f=200):                                        # ペタッ：胴鳴りが急に下がる＋短いノイズ
    t = T(0.11); body = tone(f * (1 + 1.1 * np.exp(-t * 55)), t) * np.exp(-t * 38)
    return (body * 0.9 + lp(noise(len(t)), 3500) * np.exp(-t * 170) * 0.6) * np.minimum(1, t * 800)
def s_stamp(f=0):                                         # ハンコ：重い「ドン」
    t = T(0.3); return tone(70 + 120 * np.exp(-t * 30), t) * np.exp(-t * 14) + lp(noise(len(t)), 1800) * np.exp(-t * 45) * 0.8
def s_type(f=0):                                          # 打鍵：カチッ
    t = T(0.03); return hp(noise(len(t)), 2000) * np.exp(-t * 260) * 0.8 + tone(rng.uniform(1800, 2600), t) * np.exp(-t * 300) * 0.3
def s_whoosh(f=0):                                        # ワイプ・マスク：シュッ
    t = T(0.38); env = np.sin(np.pi * np.minimum(1, t / 0.38)) ** 2
    return (lp(noise(len(t)), 5000) * 0.6 + hp(noise(len(t)), 3000) * np.linspace(0.1, 0.6, len(t))) * env
def s_pop(f=880):                                         # 語が出る：ポッ（音程が少し上がる）
    t = T(0.12); return tone(f * (0.75 + 0.35 * np.minimum(1, t / 0.03)), t) * np.exp(-t * 30)
def s_hit(f=0):                                           # 衝撃：低音の落下＋バースト
    t = T(0.9); return tone(46 + 110 * np.exp(-t * 14), t) * np.exp(-t * 5.5) + lp(noise(len(t)), 2500) * np.exp(-t * 28) * 0.7
def s_chime(f=0):                                         # きらめき：C6-E6-G6 → C7
    out = np.zeros(int(1.3 * SR))
    for k, (ff, dt) in enumerate(((1046.5, 0), (1318.5, 0.09), (1568, 0.18), (2093, 0.3))):
        t = T(0.9); v = (np.sin(2 * np.pi * ff * t) + 0.3 * np.sin(4 * np.pi * ff * t)) * np.exp(-t * 6); i = int(dt * SR); out[i:i + len(v)] += v * 0.5
    return out
def s_riser(d=2.0):                                       # 盛り上がり：上がっていくノイズ＋サイン
    t = T(d); u = t / d
    return hp(noise(len(t)), 800) * u ** 2.2 * 0.5 + tone(220 * 2 ** (u * 3), t) * u ** 2.5 * 0.2
def s_click(f=0):                                         # マウスのクリック
    t = T(0.05); c = hp(noise(len(t)), 3000) * np.exp(-t * 400)
    out = np.zeros(int(0.12 * SR)); out[:len(c)] += c; out[int(0.06 * SR):int(0.06 * SR) + len(c)] += c * 0.6; return out
def s_warn(f=0):                                          # 警告：ピッ・ピッ
    t = T(0.12); b = np.sign(np.sin(2 * np.pi * 988 * t)) * 0.35 * np.minimum(1, (0.12 - t) * 80)
    return lp(b, 4000)
def s_drop(f=0): return s_peta(120) * 0.6                 # 着地：ポスッ
def s_tick(f=0):                                          # おみくじの切り替え：チッ
    t = T(0.02); return hp(noise(len(t)), 4000) * np.exp(-t * 500) * 0.5
def s_ding(f=0):                                          # 正解：ピンポーン
    out = np.zeros(int(1.0 * SR))
    for ff, dt in ((1318.5, 0), (1046.5, 0.22)):
        t = T(0.75); v = (np.sin(2 * np.pi * ff * t) + 0.25 * np.sin(4 * np.pi * ff * t)) * np.exp(-t * 4.5); i = int(dt * SR); out[i:i + len(v)] += v
    return out
def s_count(d=1.0):                                       # カウントアップ：最初は速く、だんだんゆっくりの刻み
    out = np.zeros(int((d + 0.05) * SR)); tt = 0.0; c = s_tick() * 1.4
    while tt < d:
        i = int(tt * SR); out[i:i + len(c)] += c[: len(out) - i]; tt += 0.025 + 0.11 * (tt / d) ** 2
    return out
def s_coin(f=0):                                          # 金額：チャリーン
    out = np.zeros(int(1.0 * SR))
    for ff, dt in ((2637, 0), (3136, 0.07), (3951, 0.14)):
        t = T(0.7); v = np.sin(2 * np.pi * ff * t) * np.exp(-t * 7) * (1 + 0.3 * np.sin(2 * np.pi * 31 * t)); i = int(dt * SR); out[i:i + len(v)] += v * 0.45
    return out

GEN = {"peta": s_peta, "stamp": s_stamp, "type": s_type, "whoosh": s_whoosh, "pop": s_pop, "hit": s_hit, "chime": s_chime,
       "riser": s_riser, "click": s_click, "warn": s_warn, "drop": s_drop, "tick": s_tick, "ding": s_ding, "count": s_count, "coin": s_coin}
BASE = {"peta": 0.9, "stamp": 0.9, "type": 0.35, "whoosh": 0.5, "pop": 0.45, "hit": 0.95, "chime": 0.28, "riser": 0.6,
        "click": 0.6, "warn": 0.45, "drop": 0.7, "tick": 0.35, "ding": 0.35, "count": 0.5, "coin": 0.4}
cache = {}
for e in events:
    k = e["k"]; arg = e.get("d", e.get("f", 0))
    key = (k, round(arg, 2)) if k not in ("type", "tick", "whoosh") else None   # 打鍵などは毎回少し違う音にする
    sig = cache.get(key) if key else None
    if sig is None:
        sig = GEN[k](arg) if arg else GEN[k]()
        if key: cache[key] = sig
    i = int(e["t"] * SR); j = min(n, i + len(sig))
    if i < n: mix[i:j] += sig[: j - i] * BASE[k] * e.get("g", 1.0)

mix = np.tanh(mix * 1.2); mix /= max(1e-9, np.max(np.abs(mix))); mix *= 0.89    # ソフトクリップ→ピーク -1dB
f = int(0.04 * SR); mix[:f] *= np.linspace(0, 1, f); mix[-f:] *= np.linspace(1, 0, f)   # つなぎ目のプツッ防止
with wave.open(str(out_path), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype("<i2").tobytes())
print(f"効果音: {out_path.name}  {dur}秒・{len(events)}音")
