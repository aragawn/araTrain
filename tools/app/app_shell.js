/* ---------- app shell: screens, saved settings, screen wake lock, install, offline ---------- */
function buzz(p){try{navigator.vibrate&&navigator.vibrate(p)}catch(e){}}
const store={get(k,d){try{const v=localStorage.getItem('ara-'+k);return v===null?d:JSON.parse(v)}catch(e){return d}},
             set(k,v){try{localStorage.setItem('ara-'+k,JSON.stringify(v))}catch(e){}if(SYNC_KEYS.includes(k))touchCfg()}};
/* settings that are also kept on the locomotive (firmware v1.5+), so a new phone picks them up */
const SYNC_KEYS=['build','buttons','tnames','tlims','tcaps','tshow','tempc','ymax','mom','vol','brightL','dimL','autoleds','battV','battAh','battInv','bass','sndvol','wheelD','wheelM','mars'];
let cfgCh=null,boardInfo=null,applying=false,pushTimer=null;

/* readouts bar under the title: battery (and probe 1) on the left, speed (and probe 2) on the right */
{const g=document.createElement('div');g.id='gbar';$('status').after(g);
 g.append(document.querySelector('#scene .bat'),document.querySelector('#scene .ro'));}
/* status messages show in the strip under the rails for a few seconds (and stay while the connection is lost);
   on the other screens they show just above the tabs */
$('scene').appendChild($('status'));document.body.dataset.screen='p-drive';
/* v1.20: Connect (Stop while reconnecting) sits at the right of that strip; hidden while connected */
$('scene').appendChild($('bt'));
let stTimer=null;
setStatus=function(t){const e=$('status');e.textContent=t;e.classList.add('show');clearTimeout(stTimer);
  stTimer=setTimeout(()=>e.classList.remove('show'),5000)};
$('status').classList.remove('show');
/* screens: Drive, Gauges, Settings. STOP stays one tap away on every screen. */
const panes=document.querySelectorAll('.pane'),tabsB=document.querySelectorAll('.tabs [data-pane]');
const SUBS=[...document.querySelectorAll('.pane[data-sub]')].map(p=>p.id);     /* pages inside Settings (v1.12) */
function showPane(id){
  panes.forEach(p=>p.classList.toggle('on',p.id===id));
  const tab=SUBS.includes(id)?'p-settings':id;document.body.dataset.screen=id;
  if(id==='p-drive')$('scene').appendChild($('status'));else document.querySelector('.tabs').before($('status'));                 /* Board build is a page inside Settings */
  tabsB.forEach(b=>b.setAttribute('aria-selected',b.dataset.pane===tab));
  $('stop2').hidden=id==='p-drive';$('main').scrollTop=0;
}
tabsB.forEach(b=>b.addEventListener('click',()=>{if(onSub)history.back();showPane(b.dataset.pane)}));
/* Settings pages (Board build, Driving, Battery …): opened from the Settings menu; the phone's back button returns to it */
let onSub=false;
document.querySelectorAll('.go[data-to]').forEach(b=>b.addEventListener('click',()=>{onSub=true;history.pushState({sub:b.dataset.to},'');showPane(b.dataset.to)}));
document.querySelectorAll('.pane[data-sub] .back').forEach(b=>b.addEventListener('click',()=>history.back()));
$('p-build').querySelector('.back').id='buildBack';
addEventListener('popstate',()=>{if(onSub){onSub=false;if(SUBS.some(i=>$(i).classList.contains('on')))showPane('p-settings')}});
$('stop2').addEventListener('click',()=>$('stop').click());
$('btOff').addEventListener('click',()=>{if(st.mode==='ble')$('bt').click()});
$('stop').addEventListener('click',()=>buzz(80));

/* settings are remembered between visits and sent to the train on every connect */
[['ymax','ymax'],['mom','mom'],['vol','vol']].forEach(([id,k])=>{
  const el=$(id),v=store.get(k,null);
  if(v!==null&&v>=+el.min&&v<=+el.max){el.value=v;el.dispatchEvent(new Event('input'))}
  el.addEventListener('change',()=>store.set(k,+el.value));
});

/* keep the screen awake while connected */
let wakeOn=store.get('wake',true),wl=null;
function syncWakeBtn(){$('wakeT').setAttribute('aria-pressed',wakeOn)}
async function syncWake(){
  const want=wakeOn&&(st.mode==='ble'||st.mode==='lost')&&document.visibilityState==='visible';
  if(want&&!wl&&'wakeLock' in navigator){try{wl=await navigator.wakeLock.request('screen');wl.addEventListener('release',()=>{wl=null})}catch(e){}}
  else if(!want&&wl){try{await wl.release()}catch(e){}wl=null}
}
if(!('wakeLock' in navigator))$('wakeMsg').textContent='This browser can\'t keep the screen on, so set the phone\'s screen timeout to a few minutes before driving.';
$('wakeT').addEventListener('click',()=>{wakeOn=!wakeOn;store.set('wake',wakeOn);syncWakeBtn();syncWake()});
document.addEventListener('visibilitychange',syncWake);
syncWakeBtn();
let prevMode=st.mode;
function afterMode(m){syncWake();document.body.dataset.mode=m;
  // v1.20: no Demo button or heading. Disconnected means demo mode, starting fresh; Disconnect lives in Settings
  if(m==='demo'&&prevMode!=='demo'){st.w=0;st.vb=25.4*(window.BATT_V||24)/24;st.ah=12.5;st.cap=window.BATT_AH||70;st.soc=null;st.rested=false}
  prevMode=m;$('bt').hidden=m==='ble';$('locoBox').hidden=m!=='ble';
  if(m==='ble')setTimeout(sendLimits,50);if(m!=='ble'){cfgCh=null;boardInfo=null}renderBt()}
document.body.dataset.mode=st.mode;

/* install button. v1.19.1: always shown in the browser. Chrome only offers its own install prompt when it chooses
   (not if araTrain is already installed, or for a while after the offer was dismissed), so without one the
   button explains the menu route instead of staying hidden */
let installEvt=null;
const standalone=matchMedia('(display-mode: standalone)').matches||navigator.standalone===true;
const INSTALLED='Installed. Open araTrain from the home screen icon.';
const MANUAL=/iPhone|iPad|iPod/.test(navigator.userAgent)
  ?'On iPhone: tap Safari\'s Share button, then "Add to Home Screen".'
  :'Chrome hasn\'t offered its install prompt here. Open Chrome\'s menu (⋮) and tap "Install app" or "Add to Home screen". If neither is there, araTrain is probably installed already: look for its icon.';
if(standalone){$('installBtn').hidden=true;$('installMsg').textContent=INSTALLED}
else $('installMsg').textContent='Works in Chrome on Android. Installing gives araTrain its own icon and lets it open without signal.';
if(!standalone&&navigator.getInstalledRelatedApps)navigator.getInstalledRelatedApps().then(a=>{
  if(a&&a.length&&!installEvt)$('installMsg').textContent='araTrain is already installed on this phone. Open it from its home screen icon.'}).catch(()=>{});
addEventListener('beforeinstallprompt',e=>{e.preventDefault();installEvt=e});
$('installBtn').addEventListener('click',async()=>{
  if(!installEvt){$('installMsg').textContent=MANUAL;return}
  installEvt.prompt();await installEvt.userChoice.catch(()=>{});installEvt=null});
addEventListener('appinstalled',()=>{$('installBtn').hidden=true;$('installMsg').textContent=INSTALLED});

