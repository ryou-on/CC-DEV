# 効果音の付け方（sticker-cm）

シール演出の効果音は、**外部の素材を使わず Python で合成**し、書き出し時に動画へ合成している。
映像の「各シールを貼る時刻」から音を鳴らすので、映像と音が必ず合う。

## 全体の流れ

```
index.html（シールの貼る時刻 t を持つ）
   │  ① make_audio.py が Playwright で時刻と色を読み取る
   ▼
make_audio.py（numpy で音を合成）→ audio.wav（モノラル 44.1kHz・動画と同じ長さ）
   │  ② render.py が audio.wav を見つけたら自動で合成
   ▼
render.py（映像の連番PNG + audio.wav → ffmpeg）→ sticker-cm.mp4（H.264 + AAC）
```

## 実行手順

```bash
cd public/sticker-cm
export CHROMIUM_PATH=/opt/pw-browsers/chromium-1243/chrome-linux64/chrome   # サーバーのみ。Mac は不要
pip install numpy scipy playwright

python3 make_audio.py     # 効果音を合成 → audio.wav
python3 render.py 30      # 映像を書き出し、audio.wav があれば音も合成 → sticker-cm.mp4
```

- 映像のタイミング（`T_FIRST` `T_FULL` `T_CATCH` `SPILL` など）を変えたら、**必ず `make_audio.py` を先にやり直す**（音は映像の時刻から作るため）。
- `audio.wav` を消して `render.py` を実行すると、音なしの動画になる。

## 音の構成（make_audio.py）

| 音 | いつ鳴るか | 作り方 |
|---|---|---|
| ペタッ（シール） | シール1枚ごと。925枚分 | 低音の胴鳴り（音程が急に下がる）＋短いノイズ。色で音程を変える（赤=150Hz・青=205Hz・緑=270Hz） |
| 盛り上がり（ライザー） | 1.6秒〜キャッチの直前 | 高域ノイズ＋上昇するサイン波。音量を二乗カーブで上げる |
| 一瞬の無音 | キャッチの 0.07 秒前 | ライザーを止めるだけ。次の衝撃を際立たせる |
| 衝撃（ドン） | `T_CATCH`（5.2秒） | 46Hz 付近の低音が落ちる＋ノイズバースト |
| きらめき | `T_CATCH` の 0.18 / 0.30 / 0.42 秒後 | C6・E6・G6 の上昇アルペジオ（言葉が1つずつ出るタイミング） |
| 締めのチャイム | `T_CATCH` の 0.62 秒後 | 2093Hz のベル音 |

### シール音が重ならないための工夫
- 序盤の14枚は音量 0.95 で1枚ずつはっきり鳴らす。
- 15枚目以降は `0.5 × (14/i)^0.25` で音量を下げ、下限を 0.10 にする。終盤は数百枚が重なるので、1枚ずつ聞こえず「厚み」になる。
- 最後に `tanh` でソフトクリップし、ピークを 0.89 に揃えて歪みを防ぐ。末尾 0.15 秒はフェードアウト。

## 調整したいとき（make_audio.py の該当箇所）

| やりたいこと | 変える場所 |
|---|---|
| ペタッを高く・低くする | `PETA = [peta(f) for f in (150, 205, 270)]` の3つの数字 |
| ペタッを短く・長くする | `peta()` の `0.11`（長さ秒）と `np.exp(-t * 38)`（減衰） |
| ペタッ全体を大きく・小さく | `add(PETA[c % 3], t0, g * ...)` の `g`。序盤は `0.95`、終盤は `0.5` と下限 `0.10` |
| 盛り上がりを長く・大きく | `r0, r1 = 1.6, t_catch - 0.07` の `1.6`（開始秒）、`* 0.34`（ノイズ量） |
| 衝撃を弱く・強く | `add(boom * 1.0 + burst * 0.7, t_catch, 0.95)` の各係数 |
| きらめきの音程を変える | `((1046.5, 0.18), (1318.5, 0.30), (1568.0, 0.42))`（周波数, 遅れ秒） |
| 全体の音量 | 末尾の `out *= 0.89` |

## 別の効果音（録音素材・フリー素材）に差し替える場合

1. 素材（wav / mp3）を `public/sticker-cm/sfx/` に置く。**ライセンスを必ず確認**し、商用利用可の素材だけ使う。
2. 合成する代わりに、`make_audio.py` の `PETA` を素材から読み込む。

   ```python
   from scipy.io import wavfile
   sr, x = wavfile.read("sfx/peta.wav")          # モノラル 44.1kHz に揃えておく
   x = x.astype(float) / 32768
   PETA = [x]                                     # 3色とも同じ音を使う場合
   ```
3. ffmpeg だけで素材を重ねる場合（時刻 `3.2` 秒に鳴らす例）。

   ```bash
   ffmpeg -y -i sticker-cm.mp4 -i sfx/hit.wav \
     -filter_complex "[1:a]adelay=3200|3200[a1];[0:a][a1]amix=inputs=2:normalize=0[a]" \
     -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k out.mp4
   ```

## 音だけ確認する

```bash
ffplay -nodisp -autoexit audio.wav                       # 再生（Mac は afplay audio.wav）
ffmpeg -i sticker-cm.mp4 -af volumedetect -vn -f null -  # 音量（max_volume が -1dB 前後なら歪みなし）
```

## 注意
- 音は SNS などに載せる場合、プラットフォームの音量基準（-14 LUFS 前後）に合わせると小さく感じることがある。必要なら `make_audio.py` の `out *= 0.89` を上げるか、`ffmpeg -af loudnorm` を通す。
- サーバーでは音を聞けない。最終的な聞こえ方は、Mac で再生して確認する。
