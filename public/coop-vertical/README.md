# 生協ブース 縦型キャッチ（coop-vertical）

通りすがりの人に **1〜2秒で伝わる「動くポスター」**。見出しは出しっぱなし、動くのは中央の実演と帯の点滅だけ。
3〜4秒の継ぎ目のないループを、約32秒につないで書き出している（キオスクの繰り返し再生でも継ぎ目が出ない）。**効果音あり**（AAC）。

指は素材画像 `hand.png`、押した瞬間の黄色い線は `taplines.png`（いただいた素材から切り出し）。指先の位置は `index.html` の `HAND_TIP`。

## パターン
| ファイル名の頭 | 見出し | 中央の動き | 下の帯 |
|---|---|---|---|
| `p1-oseru` | この動画、押せます。 | スマホの動画のボタンを指が押す → クイズに切り替わる → 正解 → 元に戻る（3.2秒）。音：ポッ→シュッ→ポッ→ピンポーン | 生協初登場｜実演中（赤ランプ点滅） |
| `p5-sensei` | 先生、授業動画ありますか？ | 動画ファイルに「？」が付いて押せる動画に変わる（4秒）。音：音程が上がるポッ×6 | 生協初登場｜実演中 |
| `p8-jitsuenchu` | 生協初登場／触れる動画 実演中 | p1 と同じ実演 | 隣のPCで、触れます → |

## 4種類の向き（モニターの置き方で選ぶ）
| ファイル名の末尾 | 大きさ | 使う場面 |
|---|---|---|
| `_tate.mp4` | 1080×1920 | Windows の「設定 → ディスプレイ → 画面の向き」を **縦** にしている |
| `_yoko-migi.mp4` | 1920×1080 | Windows は横のまま、**モニターを右回り（時計回り）に倒して**縦に置いている |
| `_yoko-hidari.mp4` | 1920×1080 | Windows は横のまま、**モニターを左回り（反時計回り）に倒して**縦に置いている |
| `_yoko-chuuou.mp4` | 1920×1080 | モニターを **横置きのまま** 流す（中央に縦の画面、左右は紺） |

迷ったら、まず `_yoko-migi` を流し、文字が逆さなら `_yoko-hidari` に替える。

## 書き出し
```bash
cd public/coop-vertical
python3 ../coop-reels/make_audio.py "?p=1" out/_loop-p1.wav index.html      # 効果音（台本は index.html の SFX_BY_P）
python3 ../motion-kit/render.py index.html out/_loop-p1.mp4 30 "?p=1"         # 1ループ分（3.2秒）。同名の .wav があれば音も入る
ffmpeg -stream_loop 9 -i out/_loop-p1.mp4 -c copy out/p1-oseru_tate.mp4       # 10回つなぐ＝32秒
ffmpeg -i out/p1-oseru_tate.mp4 -vf "transpose=2" -c:a copy out/p1-oseru_yoko-migi.mp4     # 左に90°回す
ffmpeg -i out/p1-oseru_tate.mp4 -vf "transpose=1" -c:a copy out/p1-oseru_yoko-hidari.mp4   # 右に90°回す
ffmpeg -i out/p1-oseru_tate.mp4 -vf "scale=608:1080,pad=1920:1080:656:0:color=0x0E1A63" -c:a copy out/p1-oseru_yoko-chuuou.mp4
```
サーバーでは `CHROMIUM_PATH=/opt/pw-browsers/chromium-1243/chrome-linux64/chrome` を付ける。
ブラウザで `index.html?p=1` を開くと、そのまま実時間でループ再生される。
