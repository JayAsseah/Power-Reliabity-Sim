import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import json
from grid import PowerGrid
from simulation import run_disaster, run_power_flow, generate_risk_report

st.set_page_config(page_title="Washington Substation Simulator", page_icon="⚡", layout="wide")

# ── Session state ─────────────────────────────────────────────
if 'grid'          not in st.session_state: st.session_state.grid = PowerGrid()
if 'tool'          not in st.session_state: st.session_state.tool = 'house'
if 'sim_log'       not in st.session_state: st.session_state.sim_log = []
if 'show_analysis' not in st.session_state: st.session_state.show_analysis = False
if 'last_action'   not in st.session_state: st.session_state.last_action = ""

grid = st.session_state.grid

# ── Global CSS ────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Rajdhani:wght@400;600;700&family=Share+Tech+Mono&family=Orbitron:wght@700;900&display=swap');
:root {
  --bg:#060c14; --panel:#0b1420; --border:#1a2e4a;
  --cyan:#00e5ff; --gold:#ffc107; --red:#ff3d3d;
  --orange:#ff6d00; --green:#00e676; --purple:#7c4dff;
  --text:#cdd9f0; --muted:#5a7a9a;
}
html,body,[class*="css"]{font-family:'Rajdhani',sans-serif;background:var(--bg);color:var(--text);}
.main{background:var(--bg);}
.sim-header{background:linear-gradient(135deg,#060c14 0%,#0a1628 50%,#070e1c 100%);
  border-bottom:1px solid var(--border);padding:16px 24px 12px;position:relative;overflow:hidden;}
.sim-header::before{content:'';position:absolute;inset:0;
  background:radial-gradient(ellipse at 15% 50%,#00e5ff0e 0%,transparent 55%),
             radial-gradient(ellipse at 85% 50%,#7c4dff08 0%,transparent 55%);pointer-events:none;}
.sim-title{font-family:'Orbitron',monospace;font-size:1.5rem;font-weight:900;
  background:linear-gradient(90deg,#00e5ff,#7c4dff,#ffc107);
  -webkit-background-clip:text;-webkit-text-fill-color:transparent;letter-spacing:2px;margin:0;}
.sim-subtitle{font-family:'Share Tech Mono',monospace;font-size:11px;color:var(--muted);margin-top:3px;letter-spacing:1px;}
div[data-testid="stSidebar"]{background:linear-gradient(180deg,#060c14 0%,#080f1c 100%);border-right:1px solid var(--border);}
.stButton>button{background:linear-gradient(135deg,#0d1b2e,#112244);color:var(--cyan);
  border:1px solid #1a3a6a;border-radius:7px;font-family:'Rajdhani',sans-serif;
  font-weight:600;font-size:14px;padding:8px 14px;width:100%;transition:all 0.2s;letter-spacing:0.5px;}
.stButton>button:hover{background:linear-gradient(135deg,#0d2a4a,#0a3060);
  border-color:var(--cyan);box-shadow:0 0 14px #00e5ff22;transform:translateY(-1px);}
.metric-card{flex:1;background:linear-gradient(135deg,#0b1624,#0d1e35);
  border:1px solid var(--border);border-radius:10px;padding:12px 10px;
  text-align:center;position:relative;overflow:hidden;}
.metric-card::after{content:'';position:absolute;top:0;left:0;right:0;height:2px;
  background:linear-gradient(90deg,var(--cyan),var(--purple));}
.metric-val{font-family:'Orbitron',monospace;font-size:22px;font-weight:700;color:var(--cyan);}
.metric-lbl{font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:1px;margin-top:2px;}
.score-wrap{text-align:center;margin-bottom:12px;}
.score-label{font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:1px;margin-bottom:4px;}
.score-bar-bg{background:#1a2e4a;border-radius:20px;height:10px;width:100%;margin:4px 0;}
.score-bar{height:10px;border-radius:20px;background:linear-gradient(90deg,var(--cyan),var(--purple));transition:width 0.5s;}
.score-num{font-family:'Orbitron',monospace;font-size:20px;font-weight:700;color:var(--cyan);}
.alert-danger{background:linear-gradient(135deg,#1a0808,#200d0d);border:1px solid var(--red);
  border-left:4px solid var(--red);border-radius:8px;padding:10px 14px;color:#ff8a80;font-size:13px;margin-bottom:8px;}
.alert-warn{background:linear-gradient(135deg,#1a1008,#201608);border:1px solid var(--orange);
  border-left:4px solid var(--orange);border-radius:8px;padding:10px 14px;color:#ffcc80;font-size:13px;margin-bottom:8px;}
.alert-info{background:linear-gradient(135deg,#081218,#081a24);border:1px solid #00e5ff44;
  border-left:4px solid var(--cyan);border-radius:8px;padding:10px 14px;color:#80d8ff;font-size:13px;margin-bottom:8px;}
.alert-success{background:linear-gradient(135deg,#081a10,#0a2014);border:1px solid #00e67644;
  border-left:4px solid var(--green);border-radius:8px;padding:10px 14px;color:#b9f6ca;font-size:13px;margin-bottom:8px;}
.log-box{background:#030810;border:1px solid var(--border);border-radius:8px;padding:12px;
  font-family:'Share Tech Mono',monospace;font-size:12px;color:#7aadcc;max-height:180px;overflow-y:auto;line-height:1.8;}
.sec-head{font-family:'Orbitron',monospace;font-size:11px;font-weight:700;color:var(--muted);
  text-transform:uppercase;letter-spacing:2px;border-bottom:1px solid var(--border);padding-bottom:6px;margin:16px 0 10px;}
.node-item{display:flex;align-items:center;gap:8px;padding:5px 8px;border-radius:6px;
  font-family:'Share Tech Mono',monospace;font-size:11px;margin-bottom:3px;background:#0b1420;border:1px solid var(--border);}
hr{border-color:var(--border);}
</style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────
st.markdown("""
<div class="sim-header">
  <p class="sim-title">⚡ WASHINGTON SUBSTATION SIMULATOR</p>
  <p class="sim-subtitle">EMS BARRIO · LEGAZPI CITY, ALBAY · 69kV → 13.8kV · 20 MVA</p>
</div>
""", unsafe_allow_html=True)

left, right = st.columns([3, 1])

# ═══════════════════════════════════════════════
# SIDEBAR
# ═══════════════════════════════════════════════
with st.sidebar:
    st.markdown('<p class="sec-head">🔧 Build Tools</p>', unsafe_allow_html=True)
    tools = {'house':'🏠  Place House','pole':'🔌  Place Pole','wire':'〰️  Draw Wire','remove':'🗑️  Remove Node','rmwire':'✂️  Remove Wire'}
    for key, label in tools.items():
        if st.button(label, key=f'tool_{key}'):
            st.session_state.tool = key
            st.rerun()
    st.markdown(f'<div class="alert-info" style="margin-top:8px;">Active: <b>{tools[st.session_state.tool]}</b></div>', unsafe_allow_html=True)

    st.markdown('<p class="sec-head">⚡ Simulate</p>', unsafe_allow_html=True)
    dtype = st.selectbox("Disaster Type", ['standard','typhoon','earthquake'],
        format_func=lambda x:{'standard':'⚡ Equipment Failure','typhoon':'🌀 Typhoon','earthquake':'🌍 Earthquake'}[x])
    intensity = st.slider("Intensity", 0.1, 1.0, 0.3, 0.05)

    c1,c2 = st.columns(2)
    with c1:
        if st.button("💥 Disaster"):
            st.session_state.sim_log = run_disaster(grid, intensity, dtype)
            st.session_state.show_analysis = False
            st.rerun()
    with c2:
        if st.button("📊 Analysis"):
            st.session_state.show_analysis = True
            st.rerun()

    c3,c4 = st.columns(2)
    with c3:
        if st.button("↩️ Undo"):
            ok, msg = grid.undo()
            st.toast(msg)
            st.rerun()
    with c4:
        if st.button("🔁 Reset"):
            st.session_state.grid = PowerGrid()
            st.session_state.sim_log = []
            st.session_state.show_analysis = False
            st.rerun()

    st.markdown('<p class="sec-head">📋 Nodes</p>', unsafe_allow_html=True)
    si = {'powered':'🟢','offline':'🔴','overloaded':'🟠'}
    ti = {'substation':'⭐','pole':'🔺','house':'🏠'}
    for nid, ntype in grid.node_types.items():
        st.markdown(f'<div class="node-item">{si.get(grid.node_status.get(nid,"offline"),"⚪")} {ti.get(ntype,"•")} {nid}</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════
# CANVAS
# ═══════════════════════════════════════════════
with left:
    st.markdown('<p class="sec-head">🗺️ Grid Canvas — Click to place nodes</p>', unsafe_allow_html=True)

    grid_json    = json.dumps(grid.to_dict())
    tool         = st.session_state.tool
    show_ap      = json.dumps(st.session_state.show_analysis)
    aps_json     = json.dumps(grid.get_articulation_points())
    bridges_json = json.dumps([list(b) for b in grid.get_bridges()])

    canvas_html = f"""<!DOCTYPE html><html><head><style>
*{{margin:0;padding:0;box-sizing:border-box;}}
body{{background:#060c14;overflow:hidden;}}
#wrap{{position:relative;width:780px;height:520px;border:1px solid #1a2e4a;
  border-radius:12px;overflow:hidden;box-shadow:0 0 60px #00e5ff10,0 0 20px #00000080;}}
canvas{{display:block;cursor:crosshair;}}
#hud{{position:absolute;top:10px;left:10px;right:10px;display:flex;
  justify-content:space-between;align-items:center;pointer-events:none;}}
.pill{{background:#060c14cc;border:1px solid #1a2e4a;border-radius:20px;
  padding:5px 14px;font-size:11px;color:#5a7a9a;font-family:'Share Tech Mono',monospace;}}
.pill span{{color:#00e5ff;}}
#tip{{position:absolute;display:none;pointer-events:none;z-index:10;
  background:#0b1420ee;border:1px solid #00e5ff55;border-radius:8px;
  padding:7px 12px;font-size:11px;color:#cdd9f0;font-family:'Share Tech Mono',monospace;}}
#toast{{position:absolute;bottom:14px;left:50%;transform:translateX(-50%);
  background:#0b1420ee;border:1px solid #00e5ff44;border-radius:20px;
  padding:6px 20px;font-size:12px;color:#00e5ff;font-family:'Share Tech Mono',monospace;
  opacity:0;transition:opacity 0.3s;white-space:nowrap;pointer-events:none;}}
#toast.show{{opacity:1;}}
</style></head><body>
<div id="wrap">
  <canvas id="c" width="780" height="520"></canvas>
  <div id="hud">
    <div class="pill">Tool: <span id="tl">—</span></div>
    <div class="pill"><span id="co">hover to see coords</span></div>
    <div class="pill">Nodes:<span id="nc"> 0</span> &nbsp;Wires:<span id="wc"> 0</span></div>
  </div>
  <div id="tip"></div>
  <div id="toast"></div>
</div>
<script>
const CW=780,CH=520;
let GRID={grid_json};
const TOOL="{tool}";
const SHOW_AP={show_ap};
const APS={aps_json};
const BRIDGES={bridges_json};

const canvas=document.getElementById('c');
const ctx=canvas.getContext('2d');
const tip=document.getElementById('tip');
const toast=document.getElementById('toast');
const tl=document.getElementById('tl');
const co=document.getElementById('co');
const nc=document.getElementById('nc');
const wc=document.getElementById('wc');

tl.textContent={{house:'🏠 House',pole:'🔌 Pole',wire:'〰 Wire',remove:'🗑 Remove',rmwire:'✂ Rm Wire'}}[TOOL]||TOOL;

let wireFrom=null,mx=0,my=0,animF=0,pulse=0;
let toastT;
function showToast(msg){{toast.textContent=msg;toast.classList.add('show');clearTimeout(toastT);toastT=setTimeout(()=>toast.classList.remove('show'),2000);}}

function hitNode(x,y){{
  const R={{substation:28,house:20,pole:14}};
  for(const n of GRID.nodes){{const r=R[n.type]||18,dx=x-n.x,dy=y-n.y;if(dx*dx+dy*dy<r*r)return n;}}
  return null;
}}

function drawBG(){{
  ctx.fillStyle='#060c14';ctx.fillRect(0,0,CW,CH);
  // dot grid
  ctx.fillStyle='#1a2e4a44';
  for(let x=40;x<CW;x+=40)for(let y=40;y<CH;y+=40){{ctx.beginPath();ctx.arc(x,y,1,0,Math.PI*2);ctx.fill();}}
  // X coords top
  ctx.font='9px Share Tech Mono,monospace';ctx.fillStyle='#1e3a5f';ctx.textAlign='center';
  for(let x=40;x<CW;x+=80)ctx.fillText(x,x,11);
  // Y coords left
  ctx.textAlign='right';
  for(let y=40;y<CH;y+=80)ctx.fillText(y,26,y+4);
  // vignette
  const v=ctx.createRadialGradient(CW/2,CH/2,150,CW/2,CH/2,500);
  v.addColorStop(0,'transparent');v.addColorStop(1,'#060c14aa');
  ctx.fillStyle=v;ctx.fillRect(0,0,CW,CH);
}}

function drawEdges(){{
  const nm={{}};for(const n of GRID.nodes)nm[n.id]=n;
  const p=pulse;
  for(const e of GRID.edges){{
    const a=nm[e.from],b=nm[e.to];if(!a||!b)continue;
    const isBridge=BRIDGES.some(br=>(br[0]===e.from&&br[1]===e.to)||(br[1]===e.from&&br[0]===e.to));
    const offline=a.status==='offline'||b.status==='offline';
    let color,glow,w;
    if(offline){{color='#1e3a5f';glow='transparent';w=1.5;}}
    else if(e.status==='overloaded'){{color='#ff3d3d';glow='#ff3d3d';w=3;}}
    else if(isBridge&&SHOW_AP){{color='#ffc107';glow='#ffc107';w=2.5;}}
    else{{color='#00e5ff';glow='#00e5ff';w=2;}}
    ctx.save();ctx.shadowColor=glow;ctx.shadowBlur=8;
    ctx.strokeStyle=color;ctx.lineWidth=w;
    ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.stroke();
    // energy pulse dot
    if(!offline){{
      const pr=p%1,px2=a.x+(b.x-a.x)*pr,py2=a.y+(b.y-a.y)*pr;
      ctx.fillStyle='#ffffff';ctx.shadowColor=color;ctx.shadowBlur=10;
      ctx.beginPath();ctx.arc(px2,py2,2.5,0,Math.PI*2);ctx.fill();
    }}
    ctx.restore();
  }}
}}

function drawWirePreview(){{
  if(!wireFrom||(TOOL!=='wire'&&TOOL!=='rmwire'))return;
  const nm={{}};for(const n of GRID.nodes)nm[n.id]=n;
  const s=nm[wireFrom];if(!s)return;
  ctx.save();
  ctx.strokeStyle=TOOL==='rmwire'?'#ff3d3d88':'#00e5ff88';
  ctx.lineWidth=2;ctx.setLineDash([6,6]);ctx.lineDashOffset=-(pulse*24);
  ctx.beginPath();ctx.moveTo(s.x,s.y);ctx.lineTo(mx,my);ctx.stroke();
  ctx.restore();
}}

function drawSubstation(n,p){{
  const x=n.x,y=n.y,r=24;
  const on=n.status==='powered',ol=n.status==='overloaded';
  ctx.save();
  // outer glow pulse
  if(on){{
    const g=ctx.createRadialGradient(x,y,r,x,y,r+16+p*8);
    g.addColorStop(0,'#ffc10733');g.addColorStop(1,'transparent');
    ctx.fillStyle=g;ctx.beginPath();ctx.arc(x,y,r+16+p*8,0,Math.PI*2);ctx.fill();
  }}
  // triangle
  ctx.beginPath();ctx.moveTo(x,y-r);ctx.lineTo(x+r*0.9,y+r*0.6);ctx.lineTo(x-r*0.9,y+r*0.6);ctx.closePath();
  const gf=ctx.createLinearGradient(x,y-r,x,y+r);
  if(on){{gf.addColorStop(0,'#ffd740');gf.addColorStop(1,'#ff8f00');}}
  else if(ol){{gf.addColorStop(0,'#ff6d00');gf.addColorStop(1,'#bf360c');}}
  else{{gf.addColorStop(0,'#263238');gf.addColorStop(1,'#0d1b2e');}}
  ctx.fillStyle=gf;ctx.fill();
  ctx.strokeStyle=on?'#ffc107':ol?'#ff3d3d':'#37474f';
  ctx.lineWidth=2;ctx.shadowColor=on?'#ffc107':ol?'#ff3d3d':'transparent';ctx.shadowBlur=12+p*8;
  ctx.stroke();
  // label
  ctx.shadowBlur=0;ctx.font='bold 9px Share Tech Mono,monospace';
  ctx.fillStyle=on?'#ffc107':'#5a7a9a';ctx.textAlign='center';ctx.textBaseline='top';
  ctx.fillText('WASHINGTON SUB',x,y+r+5);
  // icon
  ctx.font='12px sans-serif';ctx.textBaseline='middle';
  ctx.fillText('⚡',x,y+2);
  ctx.restore();
}}

function drawHouse(n,p){{
  const x=n.x,y=n.y,r=17;
  const on=n.status==='powered',ol=n.status==='overloaded';
  const isAP=SHOW_AP&&APS.includes(n.id);
  ctx.save();
  // glow halo
  if(on){{
    const g=ctx.createRadialGradient(x,y,r,x,y,r+12+p*5);
    g.addColorStop(0,'#00e5ff22');g.addColorStop(1,'transparent');
    ctx.fillStyle=g;ctx.fillRect(x-r-14,y-r-14,(r+14)*2,(r+14)*2);
  }}
  // rounded square
  const rr=5;
  ctx.beginPath();
  ctx.moveTo(x-r+rr,y-r);ctx.lineTo(x+r-rr,y-r);ctx.quadraticCurveTo(x+r,y-r,x+r,y-r+rr);
  ctx.lineTo(x+r,y+r-rr);ctx.quadraticCurveTo(x+r,y+r,x+r-rr,y+r);
  ctx.lineTo(x-r+rr,y+r);ctx.quadraticCurveTo(x-r,y+r,x-r,y+r-rr);
  ctx.lineTo(x-r,y-r+rr);ctx.quadraticCurveTo(x-r,y-r,x-r+rr,y-r);
  ctx.closePath();
  const gf=ctx.createLinearGradient(x,y-r,x,y+r);
  if(on){{gf.addColorStop(0,'#00b8d4');gf.addColorStop(1,'#006064');}}
  else if(ol){{gf.addColorStop(0,'#ff6d00');gf.addColorStop(1,'#bf360c');}}
  else{{gf.addColorStop(0,'#1a2e4a');gf.addColorStop(1,'#0d1b2e');}}
  ctx.fillStyle=gf;ctx.fill();
  ctx.strokeStyle=isAP?'#ff3d3d':on?'#00e5ff':'#37474f';
  ctx.lineWidth=isAP?2.5:1.5;
  ctx.shadowColor=isAP?'#ff3d3d':on?'#00e5ff':'transparent';
  ctx.shadowBlur=isAP?14:8+p*6;
  ctx.stroke();
  // icon
  ctx.shadowBlur=0;ctx.font='13px sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';
  ctx.fillText(n.status==='offline'?'🏚️':'🏠',x,y);
  // node id
  ctx.font='8px Share Tech Mono,monospace';ctx.fillStyle=on?'#00e5ff88':'#37474f';
  ctx.textBaseline='top';ctx.fillText(n.id,x,y+r+3);
  ctx.restore();
}}

function drawPole(n,p){{
  const x=n.x,y=n.y,r=13;
  const on=n.status==='powered',ol=n.status==='overloaded';
  const isAP=SHOW_AP&&APS.includes(n.id);
  ctx.save();
  // glow ring
  if(on){{
    const g=ctx.createRadialGradient(x,y,r,x,y,r+10+p*4);
    g.addColorStop(0,'#7c4dff22');g.addColorStop(1,'transparent');
    ctx.fillStyle=g;ctx.beginPath();ctx.arc(x,y,r+10+p*4,0,Math.PI*2);ctx.fill();
  }}
  // diamond shape for poles — distinct from circle/square/triangle
  ctx.beginPath();ctx.moveTo(x,y-r);ctx.lineTo(x+r,y);ctx.lineTo(x,y+r);ctx.lineTo(x-r,y);ctx.closePath();
  const gf=ctx.createRadialGradient(x-3,y-3,2,x,y,r);
  if(on){{gf.addColorStop(0,'#b388ff');gf.addColorStop(1,'#4527a0');}}
  else if(ol){{gf.addColorStop(0,'#ff6d00');gf.addColorStop(1,'#bf360c');}}
  else{{gf.addColorStop(0,'#263238');gf.addColorStop(1,'#0d1b2e');}}
  ctx.fillStyle=gf;ctx.fill();
  ctx.strokeStyle=isAP?'#ff3d3d':on?'#7c4dff':'#37474f';
  ctx.lineWidth=isAP?2.5:1.5;
  ctx.shadowColor=isAP?'#ff3d3d':on?'#7c4dff':'transparent';
  ctx.shadowBlur=8+p*5;
  ctx.stroke();
  // icon
  ctx.shadowBlur=0;ctx.font='9px sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';
  ctx.fillText('🔌',x,y);
  ctx.font='8px Share Tech Mono,monospace';ctx.fillStyle=on?'#7c4dff88':'#37474f';
  ctx.textBaseline='top';ctx.fillText(n.id,x,y+r+3);
  ctx.restore();
}}

function drawSelectionRing(n){{
  const R={{substation:32,house:24,pole:20}};
  const r=R[n.type]||22;
  ctx.save();
  ctx.strokeStyle='#00e5ff';ctx.lineWidth=2;
  ctx.setLineDash([4,4]);ctx.lineDashOffset=-(animF*0.5);
  ctx.shadowColor='#00e5ff';ctx.shadowBlur=10;
  ctx.beginPath();ctx.arc(n.x,n.y,r,0,Math.PI*2);ctx.stroke();
  ctx.restore();
}}

function render(){{
  ctx.clearRect(0,0,CW,CH);
  drawBG();drawEdges();drawWirePreview();
  const p=(Math.sin(animF*0.05)+1)/2;
  for(const n of GRID.nodes){{
    if(n.type==='substation')drawSubstation(n,p);
    else if(n.type==='house')drawHouse(n,p);
    else if(n.type==='pole')drawPole(n,p);
    if(wireFrom===n.id)drawSelectionRing(n);
  }}
  animF++;pulse+=0.008;
  nc.textContent=' '+GRID.nodes.filter(n=>n.type!=='substation').length;
  wc.textContent=' '+GRID.edges.length;
  requestAnimationFrame(render);
}}

// ── Send action to Streamlit via component value ──────────────
function sendAction(obj){{
  window.parent.postMessage({{
    isStreamlitMessage:true,
    type:'streamlit:setComponentValue',
    value:JSON.stringify(obj)
  }},'*');
}}

canvas.addEventListener('click',e=>{{
  const rect=canvas.getBoundingClientRect();
  const x=(e.clientX-rect.left)*(CW/rect.width);
  const y=(e.clientY-rect.top)*(CH/rect.height);
  const hit=hitNode(x,y);

  if(TOOL==='house'||TOOL==='pole'){{
    if(hit){{showToast('⚠️ Click an empty spot');return;}}
    sendAction({{type:'place',nodeType:TOOL,x:Math.round(x),y:Math.round(y)}});
    showToast('✅ Placing '+TOOL+'...');
    // immediate visual preview
    GRID.nodes.push({{id:'preview_'+Date.now(),x:Math.round(x),y:Math.round(y),type:TOOL,status:'offline'}});
  }}
  else if(TOOL==='wire'){{
    if(!hit){{showToast('⚠️ Click a node');return;}}
    if(!wireFrom){{wireFrom=hit.id;showToast('From: '+hit.id+' — click end node');}}
    else{{
      if(wireFrom===hit.id){{showToast('⚠️ Pick a different node');return;}}
      sendAction({{type:'wire_connect',from:wireFrom,to:hit.id}});
      showToast('✅ Connecting '+wireFrom+' → '+hit.id);
      wireFrom=null;
    }}
  }}
  else if(TOOL==='remove'){{
    if(!hit){{showToast('⚠️ Click a node');return;}}
    if(hit.id==='substation'){{showToast('🛡️ Cannot remove substation');return;}}
    sendAction({{type:'remove_node',nodeId:hit.id}});
    showToast('🗑️ Removing '+hit.id);
    GRID.nodes=GRID.nodes.filter(n=>n.id!==hit.id);
  }}
  else if(TOOL==='rmwire'){{
    if(!hit){{showToast('⚠️ Click a node endpoint');return;}}
    if(!wireFrom){{wireFrom=hit.id;showToast('Wire end 1: '+hit.id);}}
    else{{
      sendAction({{type:'remove_wire',from:wireFrom,to:hit.id}});
      showToast('✂️ Removing wire '+wireFrom+' ↔ '+hit.id);
      wireFrom=null;
    }}
  }}
}});

canvas.addEventListener('mousemove',e=>{{
  const rect=canvas.getBoundingClientRect();
  mx=(e.clientX-rect.left)*(CW/rect.width);
  my=(e.clientY-rect.top)*(CH/rect.height);
  co.textContent='('+Math.round(mx)+', '+Math.round(my)+')';
  const hit=hitNode(mx,my);
  if(hit){{
    canvas.style.cursor='pointer';
    tip.style.display='block';
    tip.style.left=(e.clientX-rect.left+14)+'px';
    tip.style.top=(e.clientY-rect.top-14)+'px';
    tip.innerHTML='<b>'+hit.id+'</b><br>Type: '+hit.type+'<br>Status: '+hit.status+(APS.includes(hit.id)?'<br><span style="color:#ff3d3d">⚠️ Articulation Point</span>':'');
  }}else{{canvas.style.cursor='crosshair';tip.style.display='none';}}
}});
canvas.addEventListener('mouseleave',()=>{{tip.style.display='none';}});

render();
</script></body></html>"""

    # Render canvas and capture component value
    action_json = components.html(canvas_html, height=545, scrolling=False)

    # Process action if received
    if action_json and isinstance(action_json, str) and action_json != st.session_state.last_action:
        st.session_state.last_action = action_json
        try:
            action = json.loads(action_json)
            t = action.get('type')
            if t == 'place':
                nid, msg = grid.add_node(action['x'], action['y'], action['nodeType'])
                if not nid: st.toast(f"❌ {msg}")
                else: st.toast(f"✅ Placed {nid}")
                st.rerun()
            elif t == 'wire_connect':
                ok, msg = grid.add_wire(action['from'], action['to'])
                st.toast(f"{'✅' if ok else '❌'} {msg}")
                st.rerun()
            elif t == 'remove_node':
                ok, msg = grid.remove_node(action['nodeId'])
                st.toast(f"{'✅' if ok else '❌'} {msg}")
                st.rerun()
            elif t == 'remove_wire':
                ok, msg = grid.remove_wire(action['from'], action['to'])
                st.toast(f"{'✅' if ok else '❌'} {msg}")
                st.rerun()
        except Exception:
            pass

    # Legend
    st.markdown("""
    <div style="display:flex;gap:16px;flex-wrap:wrap;font-size:11px;color:#5a7a9a;
                font-family:'Share Tech Mono',monospace;padding:6px 2px;margin-top:4px;">
      <span>🔺 Triangle = Substation</span>
      <span>🟦 Rounded Square = House</span>
      <span>♦️ Diamond = Pole</span>
      <span style="color:#00e5ff">── Powered</span>
      <span style="color:#ff3d3d">── Overloaded / Red ring = AP</span>
      <span style="color:#ffc107">── Bridge</span>
    </div>
    """, unsafe_allow_html=True)

    # Fallback manual controls — collapsed by default
    with st.expander("⚙️ Manual Controls (backup if canvas click doesn't register)"):
        tl2 = st.session_state.tool
        nl  = list(grid.graph.nodes())
        if tl2 in ('house','pole'):
            c1,c2 = st.columns(2)
            with c1: px = st.number_input("X",0,780,390,10,key='px')
            with c2: py = st.number_input("Y",0,520,260,10,key='py')
            if st.button(f"Place {tl2.capitalize()}",key='mp'):
                nid,msg = grid.add_node(px,py,tl2)
                st.toast(f"{'✅ Placed '+nid if nid else '❌ '+msg}")
                st.rerun()
        elif tl2=='wire':
            c1,c2=st.columns(2)
            with c1: wa=st.selectbox("From",nl,key='wa')
            with c2: wb=st.selectbox("To",[n for n in nl if n!=wa],key='wb')
            if st.button("Connect Wire",key='mw'):
                ok,msg=grid.add_wire(wa,wb)
                st.toast(f"{'✅' if ok else '❌'} {msg}")
                st.rerun()
        elif tl2=='remove':
            rem=[n for n in nl if n!='substation']
            if rem:
                rn=st.selectbox("Node",rem,key='rn')
                if st.button("Remove",key='mr'):
                    ok,msg=grid.remove_node(rn)
                    st.toast(f"{'✅' if ok else '❌'} {msg}")
                    st.rerun()
        elif tl2=='rmwire':
            eds=list(grid.graph.edges())
            if eds:
                lbs=[f"{a} ↔ {b}" for a,b in eds]
                sel=st.selectbox("Wire",lbs,key='rw')
                if st.button("Remove Wire",key='mrw'):
                    idx=lbs.index(sel)
                    ok,msg=grid.remove_wire(*eds[idx])
                    st.toast(f"{'✅' if ok else '❌'} {msg}")
                    st.rerun()

# ═══════════════════════════════════════════════
# RIGHT PANEL
# ═══════════════════════════════════════════════
with right:
    load_pct = (grid.get_total_load()/grid.get_capacity())*100
    powered  = grid.get_powered_houses()
    total_h  = grid.get_total_houses()
    score    = grid.get_reliability_score()
    orphans  = grid.get_orphan_nodes()

    st.markdown('<p class="sec-head">📡 Live Status</p>', unsafe_allow_html=True)
    st.markdown(f"""
    <div class="score-wrap">
      <div class="score-label">Reliability Score</div>
      <div class="score-num">{score}/100</div>
      <div class="score-bar-bg"><div class="score-bar" style="width:{score}%"></div></div>
    </div>
    <div style="display:flex;gap:8px;margin-bottom:8px;">
      <div class="metric-card"><div class="metric-val">{load_pct:.0f}%</div><div class="metric-lbl">Load</div></div>
      <div class="metric-card"><div class="metric-val">{powered}/{total_h}</div><div class="metric-lbl">Houses</div></div>
    </div>
    <div style="display:flex;gap:8px;margin-bottom:8px;">
      <div class="metric-card"><div class="metric-val">{grid.get_total_load()*1000:.1f}</div><div class="metric-lbl">kW Total</div></div>
      <div class="metric-card"><div class="metric-val">{len(orphans)}</div><div class="metric-lbl">Offline</div></div>
    </div>
    """, unsafe_allow_html=True)

    if load_pct > 100:
        st.markdown('<div class="alert-danger">🔴 OVERLOAD — Cascade risk!</div>', unsafe_allow_html=True)
    elif load_pct > 80:
        st.markdown('<div class="alert-warn">🟠 High load — near capacity.</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="alert-success">🟢 Grid operating normally.</div>', unsafe_allow_html=True)

    if orphans:
        st.markdown(f'<div class="alert-warn">⚠️ {len(orphans)} unpowered:<br>'+'<br>'.join(f'• {o}' for o in orphans)+'</div>', unsafe_allow_html=True)

    if st.session_state.show_analysis:
        st.markdown('<p class="sec-head">🔍 Analysis</p>', unsafe_allow_html=True)
        aps = grid.get_articulation_points()
        brs = grid.get_bridges()
        if aps:
            st.markdown(f'<div class="alert-danger"><b>⚠️ {len(aps)} Critical Node(s):</b><br>'+'<br>'.join(f'• {a}' for a in aps)+'<br><small>Removing disconnects the grid.</small></div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="alert-success">✅ No single points of failure.</div>', unsafe_allow_html=True)
        if brs:
            st.markdown(f'<div class="alert-warn"><b>🌉 {len(brs)} Bridge(s):</b><br>'+'<br>'.join(f'• {b[0]} ↔ {b[1]}' for b in brs)+'</div>', unsafe_allow_html=True)
        if grid.has_cycles():
            st.markdown('<div class="alert-success">🔁 Redundant paths — resilient!</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════
# DISASTER LOG
# ═══════════════════════════════════════════════
if st.session_state.sim_log:
    st.markdown('<p class="sec-head">📟 Event Log</p>', unsafe_allow_html=True)
    st.markdown(f'<div class="log-box">{"<br>".join(st.session_state.sim_log)}</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════
# RISK REPORT
# ═══════════════════════════════════════════════
st.markdown('<p class="sec-head">📊 Risk Ranking Report</p>', unsafe_allow_html=True)
report = generate_risk_report(grid)
if report:
    st.dataframe(pd.DataFrame(report), use_container_width=True, hide_index=True,
                 column_config={"Risk Level":st.column_config.TextColumn("Risk Level"),
                                "Risk Score":st.column_config.NumberColumn("Risk Score",format="%.1f")})
else:
    st.markdown('<div class="alert-info">Add nodes and wires to see the risk report.</div>', unsafe_allow_html=True)