/* works offline: the service worker keeps a copy of the app */
if('serviceWorker' in navigator&&location.protocol!=='file:')navigator.serviceWorker.register('sw.js').catch(()=>{});
if(!navigator.bluetooth)setStatus('Demo mode. Bluetooth needs Chrome on Android; this browser can only run the demo.');

/* ---------- board build and configurable output buttons ---------- */
/* outputs: L0-L3 are LED drivers 1-4 (the user names what each one does on its button), R0 is the relay */
const OUTS=[{o:'L0',n:'LED driver 1 (J14)'},{o:'L1',n:'LED driver 2 (J13)',need:'ldd2'},{o:'L2',n:'LED driver 3 (J12)',need:'ldd3'},
            {o:'L3',n:'LED driver 4 (sound board J3)',need:['ldd4','sound']},{o:'R0',n:'Relay on / off (J15)',need:'relay'}];
const DEF_BTNS=[{n:'LED 1',o:'L0',m:'t'},{n:'LED 2',o:'L1',m:'t'},{n:'LED 3',o:'L2',m:'t'},{n:'LED 4',o:'L3',m:'t'},{n:'Relay',o:'R0',m:'t'}];
let build=Object.assign({ldd2:true,ldd3:true,syren2:false,relay:true,temp1:false,temp2:false,hall:true,ina:true,sound:true,ldd4:true,amp:true},store.get('build',{}));
window.BUILD=build;                                       /* read by the driving code (speed readout, battery alerts) */
let btns=store.get('buttons',null);if(!Array.isArray(btns))btns=DEF_BTNS.map(b=>({...b}));
const fitted=o=>{const d=OUTS.find(x=>x.o===o);return !!d&&[].concat(d.need||[]).every(k=>build[k])};   /* need: one flag or a list */
const outOn=o=>o[0]==='L'?!!st.lights[+o[1]]:!!st.relays[+o[1]];
/* v1.10: brightness and dimmed brightness for each LED driver (firmware v2.0 keeps them per driver).
   Older firmware has one pair for all, so it is sent LED driver 1's levels. Earlier app versions kept one pair: start from it. */
const lvOk=(v,d)=>Array.isArray(v)&&v.length===4&&v.every(x=>x>=5&&x<=100)?v.map(Number):Array(4).fill(d);
st.brightL=lvOk(store.get('brightL',null),store.get('bright',100));st.dimL=lvOk(store.get('dimL',null),store.get('dimPct',25));
function sendLamp(i){
  if(fwAtLeast(2))send('P'+i+'='+st.brightL[i]),send('U'+i+'='+st.dimL[i]);
  else if(i===0)send('P'+st.brightL[0]),send('U'+st.dimL[0]);
}
function sendLamps(){if(fwAtLeast(2))for(let i=0;i<4;i++)sendLamp(i);else sendLamp(0)}
let lampLvKey='';
function renderLampLv(){
  const ds=[0,1,2,3].filter(i=>fitted('L'+i));
  const name=i=>{const b=btns.find(x=>x.o==='L'+i);return (b?b.n+' · ':'')+'LED driver '+(i+1)};
  const key=ds.map(i=>name(i)).join('|');if(key===lampLvKey)return;lampLvKey=key;
  const box=$('lampLv');box.replaceChildren();
  ds.forEach(i=>{
    const w=document.createElement('div');w.className='lamplv';
    const h=document.createElement('div');h.className='lvname';h.textContent=name(i);w.appendChild(h);
    [['brightL','Brightness'],['dimL','Dimmed']].forEach(([k,t])=>{
      const l=document.createElement('label');l.className='sl';const v=document.createElement('span');v.textContent=st[k][i];
      const r=document.createElement('input');r.type='range';r.min=5;r.max=100;r.step=5;r.value=st[k][i];r.setAttribute('aria-label',name(i)+' '+t.toLowerCase());
      r.addEventListener('input',()=>{st[k][i]=+r.value;v.textContent=r.value;draw()});
      r.addEventListener('change',()=>{store.set(k,st[k]);sendLamp(i)});
      l.append(t+' ',v,'%',r);w.appendChild(l);
    });
    box.appendChild(w);
  });
  renderLampNote();
}
/* v1.18: one direction button. Each press swaps Forward and Reverse; it is blue going forward, amber in reverse.
   The base page's own click handler (always forward) is dropped by replacing the button with a copy. */
{const old=$('fwd'),fb=old.cloneNode(true);old.replaceWith(fb);
  const baseSetDir=setDir;
  const look=d=>{fb.textContent=d<0?'Reverse':'Forward';fb.classList.toggle('isrev',d<0);
    fb.setAttribute('aria-label','Direction: '+(d<0?'reverse. Press for forward':'forward. Press for reverse'))};
  setDir=function(d){baseSetDir(d);look(d)};
  fb.addEventListener('click',()=>setDir(st.dir<0?1:-1));
  /* v1.22.1: only the button's look at start-up. Calling setDir here drew the screen before the temperature
     code below had loaded, which stopped the rest of the app's setup when a temperature probe was fitted */
  look(st.dir<0?-1:1);}

/* v1.17: the sound board's version comes in the board's info (main firmware v2.6). That info is read on
   connect; when the sound board comes or goes later (status flag 4), read it again. */
{let sndWas=null;
  setInterval(async()=>{
    if(st.mode!=='ble'||!cfgCh||!boardInfo||!fwAtLeast(2.6)){sndWas=null;return}
    const has=!(st.w&4);
    if(sndWas!==null&&has!==sndWas){
      try{const v=await cfgCh.readValue();const j=JSON.parse(new TextDecoder().decode(v));boardInfo.s=j.s;renderFw()}catch(_){}
    }
    sndWas=has;
  },1500);}

/* v1.16: bass and a volume for each sound (main board firmware v2.5 keeps them and passes them to the sound board,
   sound firmware v0.14 applies them). w<clip>=<0..100>, b<-12..12> */
const SND_LIST=[[1,'Engine'],[6,'Engine start'],[7,'Engine stop'],[2,'Horn'],[3,'Bell'],[5,'Brakes'],[8,'Brake release']];
let sndBass=Math.max(-12,Math.min(12,Math.round(+store.get('bass',0))||0));
let sndVol=(()=>{const v=store.get('sndvol',null);return Array.isArray(v)&&v.length===9?v.map(x=>Math.max(0,Math.min(200,+x||0))):[0,100,100,100,100,100,100,100,100]})();
const dbTxt=v=>(v>0?'+':'')+v+' dB';
function sendSnd(){if(st.mode!=='ble'||!fwAtLeast(2.5))return;send('b'+sndBass);SND_LIST.forEach(([c])=>send('w'+c+'='+sndVol[c]))}
function renderSndNote(){const n=$('sndNote'),ble=st.mode==='ble',old=ble&&!fwAtLeast(2.5),mid=ble&&!old&&!fwAtLeast(2.6);n.hidden=!(old||mid);
  n.textContent=old?'Bass and these volumes need main board firmware v2.5 and sound board firmware v0.14.':
    mid?'Over 100 % needs main board firmware v2.6 and sound board firmware v0.18; older firmware stops at 100 %.':''}
