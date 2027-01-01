# Builds the installable araTrain app (PWA) from the controller in template.html,
# so the app and the guide page share one copy of the driving code.
# Run from /home/claude:  python3 app_src/build_app.py
import re, os, json, shutil, subprocess

APP_VERSION = "1.25"
SRC = "template.html"
OUT = "app"

t = open(SRC).read()

def between(s, a, b, start=0):
    i = s.index(a, start); j = s.index(b, i + len(a)); return s[i:j], i, j

# ---------- CSS ----------
base_css, _, _ = between(t, "<style>\n:root{", "</style>")
base_css = base_css[len("<style>\n"):]
i_drive = t.index('<section id="drive">')
cssA_start = t.rindex("<style>", 0, i_drive)
cssA = t[cssA_start + 7:t.index("</style>", cssA_start)]
i_wrap = t.index('<div class="wrap">', i_drive)
cssB_start = t.rindex("<style>", 0, i_wrap)
cssB = t[cssB_start + 7:t.index("</style>", cssB_start)]
css = base_css + "\n" + cssA + "\n" + cssB

# no web fonts in the app (it must work offline): fall back to Android's own fonts
css = css.replace('"Barlow Condensed"', "@@BC@@")
css = re.sub(r"\bBarlow\b", "Barlow,Roboto,system-ui,sans-serif", css)
css = css.replace("@@BC@@", '"Barlow Condensed","Roboto Condensed",sans-serif-condensed,Roboto,sans-serif')

# ---------- HTML pieces ----------
scene, _, _ = between(t, '<div class="scene" id="scene">', '<div id="alerts"', i_drive)
scene = scene.rstrip()
alerts = '<div id="alerts" class="alerts" role="status" aria-live="polite"></div>'
# smaller four-wheel loco for the app
LOCO = """<svg id="loco" viewBox="0 -12 300 162" role="img" aria-label="Locomotive">
      <defs><radialGradient id="glow"><stop offset="0" stop-color="#ffd65a" stop-opacity=".9"/><stop offset="1" stop-color="#ffd65a" stop-opacity="0"/></radialGradient><radialGradient id="glowR"><stop offset="0" stop-color="#ff3b3b" stop-opacity=".9"/><stop offset="1" stop-color="#ff3b3b" stop-opacity="0"/></radialGradient></defs>
      <ellipse id="beamF" cx="292" cy="60" rx="46" ry="20" fill="url(#glow)" opacity="0"/>
      <ellipse id="beamR" cx="8" cy="16" rx="36" ry="16" fill="url(#glowR)" opacity="0"/>
      <!-- wheels, mostly behind the frame -->
      <g id="wheels" fill="#8f959c"><circle cx="96" cy="131" r="17"/><circle cx="206" cy="131" r="17"/></g>
      <!-- frame, couplers, fuel tank, axle boxes -->
      <rect x="26" y="96" width="248" height="40" rx="2" fill="#1b1e24"/>
      <path d="M60 96v40M240 96v40M26 116h34M240 116h34" stroke="#3a3f47" stroke-width="1.5"/>
      <rect x="8" y="103" width="18" height="12" rx="2" fill="#1b1e24"/><rect x="4" y="105" width="6" height="8" rx="1" fill="#30353d"/>
      <rect x="274" y="103" width="18" height="12" rx="2" fill="#1b1e24"/><rect x="290" y="105" width="6" height="8" rx="1" fill="#30353d"/>
      <rect x="84" y="114" width="24" height="22" rx="2" fill="#30353d"/><circle cx="96" cy="125" r="7" fill="#8f959c"/>
      <rect x="194" y="114" width="24" height="22" rx="2" fill="#30353d"/><circle cx="206" cy="125" r="7" fill="#8f959c"/>
      <rect x="104" y="99" width="94" height="11" rx="5.5" fill="#3a3f47"/>
      <!-- cab -->
      <rect x="28" y="4" width="104" height="92" fill="#d7262e"/>
      <rect x="23" y="-3" width="114" height="9" rx="2" fill="#a41c22"/>
      <rect id="aux" x="60" y="-8" width="16" height="6" rx="3" fill="#555"/>
      <rect x="34" y="11" width="38" height="84" rx="2" fill="none" stroke="#a41c22" stroke-width="1.5"/>
      <rect x="40" y="17" width="26" height="40" rx="5" fill="#2a3340" stroke="#111317" stroke-width="2.5"/>
      <rect id="cab" x="78" y="14" width="48" height="46" rx="2" fill="#2a3340"/>
      <path d="M78 14h48v46h-48zM102 14v46" stroke="#111317" stroke-width="2.5" fill="none"/>
      <!-- hood, with the sand dome and exhaust stack on top -->
      <path d="M128 42h130a10 10 0 0 1 10 10v44h-140z" fill="#d7262e"/>
      <path d="M170 44v52M206 44v52M242 44v52" stroke="#a41c22" stroke-width="1.5"/>
      <path d="M176 48h4v5h-4zM212 48h4v5h-4zM176 84h4v5h-4zM212 84h4v5h-4zM160 48h4v5h-4zM160 84h4v5h-4z" fill="#1b1e24"/>
      <path d="M178 42v-6a12 12 0 0 1 24 0v6z" fill="#d7262e"/><rect x="175" y="40" width="30" height="3" rx="1.5" fill="#b81f26"/>
      <rect x="228" y="12" width="11" height="30" rx="2" fill="#d7262e"/><rect x="226" y="39" width="15" height="4" rx="1.5" fill="#b81f26"/>
      <rect x="227" y="11" width="13" height="4" rx="1.5" fill="#b81f26"/>
      <circle cx="263" cy="60" r="6" fill="#a41c22"/><circle id="hlF" cx="263" cy="60" r="3.6" fill="#555"/>
      <path d="M140 56h106M140 56v40M192 56v40M246 56v40" stroke="#1b1e24" stroke-width="2" fill="none" stroke-linejoin="round"/>
      <circle cx="30" cy="16" r="5" fill="#a41c22"/><circle id="hlR" cx="30" cy="16" r="3" fill="#5a1216"/>
    </svg>"""
