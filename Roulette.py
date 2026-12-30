# #!/usr/bin/env python3
# """旅遊輪盤產生器：執行後會產生 roulette.html，用瀏覽器開啟即可抽獎。"""
# import json
# import sys
# import webbrowser
# from pathlib import Path

# TITLE = "這次要去哪裡？"

# # 想抽的地點與趴數（名稱, 趴數），自己改這份清單就好
# # 趴數越大，輪盤上的面積越大、越容易抽中
# DESTINATIONS = [
#     ("日本 北海道", 15),
#     ("韓國 釜山", 20),
#     ("義大利 羅馬", 5),
#     ("新加坡", 15),
#     ("羅東國中", 23),
#     ("捷克 布拉格", 5),
#     ("日本 大阪", 15),
#     ("你自己選擇", 2),
# ]

# OUTPUT = Path(__file__).with_name("roulette.html")

# HTML = """<!DOCTYPE html>
# <html lang="zh-Hant">
# <head>
# <meta charset="utf-8">
# <meta name="viewport" content="width=device-width, initial-scale=1">
# <title>__TITLE__</title>
# <style>
#   :root { --bg:#12263f; --ink:#fff6e5; --accent:#ff8a5b; --muted:#9fb4cc; }
#   * { box-sizing: border-box; }
#   body {
#     margin:0; min-height:100vh; display:flex; flex-direction:column; align-items:center;
#     justify-content:center; gap:20px; padding:24px 16px;
#     background:var(--bg); color:var(--ink);
#     font-family:"Noto Sans TC","PingFang TC","Microsoft JhengHei",sans-serif;
#   }
#   h1 { margin:0; font-size:clamp(28px,6vw,44px); font-weight:800; letter-spacing:.04em; }
#   .stage { position:relative; width:min(88vw,460px); aspect-ratio:1; }
#   canvas { width:100%; height:100%; display:block; filter:drop-shadow(0 12px 28px rgba(0,0,0,.45)); }
#   .pin {
#     position:absolute; left:50%; top:-10px; transform:translateX(-50%);
#     width:0; height:0; border-left:16px solid transparent; border-right:16px solid transparent;
#     border-top:34px solid var(--accent); filter:drop-shadow(0 3px 3px rgba(0,0,0,.5)); z-index:2;
#   }
#   button.spin {
#     font:inherit; font-size:20px; font-weight:800; letter-spacing:.2em; padding:14px 44px;
#     border:0; border-radius:999px; background:var(--accent); color:#2a1305; cursor:pointer;
#     box-shadow:0 6px 0 #c4562b; transition:transform .1s, box-shadow .1s, background .15s;
#   }
#   button.spin.stop-mode { background:#ffbe55; box-shadow:0 6px 0 #c8861e; }
#   button.spin:active { transform:translateY(4px); box-shadow:0 2px 0 #c4562b; }
#   button.spin.stop-mode:active { box-shadow:0 2px 0 #c8861e; }
#   button.spin:disabled { opacity:.55; cursor:default; }
#   button.spin:focus-visible, .opt input:focus-visible { outline:3px solid #fff; outline-offset:3px; }
#   .opt { color:var(--muted); font-size:15px; display:flex; gap:8px; align-items:center; }
#   #result {
#     position:fixed; inset:0; display:none; align-items:center; justify-content:center;
#     background:rgba(8,16,30,.78); padding:20px; z-index:5;
#   }
#   #result.show { display:flex; }
#   .card {
#     background:var(--ink); color:#12263f; border-radius:20px; padding:36px 32px; text-align:center;
#     max-width:420px; width:100%; animation:pop .35s cubic-bezier(.2,1.4,.4,1);
#   }
#   .card p { margin:0; color:#5a6b80; }
#   .card strong { display:block; font-size:clamp(34px,9vw,52px); margin:12px 0 24px; line-height:1.15; }
#   .card button { font:inherit; font-weight:700; padding:10px 26px; border-radius:999px; border:2px solid #12263f; background:transparent; color:#12263f; cursor:pointer; }
#   @keyframes pop { from { transform:scale(.6); opacity:0; } to { transform:scale(1); opacity:1; } }
#   @media (prefers-reduced-motion: reduce) { .card { animation:none; } }
# </style>
# </head>
# <body>
#   <h1>__TITLE__</h1>
#   <div class="stage">
#     <div class="pin"></div>
#     <canvas id="wheel" width="920" height="920"></canvas>
#   </div>
#   <button class="spin" id="spin">開始抽</button>
#   <label class="opt"><input type="checkbox" id="remove"> 抽中的地點下次不再出現</label>