function syncSndUi(){$('bass').value=sndBass;$('bassV').textContent=dbTxt(sndBass);
  SND_LIST.forEach(([c])=>{const r=$('sv'+c);if(r){r.value=sndVol[c];$('svv'+c).textContent=sndVol[c]}});renderSndNote()}
{const box=$('sndVols');
  SND_LIST.forEach(([c,t])=>{const l=document.createElement('label');l.className='sl';const v=document.createElement('span');v.id='svv'+c;
    const r=document.createElement('input');r.type='range';r.min=0;r.max=200;r.step=5;r.id='sv'+c;   // v1.17: up to 200 %r.setAttribute('aria-label',t+' volume');
    r.addEventListener('input',()=>{sndVol[c]=+r.value;v.textContent=r.value});
    r.addEventListener('change',()=>{store.set('sndvol',sndVol);if(st.mode==='ble'&&fwAtLeast(2.5))send('w'+c+'='+sndVol[c])});
    l.append(t+' ',v,'%',r);box.appendChild(l)});
  $('bass').addEventListener('input',()=>{sndBass=+$('bass').value;$('bassV').textContent=dbTxt(sndBass)});
  $('bass').addEventListener('change',()=>{store.set('bass',sndBass);if(st.mode==='ble'&&fwAtLeast(2.5))send('b'+sndBass)});
  syncSndUi();}

/* v1.19: the sensed wheel's diameter (kept in inches) and magnets per turn. Main board firmware v2.7: d<1/100 in>, m<n> */
let wheelD=(()=>{const v=+store.get('wheelD',5);return v>=2&&v<=16?v:5})();
let wheelM=(()=>{const v=Math.round(+store.get('wheelM',8));return v>=1&&v<=32?v:8})();
const wheelMm=()=>!!st.km;
function sendWheel(){if(st.mode!=='ble'||!fwAtLeast(2.7))return;send('d'+Math.round(wheelD*100));send('m'+wheelM)}
function renderWheelNote(){const n=$('wheelNote'),old=st.mode==='ble'&&!fwAtLeast(2.7);n.hidden=!old;
  n.textContent=old?'These need main board firmware v2.7; older firmware uses a 5-inch wheel and 8 magnets.':''}
function syncWheelUi(){window.WHEEL_D=wheelD;window.WHEEL_M=wheelM;
  const i=$('wheelDia'),mm=wheelMm();
  $('wheelDiaLbl').textContent='Wheel diameter ('+(mm?'mm':'inches')+')';
  i.min=mm?50:2;i.max=mm?400:16;i.step=mm?0.5:0.01;
  if(document.activeElement!==i)i.value=mm?Math.round(wheelD*25.4*2)/2:wheelD;
  if(document.activeElement!==$('wheelMag'))$('wheelMag').value=wheelM;renderWheelNote()}
$('wheelDia').addEventListener('change',()=>{const v=parseFloat($('wheelDia').value);if(!(v>0)){syncWheelUi();return}
  const inch=wheelMm()?v/25.4:v;wheelD=Math.min(16,Math.max(2,Math.round(inch*100)/100));store.set('wheelD',wheelD);syncWheelUi();sendWheel()});
$('wheelMag').addEventListener('change',()=>{const v=Math.round(+$('wheelMag').value);if(!(v>=1)){syncWheelUi();return}
  wheelM=Math.min(32,v);store.set('wheelM',wheelM);syncWheelUi();sendWheel()});
document.addEventListener('click',e=>{if(e.target.closest('[data-to="p-wheel"]'))syncWheelUi()});
syncWheelUi();

