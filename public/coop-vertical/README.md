# 生協ブース 縦型キャッチ（coop-vertical）

通りすがりの人に **1〜2秒で伝わる「動くポスター」**。見出しは出しっぱなし、動くのは中央の実演と帯の点滅だけ。
3〜4秒の継ぎ目のないループを、約32秒につないで書き出している（キオスクの繰り返し再生でも継ぎ目が出ない）。**効果音あり**（AAC）。

指は素材画像 `hand.png`、押した瞬間の黄色い線は `taplines.png`（いただいた素材から切り出し）。指先の位置は `index.html` の `HAND_TIP`。

## パターン（v2：足を止める理由を強化）
全パターン共通：上に「生協初登場」の帯／下の帯に「スクラッチでボールペン進呈」「無料で試せます｜隣のPC・担当：田畑」／ふちを点線の電飾が回る。
帯の文言は `index.html` 冒頭の `CONFIG`（`offer`・`where`・`debut`）で差し替える。

| ファイル名の頭 | 狙う相手 | 見出し | 中央の動き | 下の一文 |
|---|---|---|---|---|
| `p2-scratch` | 全員（プレゼント） | 動画をスクラッチ／ボールペン進呈！ | 指が銀の面を削る → 「当たり！ボールペン プレゼント」（4秒） | 動画を削って、その場でもらえる。 |
| `p3-shinzou` | 全員（実物で引く） | この心臓、押せます。 | 本物の心臓3Dモデルの絵が拍動 → 押せる印で解説 → 質問に答えて正解（4秒）。3Dを回す見せ方はしない（製品の本筋＝解説と質問を見せる） | 実際に試せます！ |
| `p9-mitafuri` | 学生 | 見たふり、バレます。 | 居眠り中に質問カードがドンと出る（4秒） | 動画の途中で、質問が出ます。 |
| `p5-sensei` | 先生 | 先生、その動画 見られてますか？ | 視聴チェック表（視聴済・途中まで・未視聴）が埋まる（4秒） | 成果が見える動画教材を、作れます。 |
| `p1-oseru` | 全員（コンセプト） | この動画、押せます。 | ボタンを押す → 見たい内容を選ぶ → ジャンプ（3.2秒） | いまある動画を、インタラクティブ動画に。 |
| `p8-jitsuenchu` | 全員（イベント感） | 生協初登場／押せる動画 実演中 | p1 と同じ実演 | — |

## 心臓の3Dモデル（p3）
- 出典：Sketchfab「Beating-heart」by jalmer（原作「Beating Heart」by Dreamwasabducted）https://sketchfab.com/3d-models/beating-heart-d9845afb1ee64ad094adc96320c67d98
- ライセンス：**CC BY 4.0**（商用利用可・**作者表示が必須**）。動画の枠の下にクレジットを常時表示している。消さないこと。
- `heart.png` は、モデルを標準の構図で表示した静止画。拍動は絵の拡大縮小で付けている（この環境では、モデル内蔵のアニメーションを再生できなかったため）。

## ロゴキャッチ（動画と動画の間）
`?p=logo`：白地に hihaho ロゴがポンと出て止まる（2秒）。長さは `index.html` の `LOOP.logo`。
- **各パターンの動画**：ループ約32秒のあとにロゴキャッチ2秒（計34秒）。どの順で続けて流しても、間にロゴが入る。
- **`all-6patterns`**：6パターンを順につないだ1本（約79秒）。各パターン3ループ（約10〜12秒）→ ロゴキャッチ → 次へ。順番は p2 → p3 → p9 → p8 → p1 → p5。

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
