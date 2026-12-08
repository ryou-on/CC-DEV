# render.py — seek(t) 方式の HTML を MP4 に書き出す（汎用）
# 使い方: python3 render.py <html> <出力.mp4> [fps] [クエリ]   例) python3 render.py ../coop-reels/index.html out.mp4 30 "?reel=1"
# 同じフォルダに <出力名>.wav があれば音声も合成する
import os, pathlib, shutil, subprocess, sys
from playwright.sync_api import sync_playwright

html = pathlib.Path(sys.argv[1]).resolve(); out = pathlib.Path(sys.argv[2]).resolve()
fps = int(sys.argv[3]) if len(sys.argv) > 3 else 30
query = sys.argv[4] if len(sys.argv) > 4 else ""
tmp = out.parent / f"_frames_{out.stem}"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    pg.goto(html.as_uri() + query); pg.evaluate("window.READY")
    cw, ch = pg.evaluate("[document.querySelector('canvas').width, document.querySelector('canvas').height]")
    pg.set_viewport_size({"width": cw, "height": ch})   # 縦長のキャンバスもそのままの大きさで撮る
    n = int(round(pg.evaluate("window.DURATION") * fps))
    for i in range(n):
        pg.evaluate(f"window.seek({i / fps})")
        pg.locator("canvas").screenshot(path=str(tmp / f"{i:05d}.png"))
    b.close()
wav = out.with_suffix(".wav")
cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(tmp / "%05d.png")]
if wav.exists(): cmd += ["-i", str(wav)]
cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18"]
if wav.exists(): cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
subprocess.run(cmd + [str(out)], check=True); shutil.rmtree(tmp)
print("書き出し完了:", out)