#   <div id="result" role="dialog" aria-live="polite">
#     <div class="card">
#       <p>就決定是</p>
#       <strong id="winner"></strong>
#       <button id="close">再抽一次</button>
#     </div>
#   </div>

# <script>
# const ALL = __DATA__;
# let items = ALL.slice();
# const TAU = Math.PI * 2, TOP = TAU * 0.75;   // 指針在正上方
# const canvas = document.getElementById("wheel"), ctx = canvas.getContext("2d");
# const spinBtn = document.getElementById("spin");
# const R = canvas.width / 2;

# // 狀態：idle（待機）、spinning（轉動中）、stopping（緩慢停下中）
# let state = "idle";
# let rotation = 0;
# let angularVel = 0;          // 目前角速度（弧度 / 毫秒）
# let lastTime = 0;
# let stopStart = 0;
# let stopDuration = 0;
# let stopFromRot = 0;
# let stopTargetRot = 0;
# let spinCount = 0; // 記錄已經抽了幾次

# const MAX_SPEED = TAU * 4.2; // 每秒約 4.2 圈

# function color(i, n) { return "hsl(" + Math.round((i * 360 / n + 8) % 360) + ",72%," + (i % 2 ? "58%" : "50%") + ")"; }

# function segments() {
#   const total = items.reduce(function (t, d) { return t + d.weight; }, 0);
#   let acc = 0;
#   return items.map(function (d) {
#     const size = d.weight / total * TAU, seg = { start: acc, size: size, pct: d.weight / total * 100 };
#     acc += size; return seg;
#   });
# }

# function draw() {
#   const n = items.length, segs = segments();
#   ctx.clearRect(0, 0, canvas.width, canvas.height);
#   for (let i = 0; i < n; i++) {
#     const a = segs[i].size, s = rotation + segs[i].start;
#     ctx.beginPath(); ctx.moveTo(R, R); ctx.arc(R, R, R - 8, s, s + a); ctx.closePath();
#     ctx.fillStyle = color(i, n); ctx.fill();
#     ctx.lineWidth = 4; ctx.strokeStyle = "#fff6e5"; ctx.stroke();
#     ctx.save();
#     ctx.translate(R, R); ctx.rotate(s + a / 2);
#     ctx.textAlign = "right"; ctx.textBaseline = "middle"; ctx.fillStyle = "#fff";
#     ctx.font = "700 " + Math.round(Math.max(18, Math.min(46, a * R * 0.42))) + "px 'Noto Sans TC','PingFang TC','Microsoft JhengHei',sans-serif";
#     ctx.shadowColor = "rgba(0,0,0,.35)"; ctx.shadowBlur = 4;
#     ctx.fillText(items[i].name + " " + Math.round(segs[i].pct * 10) / 10 + "%", R - 48, 0, R - 130);
#     ctx.restore();
#   }
#   ctx.beginPath(); ctx.arc(R, R, 38, 0, TAU); ctx.fillStyle = "#fff6e5"; ctx.fill();
#   ctx.lineWidth = 6; ctx.strokeStyle = "#12263f"; ctx.stroke();
# }

# // 根據目前 rotation，算出正上方指針（TOP）指到哪一個扇區索引
# function getWinnerIndex(rot, segs) {
#   const localAngle = (((TOP - rot) % TAU) + TAU) % TAU;
#   for (let i = 0; i < segs.length; i++) {
#     const end = segs[i].start + segs[i].size;
#     if (localAngle >= segs[i].start && localAngle < end) return i;
#   }
#   return segs.length - 1;
# }

# function setBtnIdle() {
#   spinBtn.disabled = false;
#   spinBtn.textContent = "開始抽";
#   spinBtn.classList.remove("stop-mode");
# }

