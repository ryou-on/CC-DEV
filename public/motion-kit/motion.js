/* ============================================================
   motion-kit — 「動きの名前」で呼べる描画部品（Canvas 2D）
   全て時刻 t（秒）の純粋関数。seek(t) 方式の CM テンプレートから共通で使う。
   名前は note「イージングとは？AIに伝わる文字と図の動きの名前」の10用語＋当プロジェクトの「ペタッ」「ワイプ」。
   ============================================================ */
(function (G) {
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));

  /* ---- イージング（Easing）：動きの速さの変化 ---- */
  const E = {
    linear: x => x,
    easeIn: x => x * x * x,                                           // イーズイン：最初ゆっくり→だんだん速く
    easeOut: x => 1 - Math.pow(1 - x, 3),                             // イーズアウト：勢いよく入って最後にゆっくり止まる
    easeInOut: x => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2),
    expoOut: x => (x === 1 ? 1 : 1 - Math.pow(2, -10 * x)),           // 強いイーズアウト
    backOut: x => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); },  // 少し行き過ぎて戻る
  };
  const prog = (t, start, dur, ease = E.linear) => { const x = clamp((t - start) / dur); return x <= 0 ? 0 : x >= 1 ? 1 : ease(x); };   // 開始前は必ず0・終了後は必ず1（backOut の誤差対策）

  /* ---- ループ（Loop）：period 秒で1周。つなぎ目が分からないように最初へ戻る ---- */
  const loopT = (t, period) => ((t % period) + period) % period;

  const FONT = '"Hiragino Sans","Noto Sans CJK JP","Noto Sans JP","Yu Gothic",sans-serif';
  function font(ctx, size, weight = 800) { ctx.font = `${weight} ${size}px ${FONT}`; ctx.textBaseline = 'alphabetic'; }

  /* ---- キネティック・タイポグラフィ（Kinetic typography）：1語ずつ勢いよく出す ---- */
  function kinetic(ctx, t, { words, x, y, size, colors = ['#fff'], start = 0, stagger = 0.22, dur = 0.45, maxW = null }) {
    font(ctx, size, 900); ctx.textAlign = 'left';
    if (maxW) { const tw = ctx.measureText(words.join('')).width; if (tw > maxW) { size = size * maxW / tw; font(ctx, size, 900); } }   // 幅に収める
    const ws = words.map(w => ctx.measureText(w).width);
    let cx = x - ws.reduce((a, b) => a + b, 0) / 2;
    words.forEach((w, i) => {
      const p = clamp((t - start - i * stagger) / dur);
      if (p <= 0) { cx += ws[i]; return; }                            // 動き出す前は描かない（最初から見えてしまう不具合を防ぐ）
      const s = E.backOut(p), dy = (1 - E.expoOut(p)) * size * 0.35;
      ctx.save(); ctx.translate(cx + ws[i] / 2, y + dy); ctx.scale(s, s); ctx.globalAlpha = clamp(p * 3);
      ctx.fillStyle = colors[i % colors.length]; ctx.fillText(w, -ws[i] / 2, size * 0.35);
      ctx.restore(); cx += ws[i];
    });
  }

  /* ---- タイプライター（Typewriter）：1文字ずつ打ち込む＋最後にカーソル点滅 ---- */
  function typewriter(ctx, t, { text, x, y, size, color = '#fff', start = 0, cps = 14, cursor = true }) {
    if (t < start) return;
    const chars = [...text], n = Math.min(chars.length, Math.floor((t - start) * cps));
    font(ctx, size, 700); ctx.textAlign = 'left'; ctx.fillStyle = color;
    const s = chars.slice(0, n).join(''); ctx.fillText(s, x, y);
    const typing = n < chars.length, blinkOn = Math.floor(t * 2) % 2 === 0;
    if (cursor && (typing || blinkOn)) ctx.fillRect(x + ctx.measureText(s).width + size * 0.08, y - size * 0.85, size * 0.07, size);
  }

  /* ---- マスク（Mask reveal）：見えない枠の中から下からせり上がる。1行ずつ少し遅らせる ---- */
  function mask(ctx, t, { lines, x, y, size, lineGap = 1.25, color = '#fff', start = 0, stagger = 0.15, dur = 0.6, align = 'center', out = null }) {
    font(ctx, size, 900); ctx.textAlign = align;
    lines.forEach((line, i) => {
      const p = prog(t, start + i * stagger, dur, E.expoOut); if (p <= 0) return;
      const q = out == null ? 0 : prog(t, out + i * stagger * 0.5, 0.35, E.easeIn);
      const ly = y + i * size * lineGap, lh = size * 1.3;
      ctx.save(); ctx.beginPath(); ctx.rect(-1e4, ly - size * 1.05, 2e4, lh); ctx.clip();
      ctx.fillStyle = Array.isArray(color) ? color[i % color.length] : color;
      ctx.fillText(line, x, ly + (1 - p) * lh - q * lh); ctx.restore();
    });
  }

  /* ---- ローワーサード（Lower third）：下1/3に出る名前・案内の帯。start で出て end で引っ込む ---- */
  function lowerThird(ctx, t, { title, sub = '', x, y, w, size = 44, start = 0, end = 1e9, bar = '#0E1A63', accent = '#FFD400', color = '#fff' }) {
    const pin = prog(t, start, 0.45, E.expoOut), pout = prog(t, end, 0.35, E.easeIn);
    const k = pin * (1 - pout); if (k <= 0) return;
    const h = size * (sub ? 2.4 : 1.7);
    ctx.fillStyle = accent; ctx.fillRect(x, y, size * 0.18, h * Math.min(1, k * 1.6));
    ctx.fillStyle = bar; ctx.fillRect(x + size * 0.18, y, w * k, h);
    ctx.save(); ctx.beginPath(); ctx.rect(x, y, w * k + size * 0.18, h); ctx.clip();
    font(ctx, size, 800); ctx.textAlign = 'left'; ctx.fillStyle = color;
    ctx.fillText(title, x + size * 0.6, y + size * 1.15);
    if (sub) { font(ctx, size * 0.6, 600); ctx.globalAlpha = 0.85; ctx.fillText(sub, x + size * 0.6, y + size * 1.95); ctx.globalAlpha = 1; }
    ctx.restore();
  }

  /* ---- カウントアップ（Count up）：0 から目標値まで増える ---- */
  function countUp(ctx, t, { value, x, y, size, color = '#fff', start = 0, dur = 1.6, prefix = '', suffix = '', suffixSize = 0.45 }) {
    if (t < start) return;
    const v = Math.round(value * prog(t, start, dur, E.expoOut));
    const num = prefix + v.toLocaleString('ja-JP');
    font(ctx, size, 900); const nw = ctx.measureText(num).width;
    font(ctx, size * suffixSize, 800); const sw = ctx.measureText(suffix).width;
    const left = x - (nw + sw) / 2;
    ctx.textAlign = 'left'; ctx.fillStyle = color;
    font(ctx, size, 900); ctx.fillText(num, left, y);
    font(ctx, size * suffixSize, 800); ctx.fillText(suffix, left + nw + size * 0.05, y);
  }

  /* ---- インフォグラフィック・アニメーション（Infographic animation）：棒グラフが下から伸びる ---- */
  function bars(ctx, t, { data, x, y, w, h, start = 0, stagger = 0.18, dur = 0.7, color = '#1F6FD6', hi = null, label = '#0E1A63' }) {
    const max = Math.max(...data.map(d => d.value)), gap = w / data.length, bw = gap * 0.58;
    data.forEach((d, i) => {
      const p = prog(t, start + i * stagger, dur, E.easeOut), bh = h * d.value / max * p;
      const bx = x + i * gap + (gap - bw) / 2;
      ctx.fillStyle = i === hi ? '#FFD400' : color; ctx.fillRect(bx, y - bh, bw, bh);
      font(ctx, Math.min(30, gap * 0.28), 700); ctx.textAlign = 'center'; ctx.fillStyle = label;
      ctx.fillText(d.label, bx + bw / 2, y + 36);
    });
  }

  /* ---- ラインアニメーション（Line animation）：線がペンで描かれるように伸びる（矢印付き可） ---- */
  function line(ctx, t, { points, start = 0, dur = 1, color = '#0E1A63', width = 10, arrow = true, dash = null }) {
    const seg = []; let L = 0;
    for (let i = 1; i < points.length; i++) { const d = Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]); seg.push(d); L += d; }
    let rem = L * prog(t, start, dur, E.easeInOut); if (rem <= 0) return;
    ctx.save(); ctx.strokeStyle = color; ctx.lineWidth = width; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    if (dash) ctx.setLineDash(dash);
    ctx.beginPath(); ctx.moveTo(...points[0]);
    let tip = points[0], dir = [1, 0];
    for (let i = 1; i < points.length && rem > 0; i++) {
      const k = Math.min(1, rem / seg[i - 1]), a = points[i - 1], b = points[i];
      tip = [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k]; dir = [b[0] - a[0], b[1] - a[1]];
      ctx.lineTo(...tip); rem -= seg[i - 1];
    }
    ctx.stroke(); ctx.setLineDash([]);
    if (arrow) {
      const ang = Math.atan2(dir[1], dir[0]), s = width * 2.6;
      ctx.fillStyle = color; ctx.beginPath(); ctx.moveTo(tip[0] + Math.cos(ang) * s, tip[1] + Math.sin(ang) * s);
      ctx.lineTo(tip[0] + Math.cos(ang + 2.4) * s, tip[1] + Math.sin(ang + 2.4) * s);
      ctx.lineTo(tip[0] + Math.cos(ang - 2.4) * s, tip[1] + Math.sin(ang - 2.4) * s); ctx.fill();
    }
    ctx.restore();
  }

  /* ---- ロゴアニメーション（Logo animation）：丸いロゴが線で描かれてから中が塗られ、名前が出る ---- */
  function logo(ctx, t, { x, y, r, text = '', start = 0, color = '#1F6FD6', textColor = '#0E1A63', img = null }) {
    const p1 = prog(t, start, 0.7, E.easeInOut), p2 = prog(t, start + 0.6, 0.35, E.easeOut);
    if (p1 <= 0) return;
    ctx.save(); ctx.strokeStyle = color; ctx.lineWidth = r * 0.12; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.arc(x, y, r, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * p1); ctx.stroke();
    ctx.globalAlpha = p2; ctx.fillStyle = color; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
    if (img) ctx.drawImage(img, x - r * 0.62, y - r * 0.62, r * 1.24, r * 1.24);
    else { ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.moveTo(x - r * 0.28, y - r * 0.4); ctx.lineTo(x + r * 0.45, y); ctx.lineTo(x - r * 0.28, y + r * 0.4); ctx.fill(); }   // 再生マーク
    ctx.restore();
    if (text) mask(ctx, t, { lines: [text], x, y: y + r + r * 0.9, size: r * 0.62, color: textColor, start: start + 0.85 });
  }

  /* ---- ペタッ（Stamp）：手前から押し付けて少し跳ねる。シール・ハンコ用 ---- */
  function stamp(ctx, t, { text, x, y, size, start = 0, color = '#e8333a', rot = -0.12 }) {
    const a = t - start; if (a < 0) return;
    const p = clamp(a / 0.12), settle = a < 0.12 ? 0 : 0.06 * Math.sin((a - 0.12) * 30) * Math.exp(-(a - 0.12) * 9);
    const s = 1 + (1 - p) * 0.7 + settle;
    font(ctx, size, 900); const w = ctx.measureText(text).width + size * 0.8, h = size * 1.5;
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s); ctx.globalAlpha = clamp(a / 0.05);
    ctx.strokeStyle = color; ctx.lineWidth = size * 0.1; ctx.strokeRect(-w / 2, -h / 2, w, h);
    ctx.fillStyle = color; ctx.textAlign = 'center'; ctx.fillText(text, 0, size * 0.36);
    ctx.restore();
  }

  /* ---- ワイプ（Wipe）：色の面が左から右へ画面を塗り替える ---- */
  function wipe(ctx, t, { x, y, w, h, color, start = 0, dur = 0.5, from = 'left' }) {
    const p = prog(t, start, dur, E.expoOut); if (p <= 0) return;
    ctx.fillStyle = color;
    if (from === 'left') ctx.fillRect(x, y, w * p, h); else ctx.fillRect(x + w * (1 - p), y, w * p, h);
  }

  G.MK = { E, clamp, prog, loopT, font, kinetic, typewriter, mask, lowerThird, countUp, bars, line, logo, stamp, wipe };
})(window);