a = scene.index('<svg id="loco"'); b = scene.index('</svg>', a) + len('</svg>')
scene = scene[:a] + LOCO + scene[b:]
# notices go under the rails, inside the scene, so the page never jumps
k = scene.rindex("</div>"); scene = scene[:k] + "  " + alerts + "\n  " + scene[k:]
alerts = ""

i_cab = t.index('<div class="cab">', i_drive)
i_side = t.index('<div class="side">', i_cab)
cab = t[i_cab:i_side].rstrip()
def crep(a, b):
    global cab
    assert cab.count(a) == 1, a[:60]; cab = cab.replace(a, b)
# v1.18: one direction button (press to swap Forward / Reverse) where Forward was, Follow direction where Reverse was.
# #rev stays (hidden) because the base page's setDir() still sets it.
crep('''<div class="seg" role="group" aria-label="Direction">
            <button id="fwd" aria-pressed="true">Forward</button>
            <button id="rev" aria-pressed="false">Reverse</button>
          </div>''', '''<div class="grid2" id="dirRow">
            <button id="fwd" class="dirtog" aria-pressed="true" aria-label="Direction: forward. Press for reverse">Forward</button>
            <button class="tog" id="auto" aria-pressed="true"><svg class="bulb" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.6 10.8c.7.6 1.1 1.4 1.1 2.2v.5h5v-.5c0-.8.4-1.6 1.1-2.2A6 6 0 0 0 12 3z"/></svg>Follow direction</button>
            <button id="rev" aria-pressed="false" hidden>Reverse</button>
          </div>''')
crep('<button id="stop">STOP</button>\n          <button id="brake" aria-pressed="false">Brake off</button>',
     '<div class="sb"><button id="stop">STOP</button><button id="brake" aria-pressed="false">Brake off</button></div>')
a = cab.index('<div>\n            <h3>Lights</h3>'); b = cab.index('<div>\n            <h3>Sound</h3>')
cab = cab[:a] + """<div>
            <h3>Lights and outputs</h3>
            <div class="grid2" id="outBtns"><button class="tog" id="dimBtn" aria-pressed="false">Dim</button></div>
          </div>
          <div id="soundSec">
            <h3>Sound</h3>""" + cab[b + len('<div>\n            <h3>Sound</h3>'):]
side_end = t.index('\n      </div>\n    </div>\n  </div>\n</section>', i_side)
boxes = ['<div class="box">' + p.rstrip() for p in t[i_side + len('<div class="side">'):side_end].split('<div class="box">')[1:]]
assert len(boxes) == 3, len(boxes)
speed_box, battery_box, settings_box = boxes
assert settings_box.count('<label class="sl">Volume') == 1
settings_box = settings_box.replace('<label class="sl">Volume', '<label class="sl" id="volRow">Volume<span id="volNote"></span>')
# v1.10: brightness and dimmed brightness for each LED driver (filled in by renderLampLv), in place of one pair for all
for _a, _b in (('<label class="sl">LED brightness <span id="pv">100</span>%<input id="pbr" type="range" min="5" max="100" step="5" value="100"></label>',
                ''),
               ('<label class="sl">Dimmed brightness <span id="uv">25</span>%<input id="udim" type="range" min="5" max="100" step="5" value="25"></label>', '')):
    assert settings_box.count(_a) == 1, _a[:60]; settings_box = settings_box.replace(_a, _b)
# the guide's long hint under the momentum slider is left out of the app
_h0 = settings_box.index('<p class="hint">Drag the throttle handle'); _h1 = settings_box.index('</p>', _h0) + 4
settings_box = settings_box[:_h0].rstrip() + settings_box[_h1:]

# v1.11: Settings is a menu of pages, like Board build. Pull the guide's controls out of its one settings box.
def _grab(src, start, end):
    a = src.index(start); b = src.index(end, a) + len(end); return src[a:b]
vol_html = _grab(settings_box, '<label class="sl" id="volRow">', '</label>')
ymax_html = _grab(settings_box, '<label class="sl">Speed limit', '</label>')
mom_html = _grab(settings_box, '<label class="sl">Momentum', '</label>')
assert settings_box.count('<pre id="log" aria-live="off"></pre>') == 1

# ---------- script ----------
js, _, _ = between(t, "<script>\n{\n", "\n}\n</script>")
js = js[len("<script>\n{\n"):]

def cut(s, a, b_incl):
    i = s.index(a); j = s.index(b_incl, i) + len(b_incl); return s[:i] + s[j:]
def rep(s, a, b):
    assert s.count(a) == 1, a[:80]; return s.replace(a, b)

js = cut(js, "/* ---------- static data ---------- */", "tally();\n")       # guide-only tables
js = js[:js.index("/* ---------- code tabs and copy")]                         # guide-only code viewer
pass
# mode 'lost' = Bluetooth dropped, app is reconnecting
# sleepers: keep the scroll within one 52px sleeper pitch and move the strip with a transform, so every gap stays the same width
js = rep(js, "if(!reduce){tie-=st.cur*dt*6;$('scene').style.setProperty('--tie',tie.toFixed(1)+'px')}",
         "if(!reduce){tie=((tie-st.cur*dt*6)%52+52)%52;$('scene').style.setProperty('--tie',tie.toFixed(2)+'px')}")