/* v1.11: the battery, 12 or 24 V and its amp-hours, kept on the board (firmware v2.2) */
let battV=store.get('battV',24)===12?12:24,battAh=Math.round(+store.get('battAh',70))||70,battInv=!!store.get('battInv',false);
window.BATT_V=battV;window.BATT_AH=battAh;
function syncBattUi(){document.querySelectorAll('[data-bv]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.bv===battV));
  document.querySelectorAll('[data-bi]').forEach(b=>b.setAttribute('aria-pressed',(b.dataset.bi==='1')===battInv));
  $('battAh').value=battAh;window.BATT_V=battV;window.BATT_AH=battAh;renderBattNote()}
function sendBatt(){if(fwAtLeast(2.2)){send('v'+battV);send('h'+battAh)}if(fwAtLeast(2.3))send('r'+(battInv?1:0))}
function renderBattNote(){
  const n=$('battNote'),old=st.mode==='ble'&&!fwAtLeast(2.2);
  n.hidden=!old;n.textContent=old?'This main board firmware is fixed at 24 V and 70 Ah. Update it to v2.2 to use these settings.':'';
}
document.querySelectorAll('[data-bi]').forEach(b=>b.addEventListener('click',()=>{const v=b.dataset.bi==='1';if(v===battInv)return;
  battInv=v;store.set('battInv',battInv);syncBattUi();sendBatt()}));
document.querySelectorAll('[data-bv]').forEach(b=>b.addEventListener('click',()=>{const v=+b.dataset.bv;if(v===battV)return;
  if(st.mode==='demo'&&st.vb!=null)st.vb=st.vb*v/battV;
  battV=v;store.set('battV',battV);syncBattUi();sendBatt();draw()}));
$('battAh').addEventListener('change',e=>{const v=Math.round(+e.target.value);
  if(!(v>=1&&v<=250)){e.target.value=battAh;return}
  battAh=v;e.target.value=v;window.BATT_AH=v;store.set('battAh',v);if(st.mode==='demo')st.cap=v;sendBatt();draw()});
syncBattUi();
function renderLampNote(){
  const n=$('lampLvNote'),old=st.mode==='ble'&&!fwAtLeast(2);
  n.hidden=!old;n.textContent=old?'This main board firmware has one brightness for every lamp, so it uses LED driver 1\'s levels. Update it to v2.0 for a level per lamp.':'';
}
/* Follow direction is bound to two buttons, chosen in Settings: a forward button and a reverse button.
   Their LED drivers (af, ar) are what the board is told (A1fr, firmware v1.7+; older firmware always uses 1 and 2).
   With it on, either button switches the pair, and the button for the selected direction shows lit, as does its
   lamp in the picture; flipping Forward / Reverse swaps them. */
{const a=store.get('autoleds',[0,1]);st.af=a[0];st.ar=a[1];}
const isPair=o=>st.auto&&(o==='L'+st.af||o==='L'+st.ar);
const pairLit=o=>!!st.lights[st.af]&&(o==='L'+st.af?st.dir>0:st.dir<0);           /* which of the pair is lit now */
const dirBtn=i=>btns.find(b=>b.o==='L'+i&&fitted(b.o));                            /* the button bound to a driver */
/* throttle command; at a standstill the sign is sent too (T+0 / T-0) so firmware v1.8+ knows the direction for the lamps */
function tCmd(){return 'T'+(st.thr===0?(st.dir<0?'-':'+'):'')+st.dir*st.thr}
const fwAtLeast=v=>{const f=boardInfo&&parseFloat(boardInfo.fw);return !!f&&f>=v};
function sendAuto(){send('A'+(st.auto?1:0)+(fwAtLeast(1.7)?''+st.af+st.ar:''))}
setAuto=function(on){st.auto=on;$('auto').setAttribute('aria-pressed',on);sendAuto();renderDrive()};   /* redraw: the pair joins into one button */
/* flashing (firmware v1.6+): the board flashes an LED driver that is on while its flash flag is set */
st.flash=[false,false,false,false];
function setFlash(o,f){const i=+o[1];if(o[0]!=='L'||st.flash[i]===!!f)return;st.flash[i]=!!f;send('F'+i+(f?1:0))}
/* the Follow direction pair: both drivers flash together, the forward driver's L command switches both */
function pairFlash(f){setFlash('L'+st.af,f);setFlash('L'+st.ar,f)}
function pairSet(on){setOut('L'+st.af,on)}
/* Mars light (firmware v3.0+, sound firmware v0.20+ for LED driver 4): set per LED driver under Board build */
let marsL=(()=>{const v=store.get('mars',null);return Array.isArray(v)&&v.length===4?v.map(x=>!!x):[false,false,false,false]})();
function sendMars(){if(st.mode!=='ble'||!fwAtLeast(3))return;for(let i=0;i<4;i++)send('e'+i+(marsL[i]?1:0))}
function syncMarsUi(){document.querySelectorAll('[data-mars]').forEach(cb=>cb.checked=marsL[+cb.dataset.mars]);
  document.querySelectorAll('label.mars[data-need]').forEach(l=>l.hidden=!build[l.dataset.need]||(l.dataset.need==='ldd4'&&!build.sound))}
document.querySelectorAll('[data-mars]').forEach(cb=>cb.addEventListener('change',()=>{const i=+cb.dataset.mars;marsL[i]=cb.checked;
  store.set('mars',marsL);if(st.mode==='ble'&&fwAtLeast(3))send('e'+i+(cb.checked?1:0))}));
function sendFlash(){for(let i=0;i<4;i++)send('F'+i+(st.flash[i]?1:0))}
function setOut(o,on){
  const i=+o[1];
  if(o[0]==='L'){
    st.lights[i]=on;send('L'+i+(on?1:0));draw();
  }else{st.relays[i]=on;st.relayAt=Date.now();send('J'+(i+1)+(on?1:0))}
  syncOutputs();
}
function syncOutputs(){
  document.querySelectorAll('#outBtns [data-o]').forEach(b=>{const o=b.dataset.o,hold=b.dataset.m==='h'?' (hold)':'';
    if(b.dataset.pair){             /* Follow direction: one button switches the pair; it shows on or off, whichever end is lit */
      const lit=!!st.lights[st.af],fl=lit&&st.flash[st.af];
      b.setAttribute('aria-pressed',lit);b.classList.toggle('flashing',!!fl);
      b.textContent='Following direction · '+(fl?'flashing':lit?'on':'off')+hold;return}
    const lit=outOn(o),fl=o[0]==='L'&&lit&&st.flash[+o[1]];
    b.setAttribute('aria-pressed',lit);b.classList.toggle('flashing',!!fl);
    b.textContent=b.dataset.n+(fl?' · flashing':'')+hold});
}
function renderDrive(){
  renderLampLv();
  /* Follow direction needs its forward and reverse buttons (on fitted LED drivers); without them it goes off and is hidden */
  const autoOk=st.af!==st.ar&&!!dirBtn(st.af)&&!!dirBtn(st.ar);
  if(!autoOk&&st.auto){setAuto(false);return}          /* setAuto draws the buttons again */
  $('auto').hidden=!autoOk;$('fwd').classList.toggle('wide',!autoOk);   /* v1.18: the direction button takes the row when Follow direction is hidden */
  const box=$('outBtns'),dimB=$('dimBtn');box.replaceChildren();
  /* while following direction, the forward and reverse buttons become one wide button at the top */
  const fb=st.auto?dirBtn(st.af):null,rb=st.auto?dirBtn(st.ar):null;
  const rest=btns.filter(b=>fitted(b.o)&&b!==fb&&b!==rb),list=fb?[fb,...rest]:rest;
  list.forEach((c,k)=>{
    const b=document.createElement('button');b.className='tog';b.dataset.o=c.o;b.dataset.m=c.m;b.dataset.n=c.n||'Button';
    if(c===fb){b.dataset.pair='1';b.classList.add('follow')}
    const wide=c===fb||(rest.length%2&&c===rest[rest.length-1]);
    /* v1.21: an 8-column grid. Dim takes the right quarter of the first row, and of the second row too when
       there is one; buttons beside it are narrower (3 or 6 columns), the rows below use the full width (4 or 8) */
    const row=fb?(c===fb?0:1+Math.floor(rest.indexOf(c)/2)):Math.floor(rest.indexOf(c)/2);
    b.style.gridColumn='span '+(row<2?(wide?6:3):(wide?8:4));
    if(c.m==='h'){
      const on=()=>{if(isPair(c.o)){if(!st.lights[st.af]){pairFlash(c.f);pairSet(true)}}else if(!outOn(c.o)){setFlash(c.o,c.f);setOut(c.o,true)}},
        off=()=>{if(isPair(c.o)){if(st.lights[st.af])pairSet(false)}else if(outOn(c.o))setOut(c.o,false)};
      b.addEventListener('pointerdown',e=>{e.preventDefault();try{b.setPointerCapture(e.pointerId)}catch(_){}on()});
      ['pointerup','pointercancel','lostpointercapture'].forEach(ev=>b.addEventListener(ev,off));
      b.addEventListener('keydown',e=>{if((e.key===' '||e.key==='Enter')&&!e.repeat){e.preventDefault();on()}});
      b.addEventListener('keyup',e=>{if(e.key===' '||e.key==='Enter')off()});
      b.addEventListener('contextmenu',e=>e.preventDefault());
    }else if(c.m==='c'&&c.o[0]==='L')b.addEventListener('click',()=>{   /* on, then flashing, then off */
      if(isPair(c.o)){const on=st.lights[st.af];
        if(!on){pairFlash(false);pairSet(true)}else if(!st.flash[st.af]){pairFlash(true);syncOutputs()}else pairSet(false);return}
      const lit=outOn(c.o);
      if(!lit){setFlash(c.o,false);setOut(c.o,true)}else if(!st.flash[+c.o[1]]){setFlash(c.o,true);syncOutputs()}else setOut(c.o,false);
    });
    else b.addEventListener('click',()=>{
      if(isPair(c.o)){const turnOn=!st.lights[st.af];if(turnOn)pairFlash(c.f);pairSet(turnOn);return}
      const turnOn=!outOn(c.o);if(turnOn)setFlash(c.o,c.f);setOut(c.o,turnOn)});
    box.appendChild(b);
  });
  const rows=(fb?1:0)+Math.ceil(rest.length/2);
  dimB.style.gridColumn=rows?'7 / 9':'1 / -1';dimB.style.gridRow=rows?'1 / span '+Math.min(2,rows):'';box.prepend(dimB);
  if(!list.length){const p=document.createElement('p');p.className='hint';p.style.gridColumn='1 / -1';p.textContent='No output buttons. Add some in Settings.';box.appendChild(p)}
  $('soundSec').hidden=!build.sound;$('volRow').hidden=!build.sound;
  $('volNote').textContent=build.amp?'':' (line level)';
  syncOutputs();
}
/* readings that need optional parts: speed and distance (Hall sensor), Battery (INA228) */
function renderGauges(){
  const h=!build.hall;
  [$('gSpd').closest('.soc'),$('gTrip').parentElement,$('gTot').parentElement,$('gTripReset')]
    .forEach(e=>e.style.display=h?'none':'');             /* style, not hidden: these have their own display rules */
  $('gSpd').closest('.box').querySelector('h3').textContent=h?'Motor':'Speed and distance';
  $('bSoc').closest('.box').hidden=!build.ina;
  document.querySelector('#gbar .bat').classList.toggle('noina',!build.ina);
  document.querySelector('#gbar .ro').classList.toggle('nohall',!build.hall);
  $('sndBuild').hidden=!build.sound;
  const main=[['ldd2','LED driver 2'],['ldd3','LED driver 3'],['syren2','SyRen 2'],['relay','relay'],['temp1','temp probe 1'],['temp2','temp probe 2'],
              ['hall','speed sensor'],['ina','battery monitor'],['sound','sound board']].filter(([k])=>build[k]).map(([,n])=>n);
  const snd=[['ldd4','LED driver 4'],['amp','amplifier']].filter(([k])=>build[k]).map(([,n])=>n);
  $('buildSum').textContent='Main board: SyRen 1, LED driver 1'+(main.length?', '+main.join(', '):'')+'.'+
    (build.sound?' Sound board: DAC output'+(snd.length?', '+snd.join(', '):'')+'.':'');
}
function renderRows(){
  const rows=$('btnRows');rows.replaceChildren();
  btns.forEach((c,k)=>{
    const r=document.createElement('div');r.className='brow';
    const name=document.createElement('input');name.type='text';name.maxLength=14;name.value=c.n;name.setAttribute('aria-label','Button name');
    const out=document.createElement('select');out.setAttribute('aria-label','Board output');
    OUTS.forEach(d=>{if(fitted(d.o)||d.o===c.o){const op=document.createElement('option');op.value=d.o;op.textContent=d.n+(fitted(d.o)?'':' · not fitted');op.selected=d.o===c.o;out.appendChild(op)}});
    const mode=document.createElement('select');mode.setAttribute('aria-label','Button type');
    [['t','Toggle'],['h','Hold'],['c','On / flash / off']].forEach(([v,tx])=>{const op=document.createElement('option');op.value=v;op.textContent=tx;op.selected=c.m===v;mode.appendChild(op)});
    const fl=document.createElement('label');fl.className='ck2 bflash';
    const flc=document.createElement('input');flc.type='checkbox';flc.checked=!!c.f;fl.append(flc,document.createTextNode(' Flash when on'));
    fl.hidden=c.o[0]!=='L'||c.m==='c';                     /* LED drivers only (a relay isn't meant to chatter); a cycling button flashes on its second press */
    flc.addEventListener('change',()=>{c.f=flc.checked;saveBtns(false);if(outOn(c.o)){setFlash(c.o,c.f);syncOutputs()}});
    const del=document.createElement('button');del.textContent='✕';del.setAttribute('aria-label','Remove button '+c.n);del.className='del';
    name.addEventListener('input',()=>{c.n=name.value.trim()||'Button';saveBtns(false)});
    out.addEventListener('change',()=>{const was=c.o;c.o=out.value;if(outOn(was)&&!btns.some(x=>x!==c&&x.o===was))setOut(was,false);saveBtns(true)});
    mode.addEventListener('change',()=>{c.m=mode.value;if(c.m==='h'&&outOn(c.o))setOut(c.o,false);saveBtns(true)});
    del.addEventListener('click',()=>{btns.splice(k,1);saveBtns(true)});
    r.append(name,mode,del,out,fl);rows.appendChild(r);
  });
  $('addBtn').disabled=btns.length>=8;
}
function saveBtns(rows){store.set('buttons',btns);renderDrive();if(rows)renderRows();if(typeof renderAutoSel==='function')renderAutoSel()}
$('addBtn').addEventListener('click',()=>{const o=(OUTS.find(d=>fitted(d.o))||OUTS[0]).o;btns.push({n:'Button '+(btns.length+1),o,m:'t'});saveBtns(true)});
let defTimer=null;
$('defBtn').addEventListener('click',()=>{const b=$('defBtn');
  if(!b.classList.contains('arm')){b.classList.add('arm');b.textContent='Tap again';defTimer=setTimeout(()=>{b.classList.remove('arm');b.textContent='Reset buttons'},3000);return}
  clearTimeout(defTimer);b.classList.remove('arm');b.textContent='Reset buttons';btns=DEF_BTNS.map(x=>({...x}));saveBtns(true)});
document.querySelectorAll('[data-b]').forEach(cb=>{cb.checked=!!build[cb.dataset.b];cb.addEventListener('change',()=>{
  build[cb.dataset.b]=cb.checked;store.set('build',build);
  if(!cb.checked)OUTS.filter(d=>[].concat(d.need||[]).includes(cb.dataset.b)).forEach(d=>{if(outOn(d.o))setOut(d.o,false)});   /* switch off what's no longer fitted */
  renderDrive();renderRows();renderGauges();lastAlerts=null;draw();renderTemps();if(/^temp/.test(cb.dataset.b))sendLimits();
  if(cb.dataset.b==='syren2')send('I'+(cb.checked?1:0));syncMarsUi()})});
syncMarsUi();
renderDrive();renderRows();renderGauges();

/* ---------- temperature probes: optional, set up under Settings > Board build ---------- */
/* Each ticked probe has a label, an alert level (deg C) and a choice of capping the speed. With the cap on, the board
   enforces it (H<i><deg>) and flags the probe; with it off, the board is told 0 (no cap) and the app alerts by itself. */
st.temp=[null,null];st.tlim=[0,0];
let tNames=store.get('tnames',['Motor','Battery']),tLims=store.get('tlims',[90,50]),tCaps=store.get('tcaps',[true,true]),tShows=store.get('tshow',[false,false]),demoT=[24,21];
/* Drive screen readouts: probe 1 on the left under the battery, probe 2 on the right under the speed */
[['dT1','.bat'],['dT2','.ro']].forEach(([id,sel])=>{const d=document.createElement('div');d.id=id;d.className='tdrv';d.hidden=true;
  d.innerHTML='<small></small> <b></b>';document.querySelector('#gbar '+sel).appendChild(d)});
/* v1.12.1: battery current under the voltage in the top bar: "draw" when taken from the battery, "regen" when braking puts it back */
{const d=document.createElement('div');d.id='ampTop';d.className='ampTop';d.hidden=true;
  const bat=document.querySelector('#gbar .bat');bat.insertBefore(d,$('dT1'));}
setInterval(()=>{const e=$('ampTop'),a=st.amps,ok=build.ina&&a!=null&&isFinite(a);
  e.hidden=!ok;if(ok){const r=Math.round(a*10)/10;e.textContent=Math.abs(r).toFixed(1)+' A '+(r<0?'regen':'draw')}},250);
function tName(i){return (tNames[i]||'').trim()||('Probe '+(i+1))}
function onTemp(d){
  const a=d.getInt16(1,true),b=d.getInt16(3,true),f=d.getUint8(7);
  st.temp=[a===0x7FFF||!(f&1)?null:a/10,b===0x7FFF||!(f&2)?null:b/10];st.tlim=[d.getUint8(5),d.getUint8(6)];
}
const tNow=i=>st.mode==='demo'?demoT[i]:st.temp[i];
/* temperature units are set on their own in Settings > Units (first time: same as the speed units) */
let tempC=store.get('tempc',st.km);
const tFmt=c=>c==null?'--':(tempC?c.toFixed(1)+'°C':(c*9/5+32).toFixed(0)+'°F');
const limFmt=c=>tempC?c+'°C':Math.round(c*9/5+32)+'°F';
let tHotApp=[false,false];
function tempAlerts(w){
  [0,1].forEach(i=>{
    if(!build['temp'+(i+1)])return;
    const t=tNow(i);                                  /* app-side alert with 3 degrees of hysteresis, as on the board */
    if(t==null)tHotApp[i]=false;else if(t>=tLims[i])tHotApp[i]=true;else if(t<tLims[i]-3)tHotApp[i]=false;
    if(tCaps[i]&&(st.mode==='demo'?tHotApp[i]:(st.w&(64<<i))))w.push(['red',tName(i)+' hot: speed limited']);
    else if(tHotApp[i])w.push(['amb',tName(i)+' hot ('+tFmt(t)+')']);
  });
}
function sendLimits(){[0,1].forEach(i=>send('H'+(i+1)+(build['temp'+(i+1)]&&tCaps[i]?tLims[i]:0)))}
function renderTemps(){
  const on=[build.temp1,build.temp2];
  $('tempBox').hidden=!(on[0]||on[1]);$('tNone').hidden=on[0]||on[1];
  [0,1].forEach(i=>{
    const n=i+1,t=tNow(i);$('tc'+n).hidden=!on[i];$('tRow'+n).hidden=!on[i];
    $('tv'+n).textContent=tFmt(t);$('tn'+n).textContent=tName(i)+(st.mode==='ble'&&st.temp[i]==null?' · no probe':'');
    $('tl'+n).textContent='alert at '+limFmt(tLims[i])+(tCaps[i]?' · caps speed':'');
    $('tv'+n).classList.toggle('hot',t!=null&&t>=tLims[i]);
    $('tLimV'+n).textContent=limFmt(tLims[i]);
    const d=$('dT'+n);d.hidden=!(on[i]&&tShows[i]);
    d.querySelector('small').textContent=tName(i);d.querySelector('b').textContent=tFmt(t);d.classList.toggle('hot',t!=null&&t>=tLims[i]);
  });
}
[0,1].forEach(i=>{const n=i+1,nm=$('tName'+n),lim=$('tLim'+n),cap=$('tCap'+n),shw=$('tShow'+n);
  nm.value=tNames[i];lim.value=tLims[i];cap.checked=tCaps[i];shw.checked=tShows[i];
  shw.addEventListener('change',()=>{tShows[i]=shw.checked;store.set('tshow',tShows);renderTemps()});
  nm.addEventListener('input',()=>{tNames[i]=nm.value;store.set('tnames',tNames);renderTemps();lastAlerts=null});
  lim.addEventListener('input',()=>{tLims[i]=+lim.value;renderTemps();lastAlerts=null});
  lim.addEventListener('change',()=>{store.set('tlims',tLims);sendLimits()});
  cap.addEventListener('change',()=>{tCaps[i]=cap.checked;store.set('tcaps',tCaps);sendLimits();renderTemps();lastAlerts=null});
});
/* demo: the motor warms with load and cools when idle; the battery stays near room temperature */
setInterval(()=>{if(st.mode!=='demo')return;
  const load=Math.abs(st.cur)/100;demoT[0]+=((24+70*load*load)-demoT[0])*0.02;demoT[1]+=((21+4*load)-demoT[1])*0.005;
},1000);
setInterval(()=>{renderTemps();lastAlerts=null},1000);
renderTemps();

/* ---------- Settings > Units ---------- */
function syncUnits(){
  document.querySelectorAll('[data-u]').forEach(b=>b.setAttribute('aria-pressed',(b.dataset.u==='km')===!!st.km));
  document.querySelectorAll('[data-t]').forEach(b=>b.setAttribute('aria-pressed',(b.dataset.t==='c')===!!tempC));
}
document.querySelectorAll('[data-u]').forEach(b=>b.addEventListener('click',()=>{if((b.dataset.u==='km')!==!!st.km)$('gUnits').click();syncUnits()}));
document.querySelectorAll('[data-t]').forEach(b=>b.addEventListener('click',()=>{tempC=b.dataset.t==='c';store.set('tempc',tempC);syncUnits();renderTemps();lastAlerts=null}));
$('gUnits').addEventListener('click',()=>setTimeout(syncUnits));   /* the Gauges button changes the speed units too */
syncUnits();

/* ---------- settings kept on the locomotive (firmware v1.5+) ---------- */
/* The board stores the app's settings as JSON on its CONFIG characteristic. Each change stamps a revision (the time it
   was made); on connect the newer copy wins: the board's is applied here, or this phone's is written to the board. */
const CFG='6e7a0004-5c2b-4f1a-9d3e-0b7a1c2d3e4f';
const BUILD_KEYS=['ldd2','ldd3','syren2','relay','temp1','temp2','hall','ina','sound','ldd4','amp'];
function touchCfg(){
  if(applying)return;
  try{localStorage.setItem('ara-cfgrev',String(Date.now()))}catch(e){}
  clearTimeout(pushTimer);pushTimer=setTimeout(()=>{if(cfgCh)pushCfg().catch(e=>log('! settings: '+e.message))},1500);
}
const cfgRev=()=>{try{return +localStorage.getItem('ara-cfgrev')||0}catch(e){return 0}};
function cfgObj(){
  return {r:cfgRev()||1,b:BUILD_KEYS.map(k=>build[k]?1:0).join(''),bt:btns.map(b=>b.f?[b.n,b.o,b.m,1]:[b.n,b.o,b.m]),
          tn:tNames,tl:tLims,tc:tCaps.map(x=>x?1:0),ts:tShows.map(x=>x?1:0),k:st.km?1:0,c:tempC?1:0,
          a:[st.af,st.ar],y:+$('ymax').value,m:+$('mom').value,v:+$('vol').value,p:st.brightL,u:st.dimL,bv:battV,ba:battAh,bi:battInv?1:0,bs:sndBass,sv:sndVol.slice(1),wd:wheelD,wm:wheelM,mk:marsL.map(x=>x?1:0)};
}
async function pushCfg(){
  if(!cfgCh)return;
  const data=new TextEncoder().encode(JSON.stringify(cfgObj()));
  if(data.length>440){log('! settings too long to keep on the locomotive');return}
  await (cfgCh.writeValueWithResponse?cfgCh.writeValueWithResponse(data):cfgCh.writeValue(data));
  log('settings saved on the locomotive');
}
function setSlider(id,v){const el=$(id);if(v==null||v<+el.min||v>+el.max)return;el.value=v;el.dispatchEvent(new Event('input'));el.dispatchEvent(new Event('change'))}
function applyCfg(c){
  applying=true;
  try{
    if(typeof c.b==='string')BUILD_KEYS.forEach((k,i)=>{if(i<c.b.length)build[k]=c.b[i]==='1'});
    store.set('build',build);document.querySelectorAll('[data-b]').forEach(cb=>cb.checked=!!build[cb.dataset.b]);syncMarsUi();
    if(Array.isArray(c.bt)){btns=c.bt.filter(a=>Array.isArray(a)&&a.length>=3).map(([n,o,m,f])=>({n:String(n),o:String(o),m:m==='h'||m==='c'?m:'t',f:!!f}));store.set('buttons',btns)}
    if(Array.isArray(c.tn)&&c.tn.length===2){tNames=c.tn.map(String);store.set('tnames',tNames)}
    if(Array.isArray(c.tl)&&c.tl.length===2){tLims=c.tl.map(Number);store.set('tlims',tLims)}
    if(Array.isArray(c.tc)&&c.tc.length===2){tCaps=c.tc.map(Boolean);store.set('tcaps',tCaps)}
    if(Array.isArray(c.ts)&&c.ts.length===2){tShows=c.ts.map(Boolean);store.set('tshow',tShows)}
    [0,1].forEach(i=>{const n=i+1;$('tName'+n).value=tNames[i];$('tLim'+n).value=tLims[i];$('tCap'+n).checked=tCaps[i];$('tShow'+n).checked=tShows[i]});
    if(c.k!=null&&!!c.k!==!!st.km)$('gUnits').click();
    if(c.c!=null){tempC=!!c.c;store.set('tempc',tempC)}
    if(Array.isArray(c.a)&&c.a.length===2&&c.a[0]!==c.a[1]){st.af=+c.a[0];st.ar=+c.a[1];store.set('autoleds',[st.af,st.ar]);renderAutoSel()}
    setSlider('ymax',c.y);setSlider('mom',c.m);setSlider('vol',c.v);
    /* lamp levels: a list per driver (app v1.10), or one number for all (earlier versions) */
    [['p','brightL'],['u','dimL']].forEach(([ck,k])=>{const v=c[ck];if(v==null)return;
      st[k]=Array.isArray(v)?lvOk(v,st[k][0]):(v>=5&&v<=100?Array(4).fill(+v):st[k]);store.set(k,st[k])});
    lampLvKey='';if(st.mode==='ble')sendLamps();
    if(c.bv===12||c.bv===24){battV=c.bv;store.set('battV',battV)}
    if(c.ba>=1&&c.ba<=250){battAh=Math.round(c.ba);store.set('battAh',battAh)}
    if(c.bi!=null){battInv=!!c.bi;store.set('battInv',battInv)}
    if(c.bs>=-12&&c.bs<=12){sndBass=Math.round(c.bs);store.set('bass',sndBass)}
    if(c.wd>=2&&c.wd<=16){wheelD=Math.round(c.wd*100)/100;store.set('wheelD',wheelD)}
    if(c.wm>=1&&c.wm<=32){wheelM=Math.round(c.wm);store.set('wheelM',wheelM)}
    syncWheelUi();if(st.mode==='ble')sendWheel();
    if(Array.isArray(c.mk)&&c.mk.length===4){marsL=c.mk.map(x=>!!x);store.set('mars',marsL)}
    syncMarsUi();if(st.mode==='ble')sendMars();
    if(Array.isArray(c.sv)&&c.sv.length===8){sndVol=[0,...c.sv.map(v=>Math.max(0,Math.min(200,Math.round(+v)||0)))];store.set('sndvol',sndVol)}
    syncSndUi();if(st.mode==='ble')sendSnd();
    syncBattUi();
    try{localStorage.setItem('ara-cfgrev',String(c.r||1))}catch(e){}
  }finally{applying=false}
  renderDrive();renderRows();renderGauges();renderTemps();syncUnits();lastAlerts=null;draw();
  log('settings loaded from the locomotive');
}
async function syncCfg(){
  const v=await cfgCh.readValue();
  boardInfo=JSON.parse(new TextDecoder().decode(v));
  const bc=boardInfo.c&&typeof boardInfo.c==='object'?boardInfo.c:null,local=cfgRev();
  if(bc&&(bc.r||0)>local)applyCfg(bc);
  else if(!bc||(bc.r||0)<local)await pushCfg();
}
$('gUnits').addEventListener('click',()=>touchCfg());

/* ---------- Settings > Bluetooth: the locomotive's name and PIN ---------- */
/* v1.15: the horn sounds for as long as its button is held (main board firmware v2.4: S2=1 repeated while held,
   S2=0 on release; the board also stops it if the repeats stop). Older firmware: one blast per press. */
{const hb=$('hornBtn');let held=false,hornIv=null,hornAt=0,hornEnd=null;const HORN_MIN=600;   // a quick tap still gives a short blast
  // v1.16.1: one repeat timer at most. Pressing again while a tap's blast is finishing, or while the horn is
  // trailing off, carries on with the same timer (the board cancels the trail-off) instead of leaving a stray one running.
  const stop=()=>{if(hornEnd){clearTimeout(hornEnd);hornEnd=null}if(hornIv){clearInterval(hornIv);hornIv=null;send('S2=0')}};
  const down=e=>{if(e)e.preventDefault();if(held)return;held=true;hb.classList.add('held');hornAt=Date.now();
    if(hornEnd){clearTimeout(hornEnd);hornEnd=null}
    if(st.mode==='ble'&&fwAtLeast(2.4)){send('S2=1');if(!hornIv)hornIv=setInterval(()=>send('S2=1'),400)}else send('S2')};
  const up=()=>{if(!held)return;held=false;hb.classList.remove('held');if(!hornIv)return;
    const left=HORN_MIN-(Date.now()-hornAt);
    if(left>0){if(hornEnd)clearTimeout(hornEnd);hornEnd=setTimeout(stop,left)}else stop()};
  hb.addEventListener('pointerdown',e=>{try{hb.setPointerCapture(e.pointerId)}catch(_){}down(e)});
  ['pointerup','pointercancel','lostpointercapture'].forEach(t=>hb.addEventListener(t,up));
  hb.addEventListener('contextmenu',e=>e.preventDefault());
  hb.addEventListener('keydown',e=>{if((e.key===' '||e.key==='Enter')&&!e.repeat)down(e)});
  hb.addEventListener('keyup',e=>{if(e.key===' '||e.key==='Enter')up()});
  hb.addEventListener('blur',up);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)up()});}