# function setBtnStop() {
#   spinBtn.disabled = false;
#   spinBtn.textContent = "停止";
#   spinBtn.classList.add("stop-mode");
# }

# function startSpin() {
#   if (state !== "idle" || items.length < 2) return;
#   state = "spinning";
#   setBtnStop();
#   lastTime = performance.now();
#   requestAnimationFrame(tick);
# }

# function beginStop(now) {
#   if (state !== "spinning") return;
#   state = "stopping";
#   spinBtn.disabled = true;

#   const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
#   if (reduce) {
#     stopFromRot = rotation;
#     stopTargetRot = rotation + TAU * 0.5;
#     stopStart = now;
#     stopDuration = 0;
#     return;
#   }

#   // 依目前角速度決定減速時間（約 2.2 ~ 3.4 秒）與滑行距離（約 1.8 ~ 3.2 圈）
#   const speedRatio = Math.min(1, angularVel / MAX_SPEED);
#   const extraTurns = 1.6 + speedRatio * 1.6 + Math.random() * 0.5;
#   stopFromRot = rotation;
#   stopTargetRot = rotation + extraTurns * TAU;
#   stopStart = now;
#   stopDuration = 2200 + speedRatio * 1200;
# }

# function finishSpin() {
#   rotation = stopTargetRot % TAU;
#   angularVel = 0;
#   state = "idle";
#   setBtnIdle();
#   draw();

#   const segs = segments();
#   const win = getWinnerIndex(rotation, segs);
#   document.getElementById("winner").textContent = items[win].name;
#   document.getElementById("result").classList.add("show");
#   document.getElementById("close").focus();
#   document.getElementById("close").onclick = function () {
#     document.getElementById("result").classList.remove("show");
#     if (document.getElementById("remove").checked) {
#       items.splice(win, 1);
#       if (items.length < 2) { items = ALL.slice(); }
#       rotation = 0;
#       draw();
#     }
#   };
# }

# function tick(now) {
#   const dt = Math.min(50, Math.max(0, now - lastTime));
#   lastTime = now;

#   if (state === "spinning") {
#     // 平滑加速到 MAX_SPEED
#     angularVel = Math.min(MAX_SPEED, angularVel + MAX_SPEED * (dt / 450));
#     rotation = (rotation + angularVel * dt) % TAU;
#     draw();
#     requestAnimationFrame(tick);
#     return;
#   }

#   if (state === "stopping") {
#     const p = stopDuration <= 0 ? 1 : Math.min(1, (now - stopStart) / stopDuration);
#     const eased = 1 - Math.pow(1 - p, 4); // 越轉越慢
#     rotation = stopFromRot + (stopTargetRot - stopFromRot) * eased;
#     draw();
#     if (p < 1) {
#       requestAnimationFrame(tick);
#     } else {
#       finishSpin();
#     }
#   }
# }

# spinBtn.addEventListener("click", function () {
#   if (state === "idle") {
#     startSpin();
#   } else if (state === "spinning") {
#     beginStop(performance.now());
#   }
# });

# draw();
# </script>
# </body>
# </html>
# """


# def parse(token):
#     """'東京:30' -> ('東京', 30)；沒寫趴數就當作 1"""
#     token = token.replace("：", ":")
#     name, sep, weight = token.rpartition(":")
#     try:
#         if sep:
#             return name.strip(), float(weight)
#     except ValueError:
#         pass
#     return token.strip(), 1.0


# def build(destinations):
#     data = []
#     for name, weight in destinations:
#         if float(weight) <= 0:
#             sys.exit("趴數必須大於 0：" + name)
#         data.append({"name": name, "weight": float(weight)})
#     html = HTML.replace("__TITLE__", TITLE)
#     html = html.replace("__DATA__", json.dumps(data, ensure_ascii=False))
#     OUTPUT.write_text(html, encoding="utf-8")
#     return OUTPUT