# reverse lamp is red: dark red lens when off, bright red with a red glow when on
js = rep(js, "$('hlR').setAttribute('fill',r?'#ff4a4a':'#555');", "$('hlR').setAttribute('fill',r?'#ff3b3b':'#5a1216');")
js = rep(js, "$('bt').textContent=m==='ble'?'Disconnect':'Connect Bluetooth';",
         "$('bt').textContent=m==='ble'?'Disconnect':m==='lost'?'Stop':'Connect';")
js = rep(js, "$('sceneNote').textContent=m==='demo'?'Simulated locomotive':'Live from '+(dev&&dev.name||'locomotive');",
         "$('sceneNote').textContent=m==='demo'?'Simulated locomotive':m==='lost'?'Connection lost: reconnecting…':'Live from '+(dev&&dev.name||'locomotive');")
js = rep(js, "  demoEngine();\n}", "  demoEngine();afterMode(m);\n}")
# light and relay buttons are built from the user's button list (app_shell.js)
js = rep(js, "function syncRear(){const b=$('rearBtn');b.textContent=st.auto?'Rear · auto':'Rear';b.setAttribute('aria-pressed',!st.auto&&st.lights[1])}", "function syncRear(){syncOutputs()}")
js = rep(js, "function syncRelays(){document.querySelectorAll('.tog[data-r]').forEach(b=>b.setAttribute('aria-pressed',st.relays[+b.dataset.r]))}", "function syncRelays(){syncOutputs()}")
js = rep(js, "if(st.w&4)w.push(['info','No sound module'])", "if((st.w&4)&&build.sound)w.push(['info','No sound module']);tempAlerts(w)")
# the scene's head and tail lamps follow the Follow direction pair chosen in Settings
js = rep(js, "let f=st.lights[0],r=st.lights[1];\n  if(st.auto){f=st.lights[0]&&dirNow>0;r=st.lights[0]&&dirNow<0}",
         "const af=st.af??0,ar=st.ar??1;let f=st.lights[af],r=st.lights[ar];\n  if(st.auto){f=st.lights[af]&&st.dir>0;r=st.lights[af]&&st.dir<0}")
# the Follow direction buttons change with Forward / Reverse; the throttle command carries the direction at a standstill
js = rep(js, "function setDir(d){st.dir=d;$('fwd').setAttribute('aria-pressed',d>0);$('rev').setAttribute('aria-pressed',d<0);sendThrottle();draw()}",
         "function setDir(d){st.dir=d;$('fwd').setAttribute('aria-pressed',d>0);$('rev').setAttribute('aria-pressed',d<0);sendThrottle();draw();syncOutputs()}")
js = rep(js, "send('T'+st.dir*st.thr)},100)", "send(tCmd())},100)")
# v1.11: the demo battery follows the battery set in Settings (12 or 24 V, amp-hours)
js = rep(js, "st.vb=25.4-st.ah*.02-st.amps*.05;", "st.vb=(25.4-st.ah*.02-st.amps*.05)*(window.BATT_V||24)/24;")
js = rep(js, "(st.vb<23?1:0)", "(st.vb<23*(window.BATT_V||24)/24?1:0)")
js = rep(js, "st.vb=25.4;st.ah=12.5;st.cap=70;", "st.vb=25.4*(window.BATT_V||24)/24;st.ah=12.5;st.cap=window.BATT_AH||70;")
js = rep(js, "$('pbr').addEventListener('input',e=>{st.bright=+e.target.value;$('pv').textContent=st.bright;draw()});\n", "")
js = rep(js, "$('pbr').addEventListener('change',()=>send('P'+st.bright));\n", "")
js = rep(js, "$('udim').addEventListener('input',e=>{st.dimPct=+e.target.value;$('uv').textContent=st.dimPct;draw()});\n", "")
js = rep(js, "$('udim').addEventListener('change',()=>send('U'+st.dimPct));\n", "")
js = rep(js, "const lv=(st.dim?st.dimPct:st.bright)/100;", "const lvl=i=>((st.dim?st.dimL:st.brightL)[i]??100)/100,lv=lvl(af);")
js = rep(js, "$('beamR').setAttribute('opacity',r?.5*lv:0);", "$('beamR').setAttribute('opacity',r?.5*lvl(ar):0);")
js = rep(js, "'G'+(st.bell?1:0),'T'+st.dir*st.thr]", "'G'+(st.bell?1:0),tCmd()]")
# optional parts (Settings > Board build): battery alerts need the INA228, the speed readout needs the Hall sensor
js = rep(js, "if(st.w&32)w.push(", "if((st.w&32)&&BUILD.ina)w.push(")
js = rep(js, "if(st.w&16)w.push(", "if((st.w&16)&&BUILD.ina)w.push(")
js = rep(js, "$('ro').textContent=spd.toFixed(spd<10?1:0);$('roUnit').textContent=u+' · motor '+Math.round(Math.abs(s))+'%';",
         "$('ro').textContent=spd.toFixed(spd<10?1:0);$('roUnit').textContent=u;")   # motor % is shown above the throttle
