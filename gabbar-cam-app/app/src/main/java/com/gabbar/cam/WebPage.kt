package com.gabbar.cam

/** Laptop/browser viewer page served by the host phone at GET /. */
object WebPage {
    val HTML: String = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Device Sync</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: #0a0a0c; color: #f2f2f5; font-family: system-ui, sans-serif;
         min-height: 100vh; display: flex; flex-direction: column; }
  header { display: flex; align-items: center; gap: 12px; padding: 14px 18px; }
  header h1 { font-size: 20px; letter-spacing: .5px; }
  header h1 span { color: #f5c518; }
  #status { margin-left: auto; font-size: 13px; color: #9a9aa8; }
  #stage { flex: 1; display: flex; align-items: center; justify-content: center;
           background: #000; overflow: hidden; position: relative; min-height: 50vh; }
  #view { max-width: 100%; max-height: 100%; object-fit: contain; display: none; }
  #pinbox { text-align: center; padding: 30px 18px; }
  #pinbox p { color: #9a9aa8; margin-bottom: 14px; font-size: 14px; }
  #pin { background: #14141b; border: 1px solid #2a2a35; color: #f2f2f5;
         font-size: 22px; letter-spacing: 6px; text-align: center;
         padding: 12px; border-radius: 12px; width: 220px; outline: none; }
  #pin:focus { border-color: #f5c518; }
  .bar { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center;
         padding: 14px; }
  button { background: #14141b; color: #f2f2f5; border: 1px solid #2a2a35;
           padding: 10px 18px; border-radius: 999px; font-size: 14px;
           cursor: pointer; }
  button:hover { border-color: #f5c518; }
  button.on { background: #f5c518; color: #0a0a0c; border-color: #f5c518;
              font-weight: 600; }
  #connect { background: #f5c518; color: #0a0a0c; font-weight: 700;
             border-color: #f5c518; margin-left: 8px; padding: 12px 26px; }
</style>
</head>
<body>
<header>
  <h1>DEVICE <span>SYNC</span></h1>
  <div id="status">Not connected</div>
</header>

<div id="pinbox">
  <p>Enter the PIN shown on the host phone</p>
  <input id="pin" inputmode="numeric" maxlength="6" placeholder="PIN">
  <button id="connect">Connect</button>
</div>

<div id="stage"><img id="view" alt="Live view"></div>

<div class="bar" id="controls" style="display:none">
  <button id="bCamera" class="on">Camera</button>
  <button id="bScreen">Screen</button>
  <button id="bFront">Front</button>
  <button id="bBack" class="on">Back</button>
  <button id="bTorch">Torch</button>
  <button id="bRotate">Rotate</button>
  <button id="bFull">Fullscreen</button>
</div>

<script>
var pin = localStorage.getItem('gabbarCamPin') || '';
var source = 'camera';
var rotation = 0;
var torch = false;
var connected = false;
var img = document.getElementById('view');
var statusEl = document.getElementById('status');
document.getElementById('pin').value = pin;

function streamUrl() {
  return '/stream?pin=' + encodeURIComponent(pin) + '&source=' + source +
         '&t=' + Date.now();
}
function startStream() {
  img.style.display = 'block';
  img.src = streamUrl();
}
img.onerror = function () {
  if (!connected) return;
  statusEl.textContent = 'Reconnecting...';
  setTimeout(function () { if (connected) startStream(); }, 2000);
};
img.onload = function () {
  statusEl.textContent = 'Live - ' + source;
};

function control(action) {
  fetch('/control?pin=' + encodeURIComponent(pin) + '&action=' + action)
    .catch(function () {});
}
function setSource(s) {
  source = s;
  document.getElementById('bCamera').className = s === 'camera' ? 'on' : '';
  document.getElementById('bScreen').className = s === 'screen' ? 'on' : '';
  if (connected) startStream();
}
function setFacing(front) {
  document.getElementById('bFront').className = front ? 'on' : '';
  document.getElementById('bBack').className = front ? '' : 'on';
  control(front ? 'front' : 'back');
}

document.getElementById('connect').onclick = function () {
  pin = document.getElementById('pin').value.trim();
  if (!pin) return;
  fetch('/status?pin=' + encodeURIComponent(pin))
    .then(function (r) { return r.json(); })
    .then(function (j) {
      if (!j.ok) { statusEl.textContent = 'Wrong PIN'; return; }
      localStorage.setItem('gabbarCamPin', pin);
      connected = true;
      document.getElementById('pinbox').style.display = 'none';
      document.getElementById('controls').style.display = 'flex';
      statusEl.textContent = 'Live - ' + source;
      startStream();
    })
    .catch(function () { statusEl.textContent = 'Cannot reach host phone'; });
};
document.getElementById('pin').addEventListener('keydown', function (e) {
  if (e.key === 'Enter') document.getElementById('connect').click();
});
document.getElementById('bCamera').onclick = function () { setSource('camera'); };
document.getElementById('bScreen').onclick = function () { setSource('screen'); };
document.getElementById('bFront').onclick = function () { setFacing(true); };
document.getElementById('bBack').onclick = function () { setFacing(false); };
document.getElementById('bTorch').onclick = function () {
  torch = !torch;
  this.className = torch ? 'on' : '';
  control(torch ? 'torch_on' : 'torch_off');
};
document.getElementById('bRotate').onclick = function () {
  rotation = (rotation + 90) % 360;
  img.style.transform = 'rotate(' + rotation + 'deg)';
};
document.getElementById('bFull').onclick = function () {
  var stage = document.getElementById('stage');
  if (document.fullscreenElement) document.exitFullscreen();
  else if (stage.requestFullscreen) stage.requestFullscreen();
};
</script>
</body>
</html>
""".trimIndent()
}
