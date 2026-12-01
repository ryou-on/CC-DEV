# make_audio.py — シール演出の効果音を合成して audio.wav を作る（外部素材なし・numpy のみ）
# index.html の各シールの貼る時刻を読み取り、その瞬間に「ペタッ」を鳴らす。最後のキャッチに合わせて盛り上がり→衝撃→きらめき。
# 使い方: CHROMIUM_PATH=... python3 make_audio.py   → audio.wav（render.py が自動で動画に合成）
import os, pathlib, wave
import numpy as np
from scipy.signal import butter, lfilter
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent
SR = 44100

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    pg.goto((HERE / "index.html").resolve().as_uri()); pg.evaluate("window.READY")
    dur = pg.evaluate("window.DURATION"); t_catch = pg.evaluate("T_CATCH")
    stk = pg.evaluate("stickers.map(s => [s.t, COLORS.indexOf(s.col)])")
    b.close()

n = int(dur * SR); out = np.zeros(n)
rng = np.random.default_rng(7)
def lp(x, fc, order=2): bb, aa = butter(order, fc / (SR / 2), "low"); return lfilter(bb, aa, x)
def hp(x, fc, order=2): bb, aa = butter(order, fc / (SR / 2), "high"); return lfilter(bb, aa, x)
def add(sig, t0, gain=1.0):
    i = int(t0 * SR); j = min(n, i + len(sig))
    if i < n: out[i:j] += sig[: j - i] * gain

# ---- シールの「ペタッ」：低い胴鳴り（音程が落ちる）＋短いノイズ。色ごとに音程を変える（赤=低 青=中 緑=高）----
def peta(base):
    t = np.arange(int(0.11 * SR)) / SR
    f = base * (1 + 1.1 * np.exp(-t * 55))
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 38)
    tap = lp(rng.standard_normal(len(t)), 3500) * np.exp(-t * 170) * 0.9
    return (body * 0.9 + tap * 0.6) * np.minimum(1, t * 800)
PETA = [peta(f) for f in (150, 205, 270)]
for i, (t0, c) in enumerate(stk):
    g = 0.95 if i < 14 else max(0.10, 0.5 * (14 / i) ** 0.25)          # 序盤は一枚ずつはっきり、終盤は重なって厚みになる
    add(PETA[c % 3], t0, g * rng.uniform(0.75, 1.0))

# ---- 盛り上がり（ライザー）：増えていく間じゅう上がっていくノイズ → キャッチ直前で一瞬の無音 ----
r0, r1 = 1.6, t_catch - 0.07
m = int((r1 - r0) * SR); tt = np.linspace(0, 1, m)
noise = hp(rng.standard_normal(m), 800) * (tt ** 2.2) * 0.34
sweep = np.sin(2 * np.pi * np.cumsum(220 * (2 ** (tt * 3))) / SR) * (tt ** 2.5) * 0.12
add(lp(noise, 9000) + sweep, r0)

# ---- 衝撃（キャッチ登場）：低音の落下＋ノイズバースト ----
t = np.arange(int(0.9 * SR)) / SR
boom = np.sin(2 * np.pi * np.cumsum(46 + 110 * np.exp(-t * 14)) / SR) * np.exp(-t * 5.5)
burst = lp(rng.standard_normal(len(t)), 2500) * np.exp(-t * 28)
add(boom * 1.0 + burst * 0.7, t_catch, 0.95)

# ---- きらめき：C6-E6-G6 の上昇アルペジオ（言葉が1つずつ出るタイミング）----
for k, (f, dt) in enumerate(((1046.5, 0.18), (1318.5, 0.30), (1568.0, 0.42))):
    tn = np.arange(int(0.55 * SR)) / SR
    note = (np.sin(2 * np.pi * f * tn) + 0.35 * np.sin(2 * np.pi * 2 * f * tn)) * np.exp(-tn * 6.5)
    add(note, t_catch + dt, 0.30)
# 最後に一音、締めのチャイム
tn = np.arange(int(1.2 * SR)) / SR
add((np.sin(2 * np.pi * 2093 * tn) + 0.3 * np.sin(2 * np.pi * 3139 * tn)) * np.exp(-tn * 4.5), t_catch + 0.62, 0.22)

# ---- 仕上げ：ソフトクリップ → 音量を揃える → 最後0.15秒フェード ----
out = np.tanh(out * 1.3); out /= max(1e-9, np.max(np.abs(out))); out *= 0.89
fade = int(0.15 * SR); out[-fade:] *= np.linspace(1, 0, fade)
pcm = (out * 32767).astype("<i2")
with wave.open(str(HERE / "audio.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print(f"効果音を書き出し: audio.wav ({dur}秒, シール{len(stk)}枚分)")