# temperature packets (format 3) from firmware v1.3
js = rep(js, "if(d.byteLength<13||d.getUint8(0)!==1)return;", "if(d.byteLength>=8&&d.getUint8(0)===3){onTemp(d);return}if(d.byteLength>=6&&d.getUint8(0)===4){onDiag(d);return}if(d.byteLength<13||d.getUint8(0)!==1)return;")
js = rep(js, "if(dev&&dev.gatt.connected)dev.gatt.disconnect();setMode('demo')",
         "userClosed=true;clearTimeout(retryTimer);if(dev&&dev.gatt.connected)dev.gatt.disconnect();setMode('demo')")

# replace the connect handler with one that can reconnect on its own
a = js.index("$('bt').addEventListener('click',async()=>{")
b = js.index("setInterval(()=>{if(st.mode==='ble')send('K',true)},500);")
old = js[a:b]
body, _, _ = between(old, "sc.addEventListener('characteristicvaluechanged',e=>{", "});\n    await sc.startNotifications();")
body = body[len("sc.addEventListener('characteristicvaluechanged',e=>{"):]
resend, _, _ = between(old, "['Y'+st.ymax", ".forEach(c=>send(c));")
assert resend.count("'P'+st.bright,'U'+st.dimPct,") == 1
resend = resend.replace("'P'+st.bright,'U'+st.dimPct,", "")              # sendLamps() sends each driver's levels
new = """/* status packets from the main board */
function onStatus(e){""" + body + """}
let userClosed=false,retry=0,retryTimer=null;
async function attach(){
  setStatus('Connecting to '+dev.name+'…');
  const srv=await dev.gatt.connect(),svc=await srv.getPrimaryService(SVC);
  cmdCh=await svc.getCharacteristic(CMD);
  const sc=await svc.getCharacteristic(STAT);
  sc.addEventListener('characteristicvaluechanged',onStatus);
  await sc.startNotifications();
  cfgCh=null;boardInfo=null;                        /* firmware v1.5+: settings kept on the board */
  try{cfgCh=await svc.getCharacteristic(CFG)}catch(e){}
  if(cfgCh){try{await syncCfg()}catch(e){log('! settings: '+e.message)}}
  retry=0;setMode('ble');setStatus('Connected to '+dev.name+'.');
  send('Z'+Math.floor(Date.now()/1000));
  """ + resend + """.forEach(c=>send(c));
  send('I'+(build.syren2?1:0));sendFlash();sendAuto();sendLamps();sendBatt();sendSnd();sendWheel();sendMars();
}
/* after a dropout the throttle is put back to zero, so a reconnect can never set the train off again */
function onDisconnect(){
  cmdCh=null;drag=null;setThr(0,false);
  if(userClosed){userClosed=false;setMode('demo');setStatus('Disconnected.');return}
  buzz([200,100,200]);setMode('lost');tryReconnect();
}
function tryReconnect(){
  const waits=[500,1000,2000,3000,5000,5000,8000,8000];
  if(retry>=waits.length){retry=0;setMode('demo');setStatus('Lost the locomotive. Tap Connect to try again.');return}
  const wait=waits[retry++];
  setStatus('Connection lost: the train stops on its own. Reconnecting, try '+retry+' of '+waits.length+'…');
  retryTimer=setTimeout(async()=>{if(st.mode!=='lost')return;try{await attach()}catch(e){tryReconnect()}},wait);
}
$('bt').addEventListener('click',async()=>{
  if((st.mode==='ble'||st.mode==='lost')&&dev){userClosed=true;clearTimeout(retryTimer);
    if(dev.gatt.connected)dev.gatt.disconnect();else{userClosed=false;setMode('demo');setStatus('Disconnected.')}return}
  if(!navigator.bluetooth){setStatus('Bluetooth needs Chrome on Android (or a computer). Demo mode works everywhere.');return}
  try{
    setStatus('Choose your locomotive…');
    const d=await navigator.bluetooth.requestDevice({filters:[{namePrefix:'araTrain'},{services:[SVC]}],optionalServices:[SVC]});
    if(dev!==d){dev=d;dev.addEventListener('gattserverdisconnected',onDisconnect)}
    await attach();
  }catch(e){setStatus(e.name==='NotFoundError'?'No locomotive chosen.':'Could not connect: '+e.message);if(st.mode!=='ble')setMode('demo')}
});
"""
js = js[:a] + new + js[b:]

app_js = open("app_src/app_shell.js").read()
js = js + "\n" + app_js
js = rep(js, "setInterval(()=>{if(st.mode==='ble')send('K',true)},500);",
         "setInterval(()=>{if(st.mode==='ble')send('K',true)},250);   /* v1.10.1: 4 a second, so one slow radio packet can't trip the 2 s failsafe */")

# ---------- page ----------
page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>araTrain</title>
<meta name="description" content="Bluetooth driving app for the araTrain 7.25 inch gauge locomotive controller.">
<meta name="theme-color" content="#1d4e89">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="favicon-32.png" sizes="32x32">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<style>
{css}
{open("app_src/app_shell.css").read()}
</style>
</head>
<body>
<header class="appbar">
  <button id="stop2" hidden>STOP</button>
  <button id="bt">Connect</button>
</header>
<div id="status" role="status">Demo mode: the train is simulated.</div>
<main id="main">
<section class="pane on" id="p-drive" aria-label="Drive">
  {scene}
  {alerts}
  <div class="wrap"><div class="drivegrid">
      {cab}
  </div></div>