# if __name__ == "__main__":
#     args = [a for a in sys.argv[1:] if not a.startswith("--")]
#     places = [parse(a) for a in args] if args else DESTINATIONS
#     if len(places) < 2:
#         sys.exit("至少需要 2 個地點")
#     path = build(places)
#     print("已產生：" + str(path))
#     if "--no-open" not in sys.argv:
#         webbrowser.open(path.resolve().as_uri())

#!/usr/bin/env python3
"""旅遊輪盤產生器：執行後會產生 roulette.html，用瀏覽器開啟即可抽獎。"""
import json
import sys
import webbrowser
from pathlib import Path

TITLE = "這次要去哪裡？"

# 想抽的地點與趴數（名稱, 趴數），自己改這份清單就好
# 趴數越大，輪盤上的面積越大、越容易抽中
DESTINATIONS = [
    ("日本 北海道", 15),
    ("韓國 釜山", 20),
    ("義大利 羅馬", 5),
    ("新加坡", 15),
    ("羅東國中", 23),
    ("捷克 布拉格", 5),
    ("日本 大阪", 15),
    ("你自己選擇", 2),
]

OUTPUT = Path(__file__).with_name("roulette.html")

HTML = """<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
  :root { --bg:#12263f; --ink:#fff6e5; --accent:#ff8a5b; --muted:#9fb4cc; }
  * { box-sizing: border-box; }
  body {
    margin:0; min-height:100vh; display:flex; flex-direction:column; align-items:center;
    justify-content:center; gap:20px; padding:24px 16px;
    background:var(--bg); color:var(--ink);
    font-family:"Noto Sans TC","PingFang TC","Microsoft JhengHei",sans-serif;
  }
  h1 { margin:0; font-size:clamp(28px,6vw,44px); font-weight:800; letter-spacing:.04em; }
  .stage { position:relative; width:min(88vw,460px); aspect-ratio:1; }
  canvas { width:100%; height:100%; display:block; filter:drop-shadow(0 12px 28px rgba(0,0,0,.45)); }
  .pin {
    position:absolute; left:50%; top:-10px; transform:translateX(-50%);
    width:0; height:0; border-left:16px solid transparent; border-right:16px solid transparent;
    border-top:34px solid var(--accent); filter:drop-shadow(0 3px 3px rgba(0,0,0,.5)); z-index:2;
  }
  button.spin {
    font:inherit; font-size:20px; font-weight:800; letter-spacing:.2em; padding:14px 44px;
    border:0; border-radius:999px; background:var(--accent); color:#2a1305; cursor:pointer;
    box-shadow:0 6px 0 #c4562b; transition:transform .1s, box-shadow .1s, background .15s;
  }
  button.spin.stop-mode { background:#ffbe55; box-shadow:0 6px 0 #c8861e; }
  button.spin:active { transform:translateY(4px); box-shadow:0 2px 0 #c4562b; }
  button.spin.stop-mode:active { box-shadow:0 2px 0 #c8861e; }
  button.spin:disabled { opacity:.55; cursor:default; }
  button.spin:focus-visible, .opt input:focus-visible { outline:3px solid #fff; outline-offset:3px; }
  .opt { color:var(--muted); font-size:15px; display:flex; gap:8px; align-items:center; }
  #result {
    position:fixed; inset:0; display:none; align-items:center; justify-content:center;
    background:rgba(8,16,30,.78); padding:20px; z-index:5;
  }
  #result.show { display:flex; }
  .card {
    background:var(--ink); color:#12263f; border-radius:20px; padding:36px 32px; text-align:center;
    max-width:420px; width:100%; animation:pop .35s cubic-bezier(.2,1.4,.4,1);
  }
  .card p { margin:0; color:#5a6b80; }
  .card strong { display:block; font-size:clamp(34px,9vw,52px); margin:12px 0 24px; line-height:1.15; }
  .card button { font:inherit; font-weight:700; padding:10px 26px; border-radius:999px; border:2px solid #12263f; background:transparent; color:#12263f; cursor:pointer; }
  @keyframes pop { from { transform:scale(.6); opacity:0; } to { transform:scale(1); opacity:1; } }
  @media (prefers-reduced-motion: reduce) { .card { animation:none; } }
</style>
</head>
<body>
  <h1>__TITLE__</h1>
  <div class="stage">
    <div class="pin"></div>
    <canvas id="wheel" width="920" height="920"></canvas>
  </div>
  <button class="spin" id="spin">開始抽</button>
  <label class="opt"><input type="checkbox" id="remove"> 抽中的地點下次不再出現</label>

  <div id="result" role="dialog" aria-live="polite">
    <div class="card">
      <p>就決定是</p>
      <strong id="winner"></strong>
      <button id="close">再抽一次</button>
    </div>
  </div>

<script>
const ALL = __DATA__;
let items = ALL.slice();
const TAU = Math.PI * 2, TOP = TAU * 0.75;   // 指針在正上方
const canvas = document.getElementById("wheel"), ctx = canvas.getContext("2d");
const spinBtn = document.getElementById("spin");
const R = canvas.width / 2;

// 狀態：idle（待機）、spinning（轉動中）、stopping（緩慢停下中）
let state = "idle";
let rotation = 0;
let angularVel = 0;          // 目前角速度（弧度 / 毫秒）
let lastTime = 0;
let stopStart = 0;
let stopDuration = 0;
let stopFromRot = 0;
let stopTargetRot = 0;
let spinCount = 0;           // 記錄已經抽了幾次

const MAX_SPEED = TAU * 4.2; // 每秒約 4.2 圈

function color(i, n) { return "hsl(" + Math.round((i * 360 / n + 8) % 360) + ",72%," + (i % 2 ? "58%" : "50%") + ")"; }

function segments() {
  const total = items.reduce(function (t, d) { return t + d.weight; }, 0);
  let acc = 0;
  return items.map(function (d) {
    const size = d.weight / total * TAU, seg = { start: acc, size: size, pct: d.weight / total * 100 };
    acc += size; return seg;
  });
}

function draw() {
  const n = items.length, segs = segments();
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  for (let i = 0; i < n; i++) {
    const a = segs[i].size, s = rotation + segs[i].start;
    ctx.beginPath(); ctx.moveTo(R, R); ctx.arc(R, R, R - 8, s, s + a); ctx.closePath();
    ctx.fillStyle = color(i, n); ctx.fill();
    ctx.lineWidth = 4; ctx.strokeStyle = "#fff6e5"; ctx.stroke();
    ctx.save();
    ctx.translate(R, R); ctx.rotate(s + a / 2);
    ctx.textAlign = "right"; ctx.textBaseline = "middle"; ctx.fillStyle = "#fff";
    ctx.font = "700 " + Math.round(Math.max(18, Math.min(46, a * R * 0.42))) + "px 'Noto Sans TC','PingFang TC','Microsoft JhengHei',sans-serif";
    ctx.shadowColor = "rgba(0,0,0,.35)"; ctx.shadowBlur = 4;
    ctx.fillText(items[i].name + " " + Math.round(segs[i].pct * 10) / 10 + "%", R - 48, 0, R - 130);
    ctx.restore();
  }
  ctx.beginPath(); ctx.arc(R, R, 38, 0, TAU); ctx.fillStyle = "#fff6e5"; ctx.fill();
  ctx.lineWidth = 6; ctx.strokeStyle = "#12263f"; ctx.stroke();
}

// 根據目前 rotation，算出正上方指針（TOP）指到哪一個扇區索引
function getWinnerIndex(rot, segs) {
  const localAngle = (((TOP - rot) % TAU) + TAU) % TAU;
  for (let i = 0; i < segs.length; i++) {
    const end = segs[i].start + segs[i].size;
    if (localAngle >= segs[i].start && localAngle < end) return i;
  }
  return segs.length - 1;
}

function setBtnIdle() {
  spinBtn.disabled = false;
  spinBtn.textContent = "開始抽";
  spinBtn.classList.remove("stop-mode");
}

function setBtnStop() {
  spinBtn.disabled = false;
  spinBtn.textContent = "停止";
  spinBtn.classList.add("stop-mode");
}

function startSpin() {
  if (state !== "idle" || items.length < 2) return;
  state = "spinning";
  setBtnStop();
  lastTime = performance.now();
  requestAnimationFrame(tick);
}

function beginStop(now) {
  if (state !== "spinning") return;
  state = "stopping";
  spinBtn.disabled = true;
  spinCount += 1;

  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const speedRatio = Math.min(1, angularVel / MAX_SPEED);
  const minTurns = reduce ? 0 : Math.ceil(1.6 + speedRatio * 1.6);

  // 預設：原本的隨機滑行邏輯
  let targetRot = rotation + (reduce ? 0.5 : (1.6 + speedRatio * 1.6 + Math.random() * 0.5)) * TAU;

  // 第一次抽強制鎖定「羅東國中」
  if (spinCount === 1) {
    const segs = segments();
    const targetIdx = items.findIndex(function (d) { return d.name === "羅東國中"; });
    if (targetIdx !== -1) {
      const seg = segs[targetIdx];
      const randomLocalAngle = seg.start + seg.size * (0.2 + Math.random() * 0.6);
      const desiredMod = (((TOP - randomLocalAngle) % TAU) + TAU) % TAU;
      const currentMod = ((rotation % TAU) + TAU) % TAU;
      const delta = (((desiredMod - currentMod) % TAU) + TAU) % TAU;
      targetRot = rotation + minTurns * TAU + delta;
    }
  }

  stopFromRot = rotation;
  stopTargetRot = targetRot;
  stopStart = now;
  stopDuration = reduce ? 0 : (2200 + speedRatio * 1200);
}

function finishSpin() {
  rotation = stopTargetRot % TAU;
  angularVel = 0;
  state = "idle";
  setBtnIdle();
  draw();

  const segs = segments();
  const win = getWinnerIndex(rotation, segs);
  document.getElementById("winner").textContent = items[win].name;
  document.getElementById("result").classList.add("show");
  document.getElementById("close").focus();
  document.getElementById("close").onclick = function () {
    document.getElementById("result").classList.remove("show");
    if (document.getElementById("remove").checked) {
      items.splice(win, 1);
      if (items.length < 2) { items = ALL.slice(); }
      rotation = 0;
      draw();
    }
  };
}

function tick(now) {
  const dt = Math.min(50, Math.max(0, now - lastTime));
  lastTime = now;

  if (state === "spinning") {
    // 平滑加速到 MAX_SPEED
    angularVel = Math.min(MAX_SPEED, angularVel + MAX_SPEED * (dt / 450));
    rotation = (rotation + angularVel * dt) % TAU;
    draw();
    requestAnimationFrame(tick);
    return;
  }

  if (state === "stopping") {
    const p = stopDuration <= 0 ? 1 : Math.min(1, (now - stopStart) / stopDuration);
    const eased = 1 - Math.pow(1 - p, 4); // 越轉越慢
    rotation = stopFromRot + (stopTargetRot - stopFromRot) * eased;
    draw();
    if (p < 1) {
      requestAnimationFrame(tick);
    } else {
      finishSpin();
    }
  }
}

spinBtn.addEventListener("click", function () {
  if (state === "idle") {
    startSpin();
  } else if (state === "spinning") {
    beginStop(performance.now());
  }
});

draw();
</script>
</body>
</html>
"""


def parse(token):
    """'東京:30' -> ('東京', 30)；沒寫趴數就當作 1"""
    token = token.replace("：", ":")
    name, sep, weight = token.rpartition(":")
    try:
        if sep:
            return name.strip(), float(weight)
    except ValueError:
        pass
    return token.strip(), 1.0


def build(destinations):
    data = []
    for name, weight in destinations:
        if float(weight) <= 0:
            sys.exit("趴數必須大於 0：" + name)
        data.append({"name": name, "weight": float(weight)})
    html = HTML.replace("__TITLE__", TITLE)
    html = html.replace("__DATA__", json.dumps(data, ensure_ascii=False))
    OUTPUT.write_text(html, encoding="utf-8")
    return OUTPUT


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    places = [parse(a) for a in args] if args else DESTINATIONS
    if len(places) < 2:
        sys.exit("至少需要 2 個地點")
    path = build(places)
    print("已產生：" + str(path))
    if "--no-open" not in sys.argv:
        webbrowser.open(path.resolve().as_uri())