/* firmware v2.0: why the board stopped the train, and each time the e-stop input read open (packet type 4) */
function onDiag(d){
  const cause=d.getUint8(1),ms=d.getUint16(2,true),trip=d.getUint8(5)===1;
  let m='';
  if(cause===1)m=trip?'Stopped by the e-stop input: it read open for '+ms+' ms. Move the throttle to drive on.'
                     :'The e-stop input read open for '+ms+' ms (too short to stop the train).';
  else if(cause===2)m='Stopped: no signal from the phone for 2 s. Move the throttle to drive on.';
  if(!m)return;
  log('board: '+m);if(trip||cause===2){setStatus(m);buzz([120,60,120])}
}
/* Settings > App: the main board's firmware version, read on connect and remembered for when the app is offline */
function renderFw(){
  let last=null;try{last=localStorage.getItem('araFw')}catch(_){}
  if(st.mode==='ble'&&boardInfo&&boardInfo.fw){
    try{localStorage.setItem('araFw',boardInfo.fw)}catch(_){}
    // v1.17: the sound board's firmware too, when the main board (v2.6) reports one
    const sf=+boardInfo.s||0;
    $('fwMsg').textContent='Main board firmware v'+boardInfo.fw+' (connected).'+(sf?' Sound board firmware v0.'+sf+'.':'');
  }else if(st.mode==='ble'&&cfgCh===null&&!boardInfo){
    $('fwMsg').textContent='Main board firmware: older than v1.5 (it doesn\'t report its version).';
  }else $('fwMsg').textContent=last?'Main board firmware v'+last+' (last connection).':'Main board firmware: connect to the locomotive to read it.';
}
function renderBt(){
  if(typeof renderWifi==='function')renderWifi();
  renderFw();renderLampNote();renderBattNote();renderSndNote();renderWheelNote();
  const live=st.mode==='ble'&&!!boardInfo;
  ['btName','btUsePin','btPin','btSave'].forEach(id=>$(id).disabled=!live);
  if(!live){
    $('btMsg').textContent=st.mode==='ble'?'This locomotive\'s firmware is older than v1.5, so its name and PIN can only be changed in the code.':'Connect to the locomotive to change its Bluetooth name and PIN.';
    return;
  }
  $('btMsg').textContent='Connected to '+boardInfo.n+(boardInfo.p?', PIN set.':', no PIN.');
  if(document.activeElement!==$('btName'))$('btName').value=boardInfo.n;
  $('btUsePin').checked=!!boardInfo.p;$('btPin').value='';$('btPin').placeholder=boardInfo.p?'unchanged':'6 digits';
  $('btPinRow').hidden=!boardInfo.p;
}
$('btUsePin').addEventListener('change',()=>{$('btPinRow').hidden=!$('btUsePin').checked;if($('btUsePin').checked)$('btPin').focus()});
$('btPin').addEventListener('input',()=>{$('btPin').value=$('btPin').value.replace(/\D/g,'').slice(0,6)});
$('btSave').addEventListener('click',()=>{
  if(!boardInfo||st.mode!=='ble')return;
  const name=$('btName').value.trim(),use=$('btUsePin').checked,pin=$('btPin').value;
  if(!/^[A-Za-z0-9 _-]{1,20}$/.test(name)){setStatus('Name: 1 to 20 letters, digits, spaces, - or _.');return}
  if(use&&!boardInfo.p&&!/^\d{6}$/.test(pin)){setStatus('Enter a 6-digit PIN.');return}
  if(use&&pin&&!/^\d{6}$/.test(pin)){setStatus('The PIN needs 6 digits.');return}
  const cmds=[];
  if(name!==boardInfo.n)cmds.push('N'+name);
  if(use&&pin)cmds.push('C'+pin);else if(!use&&boardInfo.p)cmds.push('C');
  if(!cmds.length){setStatus('Nothing changed.');return}
  if(st.thr!==0||Math.abs(st.cur||0)>=1){setStatus('Stop the locomotive first: it restarts to use the new name or PIN.');return}
  cmds.forEach(c=>send(c));
  setStatus('Saved. The locomotive restarts in a moment'+(cmds.some(c=>c[0]==='C')?'; if the phone asks, enter the new PIN.':'.'));
});
renderBt();