</section>
<section class="pane" id="p-gauges" aria-label="Gauges">
  <div class="wrap side">
      {speed_box}
      {battery_box}
      <div class="box" id="tempBox">
        <h3>Temperatures</h3>
        <div class="bstats temps">
          <div id="tc1"><b id="tv1">--</b><small id="tn1">Motor</small><small class="lim" id="tl1"></small></div>
          <div id="tc2"><b id="tv2">--</b><small id="tn2">Battery</small><small class="lim" id="tl2"></small></div>
        </div>
        <p class="hint" id="tHint">Labels, alert levels, the speed cap and the Drive screen display are set in Settings.</p>
      </div>
  </div>
</section>
<section class="pane" id="p-settings" aria-label="Settings">
  <div class="wrap side">
      <div class="box" id="locoBox" hidden>
        <h3>Locomotive</h3>
        <button class="wide" id="btOff">Disconnect</button>
        <p class="hint">The app goes back to demo mode once disconnected. The train stops when the link drops.</p>
      </div>
      <div class="box menu">
        <h3>Settings</h3>
        <button class="go" id="buildGo" data-to="p-build"><span class="gt">Board build<small id="buildSum"></small></span><span aria-hidden="true">›</span></button>
        <button class="go" data-to="p-drv"><span class="gt">Driving<small>Speed limit and momentum</small></span><span aria-hidden="true">›</span></button>
        <button class="go" data-to="p-bat"><span class="gt">Battery<small>12 or 24 V, and its amp-hours</small></span><span aria-hidden="true">›</span></button>
        <button class="go" data-to="p-wheel"><span class="gt">Wheel sensor<small>Wheel diameter and magnets per turn</small></span><span aria-hidden="true">›</span></button>
        <button class="go" data-to="p-btns"><span class="gt">Drive screen buttons<small>The buttons, and Follow direction</small></span><span aria-hidden="true">›</span></button>
        <button class="go" data-to="p-lamps"><span class="gt">Lamp brightness<small>A level for each LED driver</small></span><span aria-hidden="true">›</span></button>
        <button class="go" data-to="p-snd"><span class="gt">Sound<small>Volume</small></span><span aria-hidden="true">›</span></button>
        <button class="go" data-to="p-temps"><span class="gt">Temperature probes<small>Labels, alerts and the speed cap</small></span><span aria-hidden="true">›</span></button>
        <button class="go" data-to="p-bt"><span class="gt">Bluetooth and wireless<small>Name, PIN and Wi-Fi</small></span><span aria-hidden="true">›</span></button>
        <button class="go" data-to="p-units"><span class="gt">Units<small>mph or km/h, °F or °C</small></span><span aria-hidden="true">›</span></button>
      </div>
      <div class="box">
        <h3>Sent to the train</h3>
        <pre id="log" aria-live="off"></pre>
      </div>
      <div class="box">
        <h3>App</h3>
        <button class="tog wide" id="wakeT" aria-pressed="true">Keep screen on while connected</button>
        <p class="hint" id="wakeMsg">Stops the phone going to sleep mid-run. Closing or leaving the app still stops the train: the controller needs the app's keep-alive every half second.</p>
        <button id="installBtn">Install araTrain on this phone</button>
        <p class="hint" id="installMsg"></p>
        <p class="hint">araTrain app v{APP_VERSION} · works offline once installed · open source (MIT)</p>
        <p class="hint" id="fwMsg">Main board firmware: connect to the locomotive to read it.</p>
      </div>
  </div>
</section>
<section class="pane" id="p-drv" data-sub aria-label="Driving">
  <div class="wrap side">
      <button class="back"><span aria-hidden="true">‹</span> Settings</button>
      <div class="box">
        <h3>Driving</h3>
        {ymax_html}
        {mom_html}
      </div>
  </div>
</section>
<section class="pane" id="p-bat" data-sub aria-label="Battery">
  <div class="wrap side">
      <button class="back"><span aria-hidden="true">‹</span> Settings</button>
      <div class="box">
        <h3>Battery</h3>
        <div class="unit"><span>Battery voltage</span><div class="seg" role="group" aria-label="Battery voltage"><button data-bv="12">12 V</button><button data-bv="24">24 V</button></div></div>
        <label class="sl">Battery capacity (amp-hours)<input id="battAh" type="number" min="1" max="250" step="1" value="70" inputmode="numeric"></label>
        <div class="unit"><span>Current reading</span><div class="seg" role="group" aria-label="Current reading"><button data-bi="0">Normal</button><button data-bi="1">Reversed</button></div></div>
        <p class="hint">Choose Reversed if the top bar says "regen" while the motor is driving or the lamps are on: the shunt or the INA228's sense leads are the other way round. Afterwards, press Reset after charging on the Gauges screen once the battery is full, because the gauge will have counted the wrong way. Needs main board firmware v2.3.</p>
        <p class="hint">Used for the low-battery warning, the charge gauge and the resting-voltage check. Kept on the locomotive (main board firmware v2.2 or later).</p>
        <p class="hint" id="battNote" hidden></p>
      </div>
  </div>
</section>
<section class="pane" id="p-wheel" data-sub aria-label="Wheel sensor">
  <div class="wrap side">
      <button class="back"><span aria-hidden="true">‹</span> Settings</button>
      <div class="box">
        <h3>Wheel sensor</h3>
        <label class="sl"><span id="wheelDiaLbl">Wheel diameter (inches)</span><input id="wheelDia" type="number" min="2" max="16" step="0.01" value="5" inputmode="decimal"></label>
        <label class="sl">Magnets per turn<input id="wheelMag" type="number" min="1" max="32" step="1" value="8" inputmode="numeric"></label>
        <p class="hint">The wheel on the axle with the sensor wheel, measured across its tread, and how many magnets that axle carries. Speed and distance come from these, so measure the diameter carefully: 1% out on the diameter is 1% out on speed and distance. Kept on the locomotive (main board firmware v2.7 or later).</p>
        <p class="hint" id="wheelNote" hidden></p>
      </div>
  </div>
