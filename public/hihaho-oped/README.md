# hihaho OP / ED（ロゴキャッチ）

動画の頭に付けるオープニング（OP）と、最後に付けるエンディング（ED）。0.5秒と1秒の2種類。効果音あり。

| 種類 | 動き | 音 |
|---|---|---|
| OP | アイコンがポンと出る → 左へ寄って文字がワイプ → 下に黄色い線が走る（最後はロゴが出そろった状態） | ポッ → シュッ →（1秒版）きらめき／（0.5秒版）ポッ |
| ED | 出そろったロゴが少し大きめから落ち着く → 白に溶ける（最後は白） | やわらかい2音 |

## ファイル（`out/`）
`hihaho-{op|ed}-{0.5s|1s}_{向き}.mp4`

| 向き | 大きさ | 使う場面 |
|---|---|---|
| `_yoko` | 1920×1080 | 普通の横画面 |
| `_tate` | 1080×1920 | 縦画面（Windows の画面の向きを縦にしている） |
| `_yoko-migi` | 1920×1080 | 縦の映像を、モニターを**右回り**に倒して流す |
| `_yoko-hidari` | 1920×1080 | 縦の映像を、モニターを**左回り**に倒して流す |

## 作り直し
```bash
cd public/hihaho-oped
python3 ../coop-reels/make_audio.py "?k=op&d=1&o=h" out/hihaho-op-1s_yoko.wav index.html
python3 ../motion-kit/render.py index.html out/hihaho-op-1s_yoko.mp4 30 "?k=op&d=1&o=h"
```
`?k=op|ed`（種類）・`?d=0.5|1`（秒。ほかの長さも可）・`?o=v|h`（縦・横）。動きは長さに対する割合で書いているので、長さを変えても同じ流れになる。

## ほかの動画につなぐ
```bash
printf "file 'hihaho-op-1s_yoko.mp4'\nfile '本編.mp4'\nfile 'hihaho-ed-1s_yoko.mp4'\n" > list.txt
ffmpeg -f concat -safe 0 -i list.txt -c:v libx264 -pix_fmt yuv420p -crf 18 -c:a aac out.mp4
```