/* ---------- Settings > Bluetooth and wireless: Wi-Fi access point for WiThrottle handsets (firmware v3.1) ---------- */
var wfWant=null;                                   // the on/off the user picked but hasn't saved yet
function sendLong(s){                              // a write WITH response: the BLE stack splits and rejoins long commands
  log(s[0]==='q'?'q********':s);
  if(st.mode!=='ble'||!cmdCh)return Promise.resolve();
  const data=new TextEncoder().encode(s);
  queue=queue.then(()=>(cmdCh.writeValueWithResponse?cmdCh.writeValueWithResponse(data):cmdCh.writeValue(data))).catch(e=>log('! '+e.message));
  return queue;
}
function renderWifi(){
  const live=st.mode==='ble'&&!!boardInfo&&fwAtLeast(3.1);
  ['wfOn','wfSsid','wfPass','wfShow','wfSave'].forEach(id=>$(id).disabled=!live);
  if(!live){
    wfWant=null;$('wfOn').textContent='Wi-Fi off';$('wfOn').setAttribute('aria-pressed','false');
    $('wfMsg').textContent=st.mode==='ble'&&boardInfo?'Wi-Fi needs main board firmware v3.1 or later.':'Connect to the locomotive to set up Wi-Fi.';
    return;
  }
  const on=wfWant==null?!!boardInfo.w:wfWant;
  $('wfOn').textContent=on?'Wi-Fi on':'Wi-Fi off';$('wfOn').setAttribute('aria-pressed',on?'true':'false');
  if(document.activeElement!==$('wfSsid'))$('wfSsid').value=boardInfo.ws===boardInfo.n?'':(boardInfo.ws||'');
  $('wfPass').placeholder=boardInfo.wk?'unchanged':'8 to 63 characters';
  $('wfMsg').textContent=!boardInfo.w?'Wi-Fi is off.':!boardInfo.wk?'Wi-Fi is on, but no password is set yet, so the network isn\'t running.':
    'Network '+(boardInfo.ws||boardInfo.n)+(boardInfo.wu?' is running':' isn\'t running')+(boardInfo.wt?'; a handset is connected.':'.');
}
async function refreshBoardInfo(){
  if(!cfgCh||!boardInfo)return;
  try{const v=await cfgCh.readValue();const j=JSON.parse(new TextDecoder().decode(v));['w','ws','wk','wu','wt','n','p','s'].forEach(k=>{if(k in j)boardInfo[k]=j[k]});renderWifi()}catch(_){}
}
$('wfOn').addEventListener('click',()=>{wfWant=!(wfWant==null?!!boardInfo&&!!boardInfo.w:wfWant);renderWifi()});
$('wfShow').addEventListener('change',()=>{$('wfPass').type=$('wfShow').checked?'text':'password'});
$('wfSave').addEventListener('click',()=>{
  if(!boardInfo||st.mode!=='ble'||!fwAtLeast(3.1))return;
  const on=wfWant==null?!!boardInfo.w:wfWant,ssid=$('wfSsid').value.trim(),pw=$('wfPass').value;
  if(ssid&&!/^[\x20-\x7e]{1,32}$/.test(ssid)||/["\\]/.test(ssid)){setStatus('Network name: up to 32 letters, digits, spaces or symbols, without " or \\.');return}
  if(pw&&(!/^[\x20-\x7e]{8,63}$/.test(pw)||/["\\]/.test(pw))){setStatus('Password: 8 to 63 characters, without " or \\.');return}
  if(on&&!pw&&!boardInfo.wk){setStatus('Enter a password of 8 to 63 characters to switch Wi-Fi on.');return}
  const cur=boardInfo.ws===boardInfo.n?'':(boardInfo.ws||''),cmds=[];
  if(ssid!==cur)cmds.push(()=>sendLong('Q'+ssid));
  if(pw)cmds.push(()=>sendLong('q'+pw));
  if(on!==!!boardInfo.w)cmds.push(()=>send('W'+(on?1:0)));
  if(!cmds.length){setStatus('Nothing changed.');return}
  cmds.forEach(f=>f());
  $('wfPass').value='';wfWant=null;
  setStatus(on?'Saved. The locomotive\'s Wi-Fi network starts in a moment.':'Saved.');
  setTimeout(refreshBoardInfo,1500);
});
setInterval(()=>{if(st.mode==='ble'&&boardInfo&&boardInfo.w&&fwAtLeast(3.1)&&!document.hidden&&$('p-bt').classList.contains('on'))refreshBoardInfo()},5000);
renderWifi();

/* ---------- Settings > Follow direction: a forward button and a reverse button ---------- */
function renderAutoSel(){
  const cand=btns.map((b,i)=>[b,i]).filter(([b])=>b.o[0]==='L'&&fitted(b.o));
  [['autoF','af'],['autoR','ar']].forEach(([id,k])=>{
    const sel=$(id);sel.replaceChildren();const cur=dirBtn(st[k]);
    if(!cur){const op=document.createElement('option');op.value='';op.textContent='Choose a button';op.selected=true;op.disabled=true;sel.appendChild(op)}
    cand.forEach(([b,i])=>{const op=document.createElement('option');op.value=i;
      op.textContent=(b.n||'Button')+' (LED driver '+(+b.o[1]+1)+')';op.selected=b===cur;sel.appendChild(op)});
  });
  $('autoHint').textContent=!cand.length?'Add buttons on LED drivers first (Drive screen buttons, above).':
    !dirBtn(st.af)||!dirBtn(st.ar)?'Choose a forward and a reverse button.':st.af===st.ar?'Pick buttons on two different LED drivers.':'';
}
['autoF','autoR'].forEach(id=>$(id).addEventListener('change',()=>{
  const drv=sid=>{const v=$(sid).value;return v===''?null:+btns[+v].o[1]};
  let f=drv('autoF'),r=drv('autoR');if(f===null)f=st.af;if(r===null)r=st.ar;
  if(f===r){$('autoHint').textContent='Pick buttons on two different LED drivers.';return}
  st.af=f;st.ar=r;store.set('autoleds',[f,r]);renderAutoSel();renderDrive();
  if(st.auto)sendAuto();
}));
renderAutoSel();