</section>
<section class="pane" id="p-btns" data-sub aria-label="Drive screen buttons">
  <div class="wrap side">
      <button class="back"><span aria-hidden="true">‹</span> Settings</button>
      <div class="box">
        <h3>Drive screen buttons</h3>
        <p class="hint" style="margin-top:0">Each button switches one output on the board. Toggle buttons stay on until tapped again; hold buttons are on only while you press them. For an LED driver, "Flash when on" makes it flash instead of staying lit, and an "On / flash / off" button steps through those three with each tap. Flashing needs main board firmware v1.6 or later.</p>
        <div id="btnRows"></div>
        <div class="row2"><button id="addBtn">Add a button</button><button id="defBtn">Reset buttons</button></div>
      </div>
      <div class="box">
        <h3>Follow direction</h3>
        <p class="hint" style="margin-top:0">Choose a forward button and a reverse button, such as Headlights and Tail lights. With Follow direction on (on the Drive screen), either one switches both, and only the one for the direction you've selected lights up: on the locomotive, on its button and in the picture. Flip Forward / Reverse and they swap.</p>
        <label class="sl">Forward button<select id="autoF"></select></label>
        <label class="sl">Reverse button<select id="autoR"></select></label>
        <p class="hint"><span id="autoHint"></span> The buttons must be on two different LED drivers. Choosing them needs main board firmware v1.7 or later (older firmware always uses LED drivers 1 and 2); with v1.8 or later the locomotive also swaps its lamps when you flip direction at a standstill.</p>
      </div>
  </div>
</section>
<section class="pane" id="p-lamps" data-sub aria-label="Lamp brightness">
  <div class="wrap side">
      <button class="back"><span aria-hidden="true">‹</span> Settings</button>
      <div class="box">
        <h3>Lamp brightness</h3>
        <p class="hint" style="margin-top:0">Each LED driver has its own level, and its own level when the lamps are dimmed.</p>
        <div id="lampLv"></div><p class="hint" id="lampLvNote" hidden></p>
      </div>
  </div>
</section>
<section class="pane" id="p-snd" data-sub aria-label="Sound">
  <div class="wrap side">
      <button class="back"><span aria-hidden="true">‹</span> Settings</button>
      <div class="box">
        <h3>Sound</h3>
        {vol_html}
        <label class="sl">Bass <span id="bassV">0 dB</span><input id="bass" type="range" min="-12" max="12" step="1" value="0"></label>
        <p class="hint">Boosting the bass turns the other sounds down a little, so the amplifier isn't overdriven.</p>
      </div>
      <div class="box">
        <h3>Volume of each sound</h3>
        <div id="sndVols"></div>
        <p class="hint">Over 100 % boosts a quiet sound, such as the engine. If a sound crackles, turn it down.</p>
        <p class="hint" id="sndNote" hidden></p>
      </div>
  </div>
</section>
<section class="pane" id="p-temps" data-sub aria-label="Temperature probes">
  <div class="wrap side">
      <button class="back"><span aria-hidden="true">‹</span> Settings</button>
      <div class="box" id="tempSet">
        <h3>Temperature probes</h3>
        <p class="hint" style="margin-top:0" id="tNone">No probes fitted. Tick temperature probe 1 or 2 on the Board build page to set them up here.</p>
        <div class="tset" id="tRow1">
          <h4>Probe 1 <small>TEMP 1 (J7)</small></h4>
          <label class="sl">Label<input type="text" id="tName1" maxlength="12" value="Motor"></label>
          <label class="sl">Alert at <span id="tLimV1">90</span><input id="tLim1" type="range" min="20" max="120" step="5" value="90"></label>
          <label class="ck2"><input type="checkbox" id="tCap1" checked> Also cap the speed at 50% while it's hot</label>
          <label class="ck2"><input type="checkbox" id="tShow1"> Also show on the Drive screen (left)</label>
        </div>
        <div class="tset" id="tRow2">
          <h4>Probe 2 <small>TEMP 2 (J9)</small></h4>
          <label class="sl">Label<input type="text" id="tName2" maxlength="12" value="Battery"></label>
          <label class="sl">Alert at <span id="tLimV2">50</span><input id="tLim2" type="range" min="20" max="120" step="5" value="50"></label>
          <label class="ck2"><input type="checkbox" id="tCap2" checked> Also cap the speed at 50% while it's hot</label>
          <label class="ck2"><input type="checkbox" id="tShow2"> Also show on the Drive screen (right)</label>
        </div>
      </div>
  </div>
</section>
<section class="pane" id="p-bt" data-sub aria-label="Bluetooth and wireless">
  <div class="wrap side">
      <button class="back"><span aria-hidden="true">‹</span> Settings</button>
      <div class="box" id="btBox">
        <h3>Bluetooth</h3>
        <p class="hint" style="margin-top:0" id="btMsg">Connect to the locomotive to change its Bluetooth name and PIN.</p>
        <label class="sl">Name<input type="text" id="btName" maxlength="20" autocomplete="off" spellcheck="false"></label>
        <label class="ck2"><input type="checkbox" id="btUsePin"> Ask for a PIN when a phone pairs</label>
        <label class="sl" id="btPinRow">PIN, 6 digits<input type="text" id="btPin" inputmode="numeric" maxlength="6" autocomplete="off" placeholder="unchanged"></label>
        <button class="tog wide" id="btSave">Save to the locomotive</button>
        <p class="hint">The locomotive restarts to use a new name or PIN (only while it's stopped) and the app reconnects. After changing the PIN, remove the locomotive in the phone's own Bluetooth settings (Forget or Unpair) so the phone asks for the new one. Forgotten the PIN? Plug the main board into a computer by USB, open the Arduino Serial Monitor at 115200 baud and send <b>reset ble</b>.</p>
      </div>
      <div class="box" id="wfBox">
        <h3>Wi-Fi</h3>
        <p class="hint" style="margin-top:0" id="wfMsg">Connect to the locomotive to set up Wi-Fi.</p>
        <button class="tog wide" id="wfOn" aria-pressed="false">Wi-Fi off</button>
        <label class="sl">Network name (SSID)<input type="text" id="wfSsid" maxlength="32" autocomplete="off" spellcheck="false" placeholder="the Bluetooth name"></label>
        <label class="sl">Password (WPA2), 8 to 63 characters<input type="password" id="wfPass" maxlength="63" autocomplete="new-password" spellcheck="false" placeholder="unchanged"></label>
        <label class="ck2"><input type="checkbox" id="wfShow"> Show the password</label>
        <button class="tog wide" id="wfSave">Save to the locomotive</button>
        <dl class="wfAddr"><dt>Handset address</dt><dd>192.168.4.1</dd><dt>Port</dt><dd>12090</dd></dl>
        <p class="hint">With Wi-Fi on, the locomotive makes its own Wi-Fi network, and a WiThrottle handset (such as a WiTcontroller) or the Engine Driver app can drive it: join the network, and the handset finds the locomotive by itself; if it doesn't, enter the address and port above. No command station or router is needed. Whichever controller, this app or the handset, moved the throttle last is driving; each stops the train if it loses its link. Handset functions: F0 headlights, F1 bell, F2 horn, F3 engine sound, F4 dim, F5 rear lamp, F6 aux 1, F7 aux 2, F8 relay, F9 coupler, F10 follow direction (the headlight switch lights the lamp for the direction of travel). Forgotten the password? Send <b>reset wifi</b> over USB, as for the Bluetooth PIN.</p>
      </div>
  </div>
</section>
<section class="pane" id="p-units" data-sub aria-label="Units">
  <div class="wrap side">
      <button class="back"><span aria-hidden="true">‹</span> Settings</button>
      <div class="box">
        <h3>Units</h3>
        <div class="unit"><span>Speed and distance</span><div class="seg" role="group" aria-label="Speed units"><button data-u="mi">mph</button><button data-u="km">km/h</button></div></div>
        <div class="unit"><span>Temperature</span><div class="seg" role="group" aria-label="Temperature units"><button data-t="f">°F</button><button data-t="c">°C</button></div></div>
      </div>
  </div>
</section>
<section class="pane" id="p-build" data-sub aria-label="Board build">
  <div class="wrap side">
      <button class="back" id="buildBack"><span aria-hidden="true">‹</span> Settings</button>
      <div class="box">
        <h3>Main board</h3>
        <p class="hint" style="margin-top:0">Basic build, always fitted:</p>
        <ul class="basic">
          <li>SyRen 1 motor driver <small>SYREN 1 (J4)</small></li>
          <li>LED driver 1 <small>LDD-L driver on J14</small></li>
        </ul>
        <label class="ck mars"><input type="checkbox" data-mars="0"> Mars light <small>Sweeps while it is on, like a Mars light: a bright flash and a weaker one each second, never fully dark.</small></label>
        <p class="hint">Options: tick what's fitted. Outputs and readings that aren't fitted are hidden from the other screens.</p>
        <label class="ck"><input type="checkbox" data-b="ldd2"> LED driver 2 <small>LDD-L driver on J13. "Follow direction" swaps two buttons on different LED drivers with the direction of travel, so it needs at least two drivers.</small></label>
        <label class="ck mars" data-need="ldd2"><input type="checkbox" data-mars="1"> Mars light</label>
        <label class="ck"><input type="checkbox" data-b="ldd3"> LED driver 3 <small>LDD-L driver on J12</small></label>
        <label class="ck mars" data-need="ldd3"><input type="checkbox" data-mars="2"> Mars light</label>
        <label class="ck"><input type="checkbox" data-b="syren2"> SyRen 2 <small>second motor driver, SYREN 2 (J6), set to address 129. The board drives both together; this is for your records.</small></label>
        <label class="ck"><input type="checkbox" data-b="relay"> Relay <small>G5V-2, RELAY (J15)</small></label>
        <label class="ck"><input type="checkbox" data-b="temp1"> Temperature probe 1 <small>DS18B20 on TEMP 1 (J7). Its label and alert are set in Settings.</small></label>
        <label class="ck"><input type="checkbox" data-b="temp2"> Temperature probe 2 <small>DS18B20 on TEMP 2 (J9). Its label and alert are set in Settings.</small></label>
        <label class="ck"><input type="checkbox" data-b="hall"> Hall effect speed sensor <small>A3144E on WHEEL SENSOR (J10). Without it there's no speed or distance, only motor output.</small></label>
        <label class="ck"><input type="checkbox" data-b="ina"> INA228 voltage and current monitor <small>on INA228 (J8). Without it the Battery gauge and battery alerts are hidden.</small></label>
        <label class="ck"><input type="checkbox" data-b="sound"> Sound board connector <small>TO SOUND BOARD (J5), with the sound board plugged in</small></label>
      </div>
      <div class="box" id="sndBuild">
        <h3>Sound board</h3>
        <p class="hint" style="margin-top:0">Basic build, always fitted:</p>
        <ul class="basic">
          <li>DAC output <small>second Nano ESP32, microSD card and PCM5102A DAC, line out on its 3.5 mm jack</small></li>
        </ul>
        <p class="hint">Options:</p>
        <label class="ck"><input type="checkbox" data-b="ldd4"> LED driver 4 <small>LDD-L driver on the sound board's J3</small></label>
        <label class="ck mars" data-need="ldd4"><input type="checkbox" data-mars="3"> Mars light</label>
        <label class="ck"><input type="checkbox" data-b="amp"> Amplifier <small>Adafruit MAX9744, drives speakers directly. Without it, Volume sets the DAC's line level.</small></label>
      </div>
  </div>
</section>
</main>
<nav class="tabs" aria-label="Screens">
  <button data-pane="p-drive" aria-selected="true">Drive</button>
  <button data-pane="p-gauges" aria-selected="false">Gauges</button>
  <button data-pane="p-settings" aria-selected="false">Settings</button>
</nav>
<script>
{{
{js}
}}
</script>
</body>
</html>
"""

os.makedirs(OUT, exist_ok=True)
# v1.14: sound on the Drive screen is one row of icon buttons (engine, horn, bell); the coupler button is gone
_snd_old = """            <div class="grid2">
              <button class="tog" id="eng" aria-pressed="false">Engine</button>
              <button data-s="2">Horn</button>
              <button class="tog" id="bellBtn" aria-pressed="false">Bell</button>
              <button data-s="4">Coupler</button>
            </div>"""
_ico = lambda d: f'<svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{d}</svg>'
_snd_new = ("""            <div class="sndrow">
              <button class="tog" id="eng" aria-pressed="false" aria-label="Engine sound" title="Engine">"""
            + _ico('<rect x="12" y="5" width="8" height="9" rx="1"/><rect x="3" y="9" width="17" height="6" rx="1"/><path d="M6 9V6h2.5v3"/><path d="M2 15h20"/><circle cx="7" cy="18" r="1.8"/><circle cx="16" cy="18" r="1.8"/>')
            + """</button>
              <button id="hornBtn" aria-label="Horn (hold)" title="Horn: hold to sound">"""
            + _ico('<path d="M3 10v4h3l7 4V6l-7 4z"/><path d="M16 9.5a4 4 0 0 1 0 5"/><path d="M18.5 7a7.5 7.5 0 0 1 0 10"/>')
            + """</button>
              <button class="tog" id="bellBtn" aria-pressed="false" aria-label="Bell" title="Bell">"""
            + _ico('<path d="M6 16V11a6 6 0 0 1 12 0v5l1.5 2h-15z"/><path d="M10 20.5a2 2 0 0 0 4 0"/><path d="M12 3v2"/>')
            + """</button>
            </div>""")
assert page.count(_snd_old) == 1, "sound buttons"
page = page.replace(_snd_old, _snd_new)
# v1.22: no wheel calibration: speed and distance come from the wheel diameter and magnet count in Settings
_cal = re.search(r'\n\s*<details class="cal">.*?</details>', page, re.S)
assert _cal, "calibration block"
page = page[:_cal.start()] + page[_cal.end():]
_cal = re.search(r"function calMsg\(t\).*?else calMsg\('Working it out…'\)\}\);", page, re.S)
assert _cal, "calibration code"
page = page[:_cal.start()] + page[_cal.end():]
for _a, _b in ((";$('calUnitL').textContent=st.km?'(metres)':'(feet)'", ""),
               (";const v=+$('calDist').value||0;$('calDist').value=Math.round(st.km?v*0.3048:v/0.3048)", ""),
               ("if(st.calOn)st.calPulses+=st.ips*dt/(Math.PI*5/8);", ""),
               ("const was=st.calOn;st.calOn=!!(f&1);st.calBad=!!(f&2);if(was&&!st.calOn)calDone();", "")):
    assert page.count(_a) == 1, _a
    page = page.replace(_a, _b)
for _a, _b in (("$('demo').addEventListener(", "$('demo')&&$('demo').addEventListener("),
               ("$('demo').classList.toggle('on',m==='demo');", "")):
    assert page.count(_a) == 1, _a
    page = page.replace(_a, _b)
open(os.path.join(OUT, "index.html"), "w").write(page)

manifest = {
    "name": "araTrain Controller", "short_name": "araTrain", "id": "./", "start_url": "./", "scope": "./",
    "display": "standalone", "orientation": "portrait", "background_color": "#0f1216", "theme_color": "#1d4e89",
    "description": "Drive your araTrain 7.25 inch gauge locomotive over Bluetooth.",
    "categories": ["utilities"],
    "icons": [
        {"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
        {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
        {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
    # v1.19.1: lets the page ask Chrome whether araTrain is already installed on this phone
    "related_applications": [{"platform": "webapp", "url": "https://aragawn.github.io/araTrain/manifest.webmanifest"}]}
open(os.path.join(OUT, "manifest.webmanifest"), "w").write(json.dumps(manifest, indent=2) + "\n")

sw = open("app_src/sw.js").read().replace("@@VERSION@@", APP_VERSION)
open(os.path.join(OUT, "sw.js"), "w").write(sw)
subprocess.run(["python3", "app_src/make_icons.py", OUT], check=True)
shutil.copy("app_src/README.md", os.path.join(OUT, "README.md"))
print("app built", len(page))
