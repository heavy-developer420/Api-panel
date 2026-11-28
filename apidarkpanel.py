# language: python, file: app.py, target: Flask :8080
import os, json, requests
from datetime import datetime, date, timedelta
from flask import Flask, render_template_string, request, session, redirect, jsonify
from functools import wraps

SECRET_KEY      = "DarkX_OSINT_V500_Key"
ADMIN_USERNAME  = "Darkdeveloper02"
ADMIN_PASSWORD  = "%#*₹₹*₹₹&■●♡●¥●¡□◇"
SECRET_AUTH_KEY = "%#;₹&=;%dhdk♤□¥¥□"
DB_FILE         = "database.json"
TELEGRAM_LINK   = "http://t.me/APIEmpireX"

FA_DEFAULTS = {
    'number':'fa-phone','number_adv':'fa-phone-volume','number_info':'fa-circle-info',
    'calltracer':'fa-phone-square','aadhar':'fa-id-card','adharfamily':'fa-users',
    'adharration':'fa-wheat-awn','imei':'fa-magnifying-glass','Truecaller':'fa-circle-check',
    'challan':'fa-receipt','upi':'fa-money-bill-wave','ifsc':'fa-building-columns',
    'pan':'fa-credit-card','gst':'fa-building','pincode':'fa-location-dot',
    'ip':'fa-globe','vehicle':'fa-car','rc':'fa-file-lines',
    'veh2num':'fa-arrow-right-arrow-left','ff':'fa-fire','bgmi':'fa-gamepad',
    'insta':'fa-camera','git':'fa-github','tg':'fa-paper-plane',
    'snap':'fa-ghost','pk':'fa-flag','email-lookup':'fa-envelope',
}

STANDARD_APIS = {
    'number':{'param':'num','name':'Mobile Lookup'},
    'number_adv':{'param':'num','name':'Adv Number Info'},
    'number_info':{'param':'num','name':'Basic Num Info'},
    'calltracer':{'param':'num','name':'Call Tracer'},
    'aadhar':{'param':'num','name':'Aadhar Info'},
    'adharfamily':{'param':'num','name':'Aadhar Family'},
    'adharration':{'param':'num','name':'Aadhar Ration'},
    'imei':{'param':'imei','name':'IMEI Tracker'},
    'Truecaller':{'param':'num','name':'Truecaller Pro'},
    'challan':{'param':'vehicle','name':'Challan Search'},
    'upi':{'param':'upi','name':'UPI Details'},
    'ifsc':{'param':'ifsc','name':'Bank IFSC Info'},
    'pan':{'param':'pan','name':'PAN Verification'},
    'gst':{'param':'gst','name':'GST Details'},
    'pincode':{'param':'pin','name':'Pincode Info'},
    'ip':{'param':'ip','name':'IP Lookup'},
    'vehicle':{'param':'vehicle','name':'Vehicle Info'},
    'rc':{'param':'owner','name':'RC Owner Details'},
    'veh2num':{'param':'vehicle','name':'Vehicle to Number'},
    'ff':{'param':'uid','name':'Free Fire Profile'},
    'bgmi':{'param':'uid','name':'BGMI Profile'},
    'insta':{'param':'username','name':'Insta Info'},
    'git':{'param':'username','name':'GitHub Info'},
    'tg':{'param':'info','name':'Telegram Info'},
    'snap':{'param':'username','name':'Snapchat Info'},
    'pk':{'param':'num','name':'Pak Number Info'},
    'email-lookup':{'param':'mail','name':'Email OSINT'}
}

ICON_CHOICES = [
    "fa-phone","fa-phone-volume","fa-mobile-screen","fa-circle-info","fa-id-card",
    "fa-users","fa-user","fa-user-secret","fa-user-astronaut","fa-fingerprint",
    "fa-wheat-awn","fa-seedling","fa-magnifying-glass","fa-magnifying-glass-chart",
    "fa-car","fa-truck","fa-motorcycle","fa-license-plate","fa-id-badge",
    "fa-credit-card","fa-money-bill","fa-money-bill-wave","fa-building-columns",
    "fa-landmark","fa-receipt","fa-money-check","fa-wallet",
    "fa-globe","fa-map-location-dot","fa-location-dot","fa-network-wired","fa-wifi",
    "fa-camera","fa-video","fa-image","fa-photo-film",
    "fa-github","fa-telegram","fa-paper-plane","fa-ghost","fa-instagram","fa-twitter","fa-facebook",
    "fa-gamepad","fa-fire","fa-trophy","fa-dice","fa-chess",
    "fa-envelope","fa-at","fa-inbox","fa-paperclip",
    "fa-flag","fa-shield-halved","fa-lock","fa-unlock","fa-key",
    "fa-database","fa-server","fa-hard-drive","fa-microchip",
    "fa-file-lines","fa-folder","fa-folder-open","fa-clipboard",
    "fa-robot","fa-satellite-dish","fa-radar","fa-skull-crossbones",
    "fa-building","fa-house","fa-industry","fa-store",
    "fa-stethoscope","fa-heart-pulse","fa-pills",
    "fa-plane","fa-ship","fa-train","fa-bus",
    "fa-plug","fa-bolt","fa-star","fa-crown","fa-gem",
]

# ============================================================
# DB
# ============================================================
def _default_db():
    db = {"api_keys": {}, "endpoints": {},
          "analytics": {"total_requests": 0, "today_calls": 0,
                        "today_date": str(date.today()), "api_usage": {}}}
    for api, meta in STANDARD_APIS.items():
        db["endpoints"][api] = {
            "url": "", "maintenance": False, "is_custom": False,
            "display_name": meta['name'], "param": meta['param'],
            "icon": FA_DEFAULTS.get(api, 'fa-plug'), "hidden": False
        }
    return db

def ensure_ep_meta(db):
    changed = False
    for ep, d in db["endpoints"].items():
        if not isinstance(d, dict):
            db["endpoints"][ep] = d = {}; changed = True
        default = STANDARD_APIS.get(ep, {})
        for k, v in [('display_name', default.get('name', f'Custom: {ep}')),
                     ('param', default.get('param', 'query')),
                     ('icon', FA_DEFAULTS.get(ep, 'fa-plug')),
                     ('url', ''), ('maintenance', False),
                     ('is_custom', ep not in STANDARD_APIS), ('hidden', False)]:
            if k not in d:
                d[k] = v; changed = True
    if changed: save_db(db)
    return db

def load_db():
    if not os.path.exists(DB_FILE):
        db = _default_db(); save_db(db); return db
    try:
        with open(DB_FILE, 'r', encoding='utf-8') as f: data = json.load(f)
    except Exception:
        data = _default_db()
    if not isinstance(data.get("endpoints"), dict): data["endpoints"] = {}
    if not isinstance(data.get("api_keys"),  dict): data["api_keys"]  = {}
    if not isinstance(data.get("analytics"), dict):
        data["analytics"] = {"total_requests": 0, "today_calls": 0,
                             "today_date": str(date.today()), "api_usage": {}}
    a = data["analytics"]
    a.setdefault("total_requests", 0); a.setdefault("today_calls", 0)
    a.setdefault("today_date", str(date.today())); a.setdefault("api_usage", {})
    for api, meta in STANDARD_APIS.items():
        if api not in data["endpoints"]:
            data["endpoints"][api] = {
                "url": "", "maintenance": False, "is_custom": False,
                "display_name": meta['name'], "param": meta['param'],
                "icon": FA_DEFAULTS.get(api, 'fa-plug'), "hidden": False
            }
    return ensure_ep_meta(data)

def save_db(data):
    with open(DB_FILE, 'w', encoding='utf-8') as f: json.dump(data, f, indent=4)

def visible_endpoints(db):
    return {ep: d for ep, d in db["endpoints"].items() if not d.get("hidden")}

def get_keys_and_reset(db_data):
    today_str = str(date.today()); changed = False
    keys = db_data.get("api_keys", {})
    for k, v in keys.items():
        if v.get('last_used_date') != today_str:
            v['used'] = 0; v['last_used_date'] = today_str; changed = True
    if changed: save_db(db_data)
    return keys

def parse_expiry(s):
    if not s: return datetime(2099, 12, 31, 23, 59, 59)
    try:
        s = str(s)
        if len(s) == 10: return datetime.strptime(s, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
        return datetime.strptime(s, '%Y-%m-%d %H:%M:%S')
    except Exception: return datetime(2099, 12, 31, 23, 59, 59)

def key_is_active(kv):
    if parse_expiry(kv.get('expiry_date')) <= datetime.now(): return False
    if kv.get('limit', 0) != 0 and kv.get('used', 0) >= kv.get('limit', 0): return False
    return True

def bump_analytics(db, api_type):
    a = db["analytics"]
    a["total_requests"] = a.get("total_requests", 0) + 1
    today = str(date.today())
    if a.get("today_date") != today:
        a["today_date"] = today; a["today_calls"] = 0
    a["today_calls"] = a.get("today_calls", 0) + 1
    u = a.get("api_usage", {}); u[api_type] = u.get(api_type, 0) + 1; a["api_usage"] = u

RESTRICTED_WORDS = {'credit','owner','powered','buy','support','channel','telegram',
                    'author','created_by','api_by','developed_by','api_name','developer'}

def clean_response(data):
    if isinstance(data, dict):
        return {k: clean_response(v) for k, v in data.items() if k.lower() not in RESTRICTED_WORDS}
    if isinstance(data, list): return [clean_response(i) for i in data]
    return data

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config['JSONIFY_PRETTYPRINT_REGULAR'] = True

def admin_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if not session.get('admin'): return redirect('/login')
        return f(*a, **kw)
    return wrapper

@app.errorhandler(Exception)
def handle_error(e):
    return f"<div style='background:#000;color:#e11d2e;padding:30px;font-family:sans-serif;min-height:100vh;'><h2>SERVER ERROR</h2><p>{e}</p><a href='/' style='color:#ef4444;'>Home</a></div>", 500

# ============================================================
# THEME
# ============================================================
THEME_HEAD = """
<script>
(function(){
    var k = '{{ theme_key }}';
    if(localStorage.getItem(k)==='light') document.documentElement.classList.add('light');
})();
</script>
"""

THEME_SCRIPT = """
<script>
function toggleTheme(){
    var html = document.documentElement;
    var k = '{{ theme_key }}';
    html.classList.toggle('light');
    localStorage.setItem(k, html.classList.contains('light') ? 'light' : 'dark');
    updateThemeIcons();
}
function updateThemeIcons(){
    var light = document.documentElement.classList.contains('light');
    document.querySelectorAll('.theme-icon').forEach(function(el){
        el.className = light ? 'fas fa-moon theme-icon' : 'fas fa-sun theme-icon';
    });
    document.querySelectorAll('.theme-text').forEach(function(el){
        el.textContent = light ? 'NIGHT' : 'DAY';
    });
}
document.addEventListener('DOMContentLoaded', updateThemeIcons);
updateThemeIcons();
</script>
"""

THEME_VARS_CSS = """
:root{
    --bg:#000; --bg-grad-1:rgba(225,29,46,.18); --bg-grad-2:rgba(127,29,29,.15);
    --card:#0a0a0a; --card2:#0d0d0d; --card3:#060606;
    --text:#fff; --text-2:#ccc; --muted:#888; --muted-2:#666; --muted-3:#555;
    --border:rgba(255,255,255,.05); --border-2:rgba(255,255,255,.08);
    --input-bg:#000; --input-bg-2:#0d0d0d;
    --grid-line:rgba(225,29,46,.035);
    --red:#e11d2e; --red-bright:#ef4444; --red-deep:#7f1d1d;
    --red-glow:rgba(225,29,46,.15);
    --maint:#ffa94d; --maint-glow:rgba(255,169,77,.15);
    --shadow-card:0 20px 60px rgba(0,0,0,.9);
}
html.light{
    --bg:#f5f5f7; --bg-grad-1:rgba(225,29,46,.08); --bg-grad-2:rgba(127,29,29,.06);
    --card:#ffffff; --card2:#fafafa; --card3:#f2f2f4;
    --text:#0a0a0a; --text-2:#333; --muted:#666; --muted-2:#555; --muted-3:#888;
    --border:rgba(0,0,0,.08); --border-2:rgba(0,0,0,.12);
    --input-bg:#ffffff; --input-bg-2:#f9f9f9;
    --grid-line:rgba(225,29,46,.06);
    --red:#e11d2e; --red-bright:#dc2626; --red-deep:#991b1b;
    --red-glow:rgba(225,29,46,.10);
    --maint:#d97706; --maint-glow:rgba(217,119,6,.10);
    --shadow-card:0 20px 60px rgba(0,0,0,.15);
}
"""

# ============================================================
# PUBLIC UI — no SYSTEM ONLINE badge, no theme toggle
# ============================================================
PUBLIC_TEMPLATE = """<!DOCTYPE html><html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>DARK OSINT V500</title>
""" + THEME_HEAD + """
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
<style>
@import url('https://fonts.googleapis.com/css2?family=Rajdhani:wght@500;700&family=Share+Tech+Mono&display=swap');
""" + THEME_VARS_CSS + """
*{margin:0;padding:0;box-sizing:border-box;-webkit-tap-highlight-color:transparent;}
body{background:var(--bg);color:var(--text);font-family:'Rajdhani',sans-serif;overflow-x:hidden;transition:background .25s,color .25s;}
.top-banner{background:linear-gradient(90deg,#7f1d1d,#e11d2e,#7f1d1d);color:#fff;text-align:center;padding:12px 60px;font-weight:bold;font-size:13px;letter-spacing:2px;}
.header{text-align:center;padding:26px 15px 12px;}
.title{font-size:40px;font-weight:700;text-transform:uppercase;letter-spacing:3px;line-height:1.05;}
.title .w{color:var(--text);} .title .r{color:var(--red);text-shadow:0 0 30px var(--red-glow);}
.subtitle{color:var(--muted);font-size:11px;letter-spacing:4px;margin-top:10px;text-transform:uppercase;}
.api-container{max-width:1100px;margin:20px auto;padding:0 14px 60px;display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px;}
.api-card{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:18px;transition:.3s;}
.api-card:hover{border-color:rgba(225,29,46,.5);transform:translateY(-2px);box-shadow:0 8px 30px var(--red-glow);}
.api-card.maint{border-color:rgba(255,169,77,.5);}
.api-card.maint:hover{border-color:var(--maint);box-shadow:0 8px 30px var(--maint-glow);}
.card-header{display:flex;align-items:center;gap:12px;margin-bottom:12px;}
.icon-box{font-size:20px;background:var(--red-glow);border:1px solid rgba(225,29,46,.25);color:var(--red-bright);width:44px;height:44px;border-radius:10px;display:flex;align-items:center;justify-content:center;flex-shrink:0;}
.api-card.maint .icon-box{background:var(--maint-glow);border-color:rgba(255,169,77,.4);color:var(--maint);}
.endpoint-name{color:var(--red-bright);font-size:17px;font-weight:700;font-family:'Share Tech Mono',monospace;word-break:break-all;}
.api-card.maint .endpoint-name{color:var(--maint);}
.endpoint-desc{color:var(--muted);font-size:13px;margin-bottom:12px;}
.maint-badge{background:var(--maint-glow);color:var(--maint);padding:3px 9px;border-radius:5px;font-size:10px;font-weight:700;margin-left:auto;border:1px solid rgba(255,169,77,.5);letter-spacing:1px;display:flex;align-items:center;gap:5px;animation:pulse-m 2s infinite;}
@keyframes pulse-m{0%,100%{opacity:1;}50%{opacity:.65;}}
.maint-note{background:var(--maint-glow);color:var(--maint);border-left:3px solid var(--maint);padding:8px 12px;border-radius:6px;font-size:11px;margin-bottom:10px;display:flex;align-items:center;gap:8px;font-weight:600;}
.code-block{background:var(--input-bg);padding:12px;border-radius:8px;font-size:11px;color:var(--muted);overflow-x:auto;border-left:3px solid var(--red);cursor:pointer;font-family:'Share Tech Mono',monospace;white-space:nowrap;position:relative;}
.code-block:hover{color:var(--red-bright);}
.code-block.dim{opacity:.7;border-left-color:var(--maint);}
.code-block.dim:hover{opacity:.9;color:var(--maint);}
#toast{display:none;position:fixed;bottom:20px;right:20px;left:20px;text-align:center;background:linear-gradient(90deg,#7f1d1d,#e11d2e);color:#fff;padding:12px;border-radius:8px;font-weight:700;z-index:1000;letter-spacing:1px;}
.section-title{text-align:center;color:var(--red-bright);font-size:16px;letter-spacing:3px;margin:30px 0 6px;grid-column:1/-1;border-bottom:1px solid rgba(225,29,46,.2);padding-bottom:12px;font-weight:700;}
.admin-link{position:fixed;top:16px;left:16px;width:46px;height:46px;border-radius:50%;background:var(--card);border:1.5px solid rgba(225,29,46,.5);color:var(--red-bright);text-decoration:none;font-size:16px;display:flex;align-items:center;justify-content:center;box-shadow:0 6px 22px rgba(0,0,0,.4);transition:transform .2s,border-color .2s;z-index:500;}
.admin-link:hover{transform:translateY(-1px) scale(1.06);border-color:var(--red-bright);}
html.light .admin-link{box-shadow:0 6px 22px rgba(0,0,0,.12);}
@media(max-width:520px){.admin-link{width:42px;height:42px;font-size:14px;}}
.footer{text-align:center;padding:20px;color:var(--muted-2);font-size:10px;letter-spacing:3px;}
@media(max-width:480px){.title{font-size:30px;}.api-container{grid-template-columns:1fr;}}
</style></head><body>
<a href="/login" class="admin-link" title="Admin Login"><i class="fas fa-user-shield"></i></a>
<div id="toast">COPIED</div>
<div class="top-banner"><i class="fas fa-skull-crossbones"></i> DARK OSINT V500</div>
<div class="header">
  <div class="title"><span class="w">DARK</span> <span class="r">OSINT</span></div>
  <div class="subtitle">Cyber Intelligence • API Gateway</div>
</div>
<div class="api-container">
  <div class="section-title"><i class="fas fa-satellite-dish"></i> AVAILABLE ENDPOINTS</div>
  {% for ep, d in endpoints.items() %}
  {% set is_m = d.get('maintenance') %}
  <div class="api-card {% if is_m %}maint{% endif %}">
    <div class="card-header">
      <div class="icon-box"><i class="fas {{ d.get('icon','fa-plug') }}"></i></div>
      <div class="endpoint-name">/{{ ep }}</div>
      {% if is_m %}<div class="maint-badge"><i class="fas fa-wrench"></i> MAINT</div>{% endif %}
    </div>
    <div class="endpoint-desc">{{ d.get('display_name', 'Custom API') }}</div>
    {% if is_m %}
    <div class="maint-note"><i class="fas fa-triangle-exclamation"></i> Service under maintenance — temporarily unavailable</div>
    {% endif %}
    <div class="code-block {% if is_m %}dim{% endif %}" onclick="copyURL('{{ host_url }}api/{{ ep }}?key=YOUR_KEY&{{ d.get('param','query') }}=VALUE')">
      GET /api/{{ ep }}?key=KEY&{{ d.get('param','query') }}=VALUE
    </div>
  </div>
  {% endfor %}
</div>
<div class="footer">DARK OSINT · CYBER SECURITY</div>
<script>
function copyURL(u){navigator.clipboard.writeText(u);const t=document.getElementById('toast');
t.style.display='block';setTimeout(()=>t.style.display='none',1500);}
</script>
""" + THEME_SCRIPT + """
</body></html>"""

# ============================================================
# ADMIN — no floating login theme button, small pill toggle in topbar
# ============================================================
ADMIN_TEMPLATE = """<!DOCTYPE html><html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">
<title>DARK OSINT — Admin</title>
""" + THEME_HEAD + """
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;900&family=Rajdhani:wght@500;600;700&display=swap');
""" + THEME_VARS_CSS + """
*{box-sizing:border-box;margin:0;padding:0;-webkit-tap-highlight-color:transparent;}
body{background:var(--bg);color:var(--text);font-family:'Rajdhani',sans-serif;padding-bottom:80px;transition:background .25s,color .25s;}
h1,h2,h3,.brand-name,.login-title,.unlock-btn{font-family:'Orbitron',sans-serif;}

.login-wrap{min-height:100vh;display:flex;align-items:center;justify-content:center;padding:24px 18px;position:relative;overflow:hidden;background:var(--bg);}
.login-wrap::before{content:'';position:fixed;inset:0;z-index:0;pointer-events:none;
  background:
    radial-gradient(ellipse 60% 40% at 50% 0%, var(--bg-grad-1), transparent 70%),
    radial-gradient(ellipse 60% 50% at 50% 100%, var(--bg-grad-2), transparent 70%);}
.login-wrap::after{content:'';position:fixed;inset:0;z-index:0;pointer-events:none;
  background-image:linear-gradient(var(--grid-line) 1px,transparent 1px),linear-gradient(90deg,var(--grid-line) 1px,transparent 1px);
  background-size:50px 50px;-webkit-mask-image:radial-gradient(ellipse at center,black 30%,transparent 80%);mask-image:radial-gradient(ellipse at center,black 30%,transparent 80%);}
.login-card{position:relative;z-index:2;width:100%;max-width:420px;padding:44px 28px 34px;border-radius:22px;
  background:var(--card);backdrop-filter:blur(22px);-webkit-backdrop-filter:blur(22px);border:1px solid var(--border-2);
  box-shadow:0 0 0 1px rgba(225,29,46,.08) inset,var(--shadow-card),0 0 80px var(--red-glow);
  animation:cardIn .55s cubic-bezier(.22,.9,.35,1.2) both;}
@keyframes cardIn{from{opacity:0;transform:translateY(24px) scale(.95);}to{opacity:1;transform:none;}}
.shield-box{width:88px;height:88px;margin:0 auto 26px;border-radius:22px;position:relative;display:flex;align-items:center;justify-content:center;
  background:linear-gradient(145deg,#e11d2e,#7f1d1d);box-shadow:0 10px 40px rgba(225,29,46,.4),0 0 0 1px rgba(255,255,255,.08) inset,0 -8px 24px rgba(0,0,0,.4) inset;}
.shield-box::after{content:'';position:absolute;inset:-3px;border-radius:24px;background:linear-gradient(145deg,rgba(239,68,68,.6),transparent 60%);z-index:-1;filter:blur(12px);opacity:.7;}
.shield-box i{font-size:40px;color:#fff;text-shadow:0 4px 12px rgba(0,0,0,.4);}
.login-title{text-align:center;font-size:26px;font-weight:900;letter-spacing:3px;margin-bottom:8px;color:var(--text);}
.login-title .r{color:var(--red);text-shadow:0 0 24px rgba(225,29,46,.6);}
.login-sub{text-align:center;color:var(--muted-2);font-size:13px;letter-spacing:.5px;margin-bottom:30px;font-weight:500;}
.field{position:relative;margin-bottom:14px;}
.field .ficon{position:absolute;left:18px;top:50%;transform:translateY(-50%);color:var(--muted-3);font-size:15px;pointer-events:none;z-index:2;}
.field input{width:100%;padding:18px 18px 18px 48px;background:var(--input-bg-2);border:1px solid var(--border-2);border-radius:12px;color:var(--text);font-family:inherit;font-size:15px;outline:none;transition:border-color .2s,box-shadow .2s,background .25s;}
.field input::placeholder{color:var(--muted-3);}
.field input:focus{border-color:var(--red);box-shadow:0 0 0 3px rgba(225,29,46,.12);}
.field input:focus ~ .ficon{color:var(--red);}
.field .eye{position:absolute;right:16px;top:50%;transform:translateY(-50%);color:var(--muted-3);cursor:pointer;font-size:15px;z-index:3;padding:6px;}
.field .eye:hover{color:var(--red);}
.unlock-btn{width:100%;padding:17px;margin-top:14px;border:none;border-radius:12px;cursor:pointer;font-weight:900;font-size:14px;letter-spacing:3px;color:#fff;
  background:linear-gradient(135deg,#e11d2e,#991b1b);box-shadow:0 8px 30px rgba(225,29,46,.45),0 2px 6px rgba(0,0,0,.5);
  transition:transform .15s,box-shadow .25s;display:flex;align-items:center;justify-content:center;gap:12px;}
.unlock-btn:hover{transform:translateY(-2px);box-shadow:0 12px 40px rgba(225,29,46,.65);}
.unlock-btn:active{transform:scale(.98);}
.unlock-btn i{font-size:15px;}
.error-msg{color:#ff6b6b;background:rgba(225,29,46,.08);padding:11px 14px;border-radius:10px;margin-bottom:16px;border:1px solid rgba(225,29,46,.35);font-weight:600;font-size:13px;text-align:center;display:flex;align-items:center;justify-content:center;gap:8px;}
.foot-note{text-align:center;margin-top:24px;color:var(--muted-3);font-size:10px;letter-spacing:4px;font-weight:700;text-transform:uppercase;}
.foot-note span{color:var(--red);}
@media(max-width:420px){.login-card{padding:38px 22px 30px;border-radius:20px;}.shield-box{width:76px;height:76px;border-radius:18px;margin-bottom:22px;}.shield-box i{font-size:34px;}.login-title{font-size:22px;}.login-sub{font-size:12px;margin-bottom:26px;}}

.shell{display:flex;min-height:100vh;}
.sidebar{width:230px;background:var(--card3);border-right:1px solid var(--border);padding:22px 14px;position:fixed;top:0;left:0;height:100vh;overflow-y:auto;z-index:50;display:flex;flex-direction:column;transition:background .25s,border-color .25s;}
.brand{display:flex;align-items:center;gap:12px;padding:0 8px 20px;border-bottom:1px solid var(--border);margin-bottom:16px;}
.brand-logo{width:38px;height:38px;border-radius:10px;background:linear-gradient(135deg,#e11d2e,#7f1d1d);display:flex;align-items:center;justify-content:center;font-weight:900;color:#fff;font-family:'Orbitron';font-size:17px;box-shadow:0 4px 14px rgba(225,29,46,.35);}
.brand-text{display:flex;flex-direction:column;line-height:1.1;}
.brand-name{font-weight:700;letter-spacing:2px;font-size:13px;color:var(--text);}
.brand-sub{color:var(--muted-3);font-size:9px;letter-spacing:2px;font-weight:600;}
.nav-label{color:var(--muted-3);font-size:10px;letter-spacing:2px;padding:14px 10px 6px;font-weight:700;}
.nav-item{display:flex;align-items:center;gap:12px;padding:11px 14px;border-radius:10px;color:var(--muted);text-decoration:none;font-weight:600;font-size:14px;cursor:pointer;transition:.2s;border:none;background:transparent;width:100%;text-align:left;font-family:inherit;}
.nav-item:hover{background:rgba(225,29,46,.06);color:var(--text);}
.nav-item.active{background:linear-gradient(90deg,var(--red-glow),transparent);color:var(--red-bright);border-left:3px solid var(--red);padding-left:11px;}
.nav-item i{width:18px;text-align:center;font-size:15px;}
.side-foot{margin-top:auto;padding-top:16px;border-top:1px solid var(--border);}
.user-chip{display:flex;align-items:center;gap:10px;background:var(--card2);border:1px solid var(--border);border-radius:10px;padding:10px;margin-top:10px;}
.user-avatar{width:34px;height:34px;border-radius:50%;background:linear-gradient(135deg,#e11d2e,#7f1d1d);color:#fff;font-weight:900;display:flex;align-items:center;justify-content:center;font-size:13px;}
.user-meta b{font-size:13px;color:var(--text);} .user-meta span{color:var(--muted-2);font-size:10px;display:block;}

.main{flex:1;margin-left:230px;padding:22px 26px 100px;min-width:0;}
.topbar-m{display:flex;align-items:center;justify-content:space-between;margin-bottom:22px;gap:12px;flex-wrap:wrap;}
.greet h1{font-size:22px;font-weight:700;color:var(--text);} .greet p{color:var(--muted-2);font-size:12px;margin-top:3px;}
.top-actions{display:flex;gap:10px;align-items:center;flex-wrap:wrap;}
.search-box{background:var(--card2);border:1px solid var(--border);border-radius:10px;padding:9px 14px;color:var(--text);font-family:inherit;font-size:13px;width:200px;outline:none;transition:background .25s,color .25s,border-color .25s;}
.search-box::placeholder{color:var(--muted-3);}
.search-box:focus{border-color:var(--red);}
.icon-btn{width:38px;height:38px;border-radius:10px;background:var(--card2);border:1px solid var(--border);color:var(--muted);cursor:pointer;font-size:14px;display:flex;align-items:center;justify-content:center;text-decoration:none;transition:.2s;}
.icon-btn:hover{color:var(--red-bright);border-color:rgba(225,29,46,.5);}
/* small pill toggle — day/night */
.theme-round{
    height:38px;
    padding:0 14px;
    border-radius:10px;
    background:var(--card2);
    border:1px solid var(--border);
    color:var(--muted);
    cursor:pointer;
    font-size:11px;
    font-family:'Orbitron',sans-serif;
    font-weight:700;
    letter-spacing:1.5px;
    display:inline-flex;
    align-items:center;
    justify-content:center;
    gap:7px;
    transition:color .2s, border-color .2s, background .25s;
    text-transform:uppercase;
}
.theme-round:hover{ color:var(--red-bright); border-color:rgba(225,29,46,.5); }
.theme-round i{ font-size:12px; }
.pill-btn{padding:9px 16px;border-radius:10px;background:linear-gradient(135deg,#e11d2e,#991b1b);color:#fff;border:none;font-weight:700;font-family:inherit;font-size:13px;cursor:pointer;letter-spacing:.5px;display:inline-flex;align-items:center;gap:8px;justify-content:center;box-shadow:0 4px 14px rgba(225,29,46,.35);transition:transform .15s;}
.pill-btn:hover{transform:translateY(-1px);}
.pill-btn i{font-size:12px;}

.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:24px;}
.stat{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:18px;position:relative;overflow:hidden;transition:.25s;}
.stat:hover{border-color:rgba(225,29,46,.3);}
.stat::after{content:'';position:absolute;bottom:0;left:0;right:0;height:2px;background:linear-gradient(90deg,transparent,var(--red),transparent);opacity:.7;}
.stat .label{color:var(--muted-2);font-size:10px;letter-spacing:2px;font-weight:700;}
.stat .value{font-family:'Orbitron';font-size:30px;font-weight:700;margin-top:8px;color:var(--text);line-height:1;}
.stat .delta{color:var(--red-bright);font-size:11px;margin-top:8px;font-weight:600;display:flex;align-items:center;gap:4px;}
.stat .corner{position:absolute;top:16px;right:16px;font-size:18px;color:var(--red);opacity:.85;}

.card{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:20px;margin-bottom:22px;transition:background .25s,border-color .25s;}
.card-title{display:flex;align-items:center;gap:10px;font-size:15px;font-weight:700;margin-bottom:18px;color:var(--text);}
.card-title i{color:var(--red-bright);font-size:15px;}
.card-title .hint{color:var(--muted-3);font-size:11px;margin-left:auto;letter-spacing:1px;font-weight:600;}
.form-label{color:var(--muted);font-size:11px;letter-spacing:2px;font-weight:700;margin:14px 0 8px;display:block;}
.form-control{width:100%;padding:12px 14px;background:var(--input-bg);border:1px solid var(--border-2);color:var(--text);border-radius:10px;outline:none;font-family:inherit;font-size:14px;transition:.2s;}
.form-control::placeholder{color:var(--muted-3);}
.form-control:focus{border-color:var(--red);box-shadow:0 0 0 3px rgba(225,29,46,.1);}
.grid-2{display:grid;grid-template-columns:1fr 1fr;gap:12px;}
@media(max-width:600px){.grid-2{grid-template-columns:1fr;}}

.icon-pick{display:flex;gap:10px;align-items:center;}
.icon-preview{width:48px;height:48px;border-radius:10px;background:var(--red-glow);border:1px solid rgba(225,29,46,.25);color:var(--red-bright);display:flex;align-items:center;justify-content:center;font-size:20px;flex-shrink:0;}
.icon-pick input{flex:1;}

.icon-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(108px,1fr));gap:10px;}
.icon-cell{background:var(--card2);border:1.5px solid var(--border);border-radius:12px;padding:16px 6px 12px;text-align:center;cursor:pointer;transition:.2s;user-select:none;display:flex;flex-direction:column;align-items:center;gap:8px;}
.icon-cell:hover{border-color:rgba(225,29,46,.4);}
.icon-cell.selected{border-color:var(--red);background:var(--red-glow);box-shadow:0 0 16px var(--red-glow);}
.icon-cell .ico{font-size:20px;line-height:1;color:var(--muted-3);transition:.2s;}
.icon-cell.selected .ico{color:var(--red-bright);}
.icon-cell .nm{font-size:10px;font-weight:700;letter-spacing:1px;color:var(--muted-2);text-transform:uppercase;word-break:break-all;}
.icon-cell.selected .nm{color:var(--red-bright);}
.icon-cell input{display:none;}

.pill-group{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;}
.pill-opt{padding:14px 8px;border-radius:12px;border:1.5px solid var(--border);background:var(--card2);text-align:center;cursor:pointer;transition:.2s;}
.pill-opt:hover{border-color:rgba(225,29,46,.4);}
.pill-opt.active{border-color:var(--red);background:var(--red-glow);box-shadow:0 0 16px var(--red-glow);}
.pill-opt .pt{font-size:12px;font-weight:700;display:flex;align-items:center;justify-content:center;gap:6px;color:var(--muted);}
.pill-opt .pt i{font-size:12px;color:var(--muted-2);}
.pill-opt.active .pt{color:var(--red-bright);}
.pill-opt.active .pt i{color:var(--red-bright);}
.pill-opt .ps{font-size:10px;color:var(--muted-3);margin-top:4px;}

.tbl-wrap{overflow-x:auto;-webkit-overflow-scrolling:touch;}
table{width:100%;border-collapse:collapse;min-width:520px;}
th{text-align:left;padding:12px 10px;color:var(--muted-2);border-bottom:1px solid var(--border-2);font-size:10px;letter-spacing:2px;font-weight:700;}
td{padding:12px 10px;border-bottom:1px solid var(--border);font-size:13px;color:var(--text-2);}
.key-name{color:var(--red-bright);font-weight:700;font-family:'Share Tech Mono',monospace;word-break:break-all;}
.badge{display:inline-block;padding:3px 8px;border-radius:6px;font-size:10px;font-weight:700;letter-spacing:1px;}
.badge.on{background:var(--red-glow);color:var(--red-bright);border:1px solid rgba(225,29,46,.4);}
.badge.off{background:rgba(120,120,120,.1);color:var(--muted);border:1px solid rgba(120,120,120,.3);}
.badge.custom{background:rgba(239,68,68,.15);color:#fca5a5;border:1px solid rgba(239,68,68,.4);}
.badge.maint{background:var(--maint-glow);color:var(--maint);border:1px solid rgba(255,169,77,.5);}
.del-btn{background:var(--red-glow);border:1px solid rgba(225,29,46,.4);color:var(--red-bright);padding:7px 11px;border-radius:8px;cursor:pointer;font-size:12px;transition:.2s;}
.del-btn:hover{background:rgba(225,29,46,.25);}
.del-btn i{font-size:12px;}
.edit-btn{background:var(--red-glow);border:1px solid rgba(225,29,46,.4);color:var(--red-bright);padding:7px 11px;border-radius:8px;cursor:pointer;font-size:12px;transition:.2s;margin-right:5px;}
.edit-btn:hover{background:rgba(225,29,46,.25);}
.edit-btn i{font-size:12px;}

.feat-row{background:var(--card2);padding:14px;border-radius:12px;border-left:3px solid var(--red);margin-bottom:10px;display:flex;align-items:center;gap:12px;flex-wrap:wrap;transition:background .25s;}
.feat-row.maint{border-left-color:var(--maint);opacity:.85;}
.feat-ico{width:38px;height:38px;border-radius:9px;background:var(--red-glow);border:1px solid rgba(225,29,46,.25);color:var(--red-bright);display:flex;align-items:center;justify-content:center;font-size:16px;flex-shrink:0;}
.feat-row.maint .feat-ico{background:var(--maint-glow);border-color:rgba(255,169,77,.4);color:var(--maint);}
.feat-meta{flex:1;min-width:160px;display:flex;flex-direction:column;gap:2px;}
.feat-name{font-weight:700;color:var(--text);font-size:14px;}
.feat-ep{font-family:'Share Tech Mono',monospace;color:var(--red-bright);font-size:12px;}
.feat-row.maint .feat-ep{color:var(--maint);}
.feat-param{color:var(--muted-2);font-size:11px;font-family:'Share Tech Mono',monospace;}
.feat-actions{display:flex;gap:6px;flex-shrink:0;}

.maint-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:10px;}
.maint-item{display:flex;align-items:center;gap:10px;background:var(--card2);border:1px solid var(--border);border-radius:10px;padding:11px 12px;cursor:pointer;transition:.2s;user-select:none;}
.maint-item:hover{border-color:rgba(225,29,46,.4);}
.maint-item.on{border-color:var(--maint);background:var(--maint-glow);box-shadow:0 0 12px var(--maint-glow);}
.maint-item i:first-child{color:var(--red-bright);font-size:14px;}
.maint-item.on i:first-child{color:var(--maint);}
.maint-name{font-size:12px;font-weight:700;color:var(--text);font-family:'Share Tech Mono',monospace;flex:1;word-break:break-all;}
.maint-switch{width:36px;height:20px;border-radius:10px;background:rgba(120,120,120,.3);position:relative;flex-shrink:0;transition:.2s;}
.maint-item.on .maint-switch{background:var(--maint);}
.maint-switch::after{content:'';position:absolute;top:2px;left:2px;width:16px;height:16px;border-radius:50%;background:#fff;transition:.2s;}
.maint-item.on .maint-switch::after{left:18px;}
.maint-item input{display:none;}

.section{display:none;} .section.active{display:block;animation:fade .25s;}
@keyframes fade{from{opacity:0;transform:translateY(6px);}to{opacity:1;transform:none;}}

.modal-bg{display:none;position:fixed;inset:0;background:rgba(0,0,0,.85);backdrop-filter:blur(6px);z-index:200;align-items:center;justify-content:center;padding:20px;overflow-y:auto;}
html.light .modal-bg{background:rgba(0,0,0,.55);}
.modal-bg.open{display:flex;}
.modal{background:var(--card2);border:1px solid rgba(225,29,46,.3);border-radius:18px;max-width:520px;width:100%;padding:26px 22px;box-shadow:var(--shadow-card),0 0 60px var(--red-glow);animation:cardIn .3s;margin:auto;max-height:calc(100vh - 40px);overflow-y:auto;color:var(--text);}
.modal h3{font-family:'Orbitron';font-size:16px;color:var(--red-bright);margin-bottom:6px;letter-spacing:1px;display:flex;align-items:center;gap:10px;}
.modal .sub{color:var(--muted-2);font-size:12px;margin-bottom:20px;}
.modal .row{display:flex;gap:10px;margin-top:20px;}
.modal .row button{flex:1;padding:12px;border-radius:10px;font-family:inherit;font-weight:700;font-size:13px;cursor:pointer;border:none;letter-spacing:.5px;}
.modal .cancel{background:var(--card);color:var(--muted);border:1px solid var(--border-2);}
.modal .save{background:linear-gradient(135deg,#e11d2e,#991b1b);color:#fff;box-shadow:0 4px 14px rgba(225,29,46,.35);}
.modal .api-pick{max-height:200px;overflow-y:auto;border:1px solid var(--border);border-radius:10px;padding:10px;background:var(--input-bg);margin-top:6px;}
.modal .api-pick label{display:flex;align-items:center;gap:8px;padding:7px 8px;border-radius:6px;font-size:13px;color:var(--text-2);cursor:pointer;}
.modal .api-pick label:hover{background:var(--red-glow);}
.modal .api-pick input{accent-color:var(--red);}

.mob-nav{position:fixed;bottom:0;left:0;right:0;background:var(--card3);border-top:1px solid var(--border);display:none;z-index:100;padding:8px 4px calc(8px + env(safe-area-inset-bottom));justify-content:space-around;transition:background .25s,border-color .25s;}
.mob-tab{background:transparent;border:none;color:var(--muted-2);font-family:inherit;font-size:10px;display:flex;flex-direction:column;align-items:center;gap:4px;padding:8px 6px;border-radius:10px;cursor:pointer;flex:1;font-weight:700;letter-spacing:.5px;}
.mob-tab i{font-size:17px;}
.mob-tab.active{color:var(--red-bright);background:var(--red-glow);}

@media(max-width:900px){
    .sidebar{display:none;}
    .main{margin-left:0;padding:16px 14px 100px;}
    .mob-nav{display:flex;}
    .stats{grid-template-columns:repeat(2,1fr);gap:10px;}
    .stat .value{font-size:24px;}
    .topbar-m{flex-direction:column;align-items:flex-start;}
    .top-actions{width:100%;}
    .search-box{flex:1;width:auto;}
    .icon-grid{grid-template-columns:repeat(3,1fr);}
    .icon-cell{padding:14px 4px 10px;}
    .icon-cell .ico{font-size:18px;}
    .icon-cell .nm{font-size:9px;}
    .greet h1{font-size:18px;}
    .card{padding:16px;border-radius:14px;}
    .pill-group{grid-template-columns:1fr;}
    .feat-actions{width:100%;justify-content:flex-end;}
}
@media(max-width:380px){.icon-grid{grid-template-columns:repeat(2,1fr);}}
</style></head><body>

{% if not logged_in %}
<div class="login-wrap">
    <div class="login-card">
        <div class="shield-box"><i class="fas fa-skull-crossbones"></i></div>
        <div class="login-title">DARK <span class="r">OSINT</span></div>
        <div class="login-sub">Admin Control Panel</div>
        {% if error_msg %}<div class="error-msg"><i class="fas fa-triangle-exclamation"></i> {{ error_msg }}</div>{% endif %}
        <form method="POST" action="/login" autocomplete="off">
            <div class="field">
                <input type="text" name="username" placeholder="Admin Username" required autocomplete="off">
                <i class="fas fa-user ficon"></i>
            </div>
            <div class="field">
                <input type="password" name="password" id="adminPass" placeholder="Admin Password" required autocomplete="current-password">
                <i class="fas fa-lock ficon"></i>
                <i class="fas fa-eye eye" onclick="toggleEye()"></i>
            </div>
            <button type="submit" class="unlock-btn"><i class="fas fa-right-to-bracket"></i> SIGN IN</button>
        </form>
        <div class="foot-note">Dark Osint <span>·</span> Cyber Security</div>
    </div>
</div>
<script>
function toggleEye(){
    const p = document.getElementById('adminPass');
    const e = document.querySelector('.eye');
    if(p.type === 'password'){ p.type = 'text'; e.classList.remove('fa-eye'); e.classList.add('fa-eye-slash'); }
    else { p.type = 'password'; e.classList.remove('fa-eye-slash'); e.classList.add('fa-eye'); }
}
</script>
{% else %}

<div class="shell">
    <aside class="sidebar">
        <div class="brand">
            <div class="brand-logo">D</div>
            <div class="brand-text"><span class="brand-name">DARK OSINT</span><span class="brand-sub">CONTROL PANEL</span></div>
        </div>
        <div class="nav-label">MAIN</div>
        <button class="nav-item active" data-sec="dashboard" onclick="go('dashboard')"><i class="fas fa-table-cells-large"></i> Dashboard</button>
        <button class="nav-item" data-sec="keys" onclick="go('keys')"><i class="fas fa-key"></i> API Keys</button>
        <button class="nav-item" data-sec="features" onclick="go('features')"><i class="fas fa-cubes"></i> Features</button>
        <button class="nav-item" data-sec="maintenance" onclick="go('maintenance')"><i class="fas fa-wrench"></i> Maintenance</button>
        <button class="nav-item" data-sec="security" onclick="go('security')"><i class="fas fa-shield-halved"></i> Security</button>
        <div class="nav-label">LINK</div>
        <a class="nav-item" href="/" target="_blank"><i class="fas fa-globe"></i> Public UI</a>
        <a class="nav-item" href="{{ tg_link }}" target="_blank"><i class="fas fa-paper-plane"></i> Channel</a>
        <div class="side-foot">
            <a class="nav-item" href="/logout" style="color:#ef4444;"><i class="fas fa-power-off"></i> Logout</a>
            <div class="user-chip">
                <div class="user-avatar">A</div>
                <div class="user-meta"><b>{{ username }}</b><span>Administrator</span></div>
            </div>
        </div>
    </aside>

    <main class="main">
        <div class="topbar-m">
            <div class="greet"><h1 id="greet-title">Good Morning, Admin</h1><p>Here's what's happening today.</p></div>
            <div class="top-actions">
                <input class="search-box" placeholder="Search...">
                <button class="theme-round" onclick="toggleTheme()" title="Day / Night">
                    <i class="fas fa-sun theme-icon"></i> <span class="theme-text">DAY</span>
                </button>
                <button class="icon-btn" onclick="location.reload()"><i class="fas fa-arrows-rotate"></i></button>
                <a href="/logout" class="icon-btn" style="color:#ef4444;"><i class="fas fa-power-off"></i></a>
            </div>
        </div>

        <section id="sec-dashboard" class="section active">
            <div class="stats">
                <div class="stat"><div class="corner"><i class="fas fa-key"></i></div>
                    <div class="label">TOTAL KEYS</div><div class="value">{{ total_keys }}</div>
                    <div class="delta"><i class="fas fa-arrow-up"></i> {{ active_keys }} active</div></div>
                <div class="stat"><div class="corner"><i class="fas fa-circle-check"></i></div>
                    <div class="label">ACTIVE KEYS</div><div class="value">{{ active_keys }}</div>
                    <div class="delta">{% if total_keys %}{{ (active_keys*100//total_keys) }}% utilization{% else %}0%{% endif %}</div></div>
                <div class="stat"><div class="corner"><i class="fas fa-arrow-right"></i></div>
                    <div class="label">TOTAL API CALLS</div><div class="value">{{ total_calls }}</div>
                    <div class="delta"><i class="fas fa-arrow-up"></i> {{ today_calls }} today</div></div>
                <div class="stat"><div class="corner"><i class="fas fa-calendar-day"></i></div>
                    <div class="label">TODAY'S CALLS</div><div class="value">{{ today_calls }}</div>
                    <div class="delta">{% if total_calls %}{{ (today_calls*100//total_calls) }}% of total{% else %}0%{% endif %}</div></div>
            </div>

            <div class="card">
                <div class="card-title"><i class="fas fa-plus"></i> Create API Key</div>
                <form method="POST" action="/generate">
                    <label class="form-label">API KEY</label>
                    <input type="text" name="key_name" class="form-control" placeholder="Enter unique API key" required>

                    <label class="form-label">ALLOWED APIS — TAP TO SELECT</label>
                    <div class="icon-grid">
                        {% for ep, d in endpoints.items() %}
                        <label class="icon-cell" data-api="{{ ep }}">
                            <input type="checkbox" name="allowed_apis" value="{{ ep }}">
                            <i class="fas {{ d.get('icon','fa-plug') }} ico"></i>
                            <span class="nm">{{ ep }}</span>
                        </label>
                        {% endfor %}
                    </div>

                    <label class="form-label">DAILY LIMIT (0 = UNLIMITED)</label>
                    <input type="number" name="limit" class="form-control" value="100" min="0" required>

                    <label class="form-label">EXPIRY TYPE</label>
                    <div class="pill-group">
                        <div class="pill-opt active" data-mode="hours"><div class="pt"><i class="fas fa-clock"></i> Demo (Hours)</div><div class="ps">short-lived</div></div>
                        <div class="pill-opt" data-mode="days"><div class="pt"><i class="fas fa-gem"></i> Premium (Days)</div><div class="ps">standard</div></div>
                        <div class="pill-opt" data-mode="date"><div class="pt"><i class="fas fa-calendar"></i> Custom Date</div><div class="ps">pick a date</div></div>
                    </div>

                    <div id="inp-hours"><label class="form-label">HOURS</label><input type="number" name="hours" class="form-control" value="24" min="1"></div>
                    <div id="inp-days" style="display:none;"><label class="form-label">DAYS</label><input type="number" name="days" class="form-control" value="30" min="1"></div>
                    <div id="inp-date" style="display:none;"><label class="form-label">EXPIRY DATE</label><input type="date" name="expiry_date" class="form-control"></div>
                    <input type="hidden" name="expiry_mode" id="expiryMode" value="hours">

                    <button type="submit" class="pill-btn" style="margin-top:20px;padding:14px 22px;">
                        <i class="fas fa-rocket"></i> Create Key
                    </button>
                </form>
            </div>

            <div class="card">
                <div class="card-title"><i class="fas fa-list"></i> All API Keys</div>
                <div class="tbl-wrap">
                    <table>
                        <tr><th>KEY NAME</th><th>USAGE</th><th>EXPIRES</th><th>STATUS</th><th></th></tr>
                        {% if keys %}{% for k, v in keys.items() %}
                        <tr>
                            <td class="key-name">{{ k }}</td>
                            <td><span style="color:var(--red-bright);font-weight:700;">{{ v.used }}</span> / {% if v.limit == 0 %}∞{% else %}{{ v.limit }}{% endif %}</td>
                            <td style="font-size:12px;color:var(--muted);">{{ v.expiry_date }}</td>
                            <td>{% if key_active[k] %}<span class="badge on">ACTIVE</span>{% else %}<span class="badge off">INACTIVE</span>{% endif %}</td>
                            <td style="text-align:right;white-space:nowrap;">
                                <button type="button" class="edit-btn"
                                    onclick='openKeyEdit({{ {"name":k,"limit":v.limit,"allowed":v.allowed_apis,"expiry":v.expiry_date}|tojson }})'>
                                    <i class="fas fa-pen"></i>
                                </button>
                                <form method="POST" action="/delete_key" style="margin:0;display:inline;">
                                    <input type="hidden" name="key_name" value="{{ k }}">
                                    <button type="submit" class="del-btn" onclick="return confirm('Delete {{ k }}?')"><i class="fas fa-trash"></i></button>
                                </form>
                            </td>
                        </tr>
                        {% endfor %}{% else %}
                        <tr><td colspan="5" style="text-align:center;color:var(--muted-2);padding:20px;">No keys yet.</td></tr>
                        {% endif %}
                    </table>
                </div>
            </div>
        </section>

        <section id="sec-keys" class="section">
            <div class="card">
                <div class="card-title"><i class="fas fa-key"></i> Active Keys</div>
                <div class="tbl-wrap">
                    <table>
                        <tr><th>KEY NAME</th><th>USAGE</th><th>EXPIRES</th><th>STATUS</th><th></th></tr>
                        {% if keys %}{% for k, v in keys.items() %}
                        <tr>
                            <td class="key-name">{{ k }}</td>
                            <td><span style="color:var(--red-bright);font-weight:700;">{{ v.used }}</span> / {% if v.limit == 0 %}∞{% else %}{{ v.limit }}{% endif %}</td>
                            <td style="font-size:12px;color:var(--muted);">{{ v.expiry_date }}</td>
                            <td>{% if key_active[k] %}<span class="badge on">ACTIVE</span>{% else %}<span class="badge off">INACTIVE</span>{% endif %}</td>
                            <td style="text-align:right;white-space:nowrap;">
                                <button type="button" class="edit-btn"
                                    onclick='openKeyEdit({{ {"name":k,"limit":v.limit,"allowed":v.allowed_apis,"expiry":v.expiry_date}|tojson }})'>
                                    <i class="fas fa-pen"></i>
                                </button>
                                <form method="POST" action="/delete_key" style="margin:0;display:inline;">
                                    <input type="hidden" name="key_name" value="{{ k }}">
                                    <button type="submit" class="del-btn"><i class="fas fa-trash"></i></button>
                                </form>
                            </td>
                        </tr>
                        {% endfor %}{% else %}
                        <tr><td colspan="5" style="text-align:center;color:var(--muted-2);padding:20px;">No keys.</td></tr>
                        {% endif %}
                    </table>
                </div>
            </div>
        </section>

        <section id="sec-features" class="section">
            <div class="card">
                <div class="card-title"><i class="fas fa-plus-circle"></i> Add New Feature <span class="hint">naya endpoint banao</span></div>
                <form method="POST" action="/add_feature">
                    <div class="grid-2">
                        <div>
                            <label class="form-label">ENDPOINT NAME (route)</label>
                            <input type="text" name="ep_name" class="form-control" placeholder="e.g. truecaller2" required pattern="[a-zA-Z0-9_\\-]+">
                        </div>
                        <div>
                            <label class="form-label">DISPLAY NAME</label>
                            <input type="text" name="ep_display" class="form-control" placeholder="e.g. Truecaller Pro" required>
                        </div>
                    </div>
                    <div class="grid-2">
                        <div>
                            <label class="form-label">PARAM NAME</label>
                            <input type="text" name="ep_param" class="form-control" placeholder="e.g. num, uid, ip" required pattern="[a-zA-Z0-9_]+">
                        </div>
                        <div>
                            <label class="form-label">ICON</label>
                            <div class="icon-pick">
                                <div class="icon-preview" id="newIconPreview"><i class="fas fa-plug"></i></div>
                                <input type="text" name="ep_icon" id="newIconInput" class="form-control" list="iconList" value="fa-plug" placeholder="fa-plug" required>
                            </div>
                        </div>
                    </div>
                    <label class="form-label">BACKEND URL (optional)</label>
                    <input type="url" name="ep_url" class="form-control" placeholder="https://backend.example.com/api?num=">
                    <label class="form-label" style="display:flex;align-items:center;gap:8px;cursor:pointer;text-transform:none;letter-spacing:0;">
                        <input type="checkbox" name="ep_maint" style="width:18px;height:18px;accent-color:#e11d2e;">
                        Start in Maintenance mode
                    </label>
                    <button type="submit" class="pill-btn" style="margin-top:20px;padding:14px 22px;">
                        <i class="fas fa-cubes"></i> Add Feature
                    </button>
                </form>
                <datalist id="iconList">
                    {% for ic in icon_choices %}<option value="{{ ic }}">{% endfor %}
                </datalist>
            </div>

            <div class="card">
                <div class="card-title"><i class="fas fa-cubes"></i> All Features <span class="hint">{{ endpoints|length }} total</span></div>
                {% for ep, d in endpoints.items() %}
                {% set is_m = d.get('maintenance') %}
                <div class="feat-row {% if is_m %}maint{% endif %}">
                    <div class="feat-ico"><i class="fas {{ d.get('icon','fa-plug') }}"></i></div>
                    <div class="feat-meta">
                        <div class="feat-name">{{ d.get('display_name', ep) }}
                            {% if is_m %}<span class="badge maint" style="margin-left:6px;font-size:9px;">MAINT</span>{% endif %}
                            {% if d.get('is_custom') %}<span class="badge custom" style="margin-left:6px;font-size:9px;">CUSTOM</span>{% endif %}
                        </div>
                        <div class="feat-ep">/{{ ep }}</div>
                        <div class="feat-param">?{{ d.get('param','query') }}=VALUE</div>
                    </div>
                    <div class="feat-actions">
                        <button type="button" class="edit-btn"
                            onclick='openFeatEdit({{ {"ep":ep,"display":d.get("display_name",ep),"param":d.get("param","query"),"icon":d.get("icon","fa-plug"),"url":d.get("url",""),"maint":is_m}|tojson }})'>
                            <i class="fas fa-pen"></i>
                        </button>
                        <form method="POST" action="/delete_feature" style="margin:0;display:inline;"
                              onsubmit="return confirm('Delete feature /{{ ep }}?');">
                            <input type="hidden" name="ep_name" value="{{ ep }}">
                            <button type="submit" class="del-btn"><i class="fas fa-trash"></i></button>
                        </form>
                    </div>
                </div>
                {% endfor %}
            </div>
        </section>

        <section id="sec-maintenance" class="section">
            <div class="card">
                <div class="card-title"><i class="fas fa-wrench"></i> Maintenance Control <span class="hint">tap to toggle, then save</span></div>
                <form method="POST" action="/save_maintenance">
                    <div class="maint-grid">
                        {% for ep, d in endpoints.items() %}
                        <label class="maint-item {% if d.get('maintenance') %}on{% endif %}" data-maint="{{ ep }}">
                            <input type="checkbox" name="maint_{{ ep }}" {% if d.get('maintenance') %}checked{% endif %}>
                            <i class="fas {{ d.get('icon','fa-plug') }}"></i>
                            <span class="maint-name">{{ ep }}</span>
                            <span class="maint-switch"></span>
                        </label>
                        {% endfor %}
                    </div>
                    <button type="submit" class="pill-btn" style="margin-top:18px;padding:14px 22px;">
                        <i class="fas fa-floppy-disk"></i> Save Maintenance
                    </button>
                </form>
                <p style="color:var(--muted-2);font-size:12px;margin-top:12px;line-height:1.5;">
                    Orange = under maintenance. Public page pe MAINT badge aur warning dikhegi, copy URL still active.
                </p>
            </div>
        </section>

        <section id="sec-security" class="section">
            <div class="card">
                <div class="card-title"><i class="fas fa-shield-halved"></i> Security & Settings</div>
                <form method="POST" action="/change_password">
                    <label class="form-label">CURRENT PASSWORD</label>
                    <input type="password" name="old_pass" class="form-control" required>
                    <label class="form-label">SECRET AUTH KEY</label>
                    <input type="password" name="auth_key" class="form-control" required>
                    <label class="form-label">NEW PASSWORD</label>
                    <input type="password" name="new_pass" class="form-control" required>
                    <button type="submit" class="pill-btn" style="width:100%;margin-top:18px;padding:14px;">UPDATE CREDENTIALS</button>
                </form>
            </div>
        </section>
    </main>
</div>

<div class="modal-bg" id="keyModal">
    <div class="modal">
        <h3><i class="fas fa-pen-to-square"></i> Change API Key</h3>
        <div class="sub">Rename, change limit or expiry for this key.</div>
        <form method="POST" action="/edit_key">
            <label class="form-label">NEW KEY NAME</label>
            <input type="text" name="new_name" id="kName" class="form-control" required autocomplete="off">
            <label class="form-label">DAILY LIMIT (0 = UNLIMITED)</label>
            <input type="number" name="new_limit" id="kLimit" class="form-control" min="0" required>
            <label class="form-label">EXPIRY (YYYY-MM-DD HH:MM:SS)</label>
            <input type="text" name="new_expiry" id="kExpiry" class="form-control" required>
            <label class="form-label">ALLOWED APIS</label>
            <div class="api-pick" id="kApis">
                {% for ep, d in endpoints.items() %}
                <label><input type="checkbox" name="new_allowed" value="{{ ep }}"> <i class="fas {{ d.get('icon','fa-plug') }}" style="color:var(--red-bright);font-size:11px;"></i> {{ ep }}</label>
                {% endfor %}
            </div>
            <input type="hidden" name="old_name" id="kOld">
            <div class="row">
                <button type="button" class="cancel" onclick="closeKeyEdit()">Cancel</button>
                <button type="submit" class="save"><i class="fas fa-check"></i> Save</button>
            </div>
        </form>
    </div>
</div>

<div class="modal-bg" id="featModal">
    <div class="modal">
        <h3><i class="fas fa-pen-to-square"></i> Edit Feature</h3>
        <div class="sub">Naam, param, icon, URL — sab badal sakte ho.</div>
        <form method="POST" action="/edit_feature">
            <label class="form-label">ENDPOINT ROUTE</label>
            <input type="text" name="new_ep" id="fEp" class="form-control" required pattern="[a-zA-Z0-9_\\-]+">
            <label class="form-label">DISPLAY NAME</label>
            <input type="text" name="new_display" id="fDisplay" class="form-control" required>
            <div class="grid-2">
                <div>
                    <label class="form-label">PARAM NAME</label>
                    <input type="text" name="new_param" id="fParam" class="form-control" required pattern="[a-zA-Z0-9_]+">
                </div>
                <div>
                    <label class="form-label">ICON</label>
                    <div class="icon-pick">
                        <div class="icon-preview" id="fIconPreview"><i class="fas fa-plug"></i></div>
                        <input type="text" name="new_icon" id="fIcon" class="form-control" list="iconList" required>
                    </div>
                </div>
            </div>
            <label class="form-label">BACKEND URL</label>
            <input type="url" name="new_url" id="fUrl" class="form-control" placeholder="https://backend.example.com/api?num=">
            <label class="form-label" style="display:flex;align-items:center;gap:8px;cursor:pointer;text-transform:none;letter-spacing:0;">
                <input type="checkbox" name="new_maint" id="fMaint" style="width:18px;height:18px;accent-color:#e11d2e;">
                Set to Maintenance mode
            </label>
            <input type="hidden" name="old_ep" id="fOld">
            <div class="row">
                <button type="button" class="cancel" onclick="closeFeatEdit()">Cancel</button>
                <button type="submit" class="save"><i class="fas fa-check"></i> Save Changes</button>
            </div>
        </form>
    </div>
</div>

<nav class="mob-nav">
    <button class="mob-tab active" data-sec="dashboard" onclick="go('dashboard')"><i class="fas fa-table-cells-large"></i>Dash</button>
    <button class="mob-tab" data-sec="keys" onclick="go('keys')"><i class="fas fa-key"></i>Keys</button>
    <button class="mob-tab" data-sec="features" onclick="go('features')"><i class="fas fa-cubes"></i>Features</button>
    <button class="mob-tab" data-sec="maintenance" onclick="go('maintenance')"><i class="fas fa-wrench"></i>Maint</button>
    <button class="mob-tab" data-sec="security" onclick="go('security')"><i class="fas fa-shield-halved"></i>Secure</button>
</nav>

<script>
function go(id){
    document.querySelectorAll('.section').forEach(s=>s.classList.remove('active'));
    document.querySelectorAll('.nav-item[data-sec]').forEach(n=>n.classList.remove('active'));
    document.querySelectorAll('.mob-tab').forEach(n=>n.classList.remove('active'));
    document.getElementById('sec-'+id).classList.add('active');
    document.querySelectorAll('[data-sec="'+id+'"]').forEach(n=>n.classList.add('active'));
    window.scrollTo({top:0,behavior:'smooth'});
}
document.querySelectorAll('.icon-cell').forEach(cell=>{
    cell.addEventListener('click', e=>{
        e.preventDefault();
        const cb = cell.querySelector('input');
        cb.checked = !cb.checked;
        cell.classList.toggle('selected', cb.checked);
    });
});
document.querySelectorAll('.pill-opt').forEach(p=>{
    p.addEventListener('click', ()=>{
        document.querySelectorAll('.pill-opt').forEach(x=>x.classList.remove('active'));
        p.classList.add('active');
        const m = p.dataset.mode;
        document.getElementById('expiryMode').value = m;
        document.getElementById('inp-hours').style.display = m==='hours'?'block':'none';
        document.getElementById('inp-days').style.display  = m==='days' ?'block':'none';
        document.getElementById('inp-date').style.display  = m==='date' ?'block':'none';
    });
});
document.querySelectorAll('.maint-item').forEach(item=>{
    item.addEventListener('click', e=>{
        e.preventDefault();
        const cb = item.querySelector('input[type=checkbox]');
        cb.checked = !cb.checked;
        item.classList.toggle('on', cb.checked);
    });
});
const newIconInput = document.getElementById('newIconInput');
if(newIconInput){
    newIconInput.addEventListener('input', ()=>{
        const v = newIconInput.value.trim() || 'fa-plug';
        document.getElementById('newIconPreview').innerHTML = '<i class="fas ' + v + '"></i>';
    });
}
const fIconInput = document.getElementById('fIcon');
if(fIconInput){
    fIconInput.addEventListener('input', ()=>{
        const v = fIconInput.value.trim() || 'fa-plug';
        document.getElementById('fIconPreview').innerHTML = '<i class="fas ' + v + '"></i>';
    });
}
function openKeyEdit(data){
    document.getElementById('kOld').value = data.name;
    document.getElementById('kName').value = data.name;
    document.getElementById('kLimit').value = data.limit;
    document.getElementById('kExpiry').value = data.expiry;
    document.querySelectorAll('#kApis input[type=checkbox]').forEach(b => b.checked = (data.allowed||[]).includes(b.value));
    document.getElementById('keyModal').classList.add('open');
}
function closeKeyEdit(){ document.getElementById('keyModal').classList.remove('open'); }
document.getElementById('keyModal').addEventListener('click', e => { if(e.target.id === 'keyModal') closeKeyEdit(); });
function openFeatEdit(data){
    document.getElementById('fOld').value = data.ep;
    document.getElementById('fEp').value = data.ep;
    document.getElementById('fDisplay').value = data.display;
    document.getElementById('fParam').value = data.param;
    document.getElementById('fIcon').value = data.icon;
    document.getElementById('fIconPreview').innerHTML = '<i class="fas ' + data.icon + '"></i>';
    document.getElementById('fUrl').value = data.url || '';
    document.getElementById('fMaint').checked = !!data.maint;
    document.getElementById('featModal').classList.add('open');
}
function closeFeatEdit(){ document.getElementById('featModal').classList.remove('open'); }
document.getElementById('featModal').addEventListener('click', e => { if(e.target.id === 'featModal') closeFeatEdit(); });
(function(){
    const h = new Date().getHours();
    const g = h<12?'Good Morning':h<17?'Good Afternoon':h<21?'Good Evening':'Good Night';
    const el = document.getElementById('greet-title');
    if(el) el.textContent = g + ', Admin';
})();
</script>
{% endif %}
""" + THEME_SCRIPT + """
</body></html>"""

# ============================================================
# ROUTES
# ============================================================
@app.route('/')
def home():
    db = load_db()
    return render_template_string(PUBLIC_TEMPLATE,
                                  endpoints=visible_endpoints(db),
                                  host_url=request.host_url,
                                  theme_key='public_theme')

@app.route('/login', methods=['GET', 'POST'])
def login():
    error_message = None
    if request.method == 'POST':
        u = (request.form.get('username') or '').strip()
        p = request.form.get('password') or ''
        if u == ADMIN_USERNAME and p == ADMIN_PASSWORD:
            session['admin'] = True; session['username'] = u
            return redirect('/admin')
        error_message = "Invalid Username or Password!"
    return render_template_string(ADMIN_TEMPLATE, logged_in=False,
                                  error_msg=error_message, tg_link=TELEGRAM_LINK,
                                  icon_choices=ICON_CHOICES,
                                  theme_key='admin_theme')

def _render_admin():
    db = load_db()
    keys = get_keys_and_reset(db)
    a = db["analytics"]
    if a.get("today_date") != str(date.today()):
        a["today_date"] = str(date.today()); a["today_calls"] = 0; save_db(db)
    return render_template_string(
        ADMIN_TEMPLATE, logged_in=True, keys=keys,
        key_active={k: key_is_active(v) for k, v in keys.items()},
        total_keys=len(keys),
        active_keys=sum(1 for v in keys.values() if key_is_active(v)),
        total_calls=a.get("total_requests", 0),
        today_calls=a.get("today_calls", 0),
        endpoints=visible_endpoints(db),
        tg_link=TELEGRAM_LINK,
        icon_choices=ICON_CHOICES,
        theme_key='admin_theme',
        username=session.get('username', 'Admin'))

@app.route('/admin')
@admin_required
def admin_panel(): return _render_admin()

@app.route('/logout')
def logout():
    session.clear(); return redirect('/login')

@app.route('/change_password', methods=['POST'])
@admin_required
def change_password():
    global ADMIN_PASSWORD
    if request.form.get('old_pass') == ADMIN_PASSWORD and request.form.get('auth_key') == SECRET_AUTH_KEY:
        ADMIN_PASSWORD = request.form.get('new_pass')
        return "<script>alert('Password Changed!');location.href='/logout';</script>"
    return "<script>alert('Invalid Credentials!');location.href='/admin';</script>"

@app.route('/generate', methods=['POST'])
@admin_required
def generate_key():
    db = load_db()
    mode = request.form.get('expiry_mode', 'hours')
    if mode == 'hours':
        try: h = int(request.form.get('hours') or 24)
        except: h = 24
        expiry_dt = datetime.now() + timedelta(hours=max(1, h))
    elif mode == 'days':
        try: d = int(request.form.get('days') or 30)
        except: d = 30
        expiry_dt = datetime.now() + timedelta(days=max(1, d))
    else:
        ds = request.form.get('expiry_date') or ''
        try: expiry_dt = datetime.strptime(ds, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
        except Exception: expiry_dt = datetime.now() + timedelta(days=30)
    key_name = (request.form.get('key_name') or '').strip()
    if key_name:
        db["api_keys"][key_name] = {
            "limit": int(request.form.get('limit') or 0), "used": 0,
            "expiry_date": expiry_dt.strftime('%Y-%m-%d %H:%M:%S'),
            "allowed_apis": request.form.getlist('allowed_apis'),
            "last_used_date": str(date.today())}
        save_db(db)
    return redirect('/admin')

@app.route('/edit_key', methods=['POST'])
@admin_required
def edit_key():
    db = load_db()
    old_name = (request.form.get('old_name') or '').strip()
    new_name = (request.form.get('new_name') or '').strip()
    if not old_name or old_name not in db["api_keys"]:
        return redirect('/admin')
    entry = db["api_keys"][old_name]
    entry["limit"] = int(request.form.get('new_limit') or 0)
    entry["expiry_date"] = (request.form.get('new_expiry') or entry.get('expiry_date') or '').strip()
    entry["allowed_apis"] = request.form.getlist('new_allowed')
    if new_name and new_name != old_name:
        if new_name in db["api_keys"]:
            entry["used"] = max(entry.get("used", 0), db["api_keys"][new_name].get("used", 0))
        db["api_keys"].pop(old_name, None)
        db["api_keys"][new_name] = entry
    else:
        db["api_keys"][old_name] = entry
    save_db(db); return redirect('/admin')

@app.route('/delete_key', methods=['POST'])
@admin_required
def delete_key():
    db = load_db(); db["api_keys"].pop(request.form.get('key_name'), None)
    save_db(db); return redirect('/admin')

@app.route('/add_feature', methods=['POST'])
@admin_required
def add_feature():
    ep = (request.form.get('ep_name') or '').strip().replace(" ", "").replace("/", "")
    display = (request.form.get('ep_display') or '').strip() or ep
    param = (request.form.get('ep_param') or '').strip() or 'query'
    icon = (request.form.get('ep_icon') or '').strip() or 'fa-plug'
    url = (request.form.get('ep_url') or '').strip()
    maint = (request.form.get('ep_maint') == 'on')
    if not ep: return redirect('/admin')
    db = load_db()
    if ep in db["endpoints"] and not db["endpoints"][ep].get("hidden"):
        d = db["endpoints"][ep]
        d["display_name"] = display; d["param"] = param; d["icon"] = icon
        d["maintenance"] = maint
        if url: d["url"] = url
        save_db(db); return redirect('/admin')
    db["endpoints"][ep] = {
        "url": url, "maintenance": maint,
        "is_custom": ep not in STANDARD_APIS,
        "display_name": display, "param": param, "icon": icon, "hidden": False
    }
    save_db(db); return redirect('/admin')

@app.route('/edit_feature', methods=['POST'])
@admin_required
def edit_feature():
    db = load_db()
    old_ep = (request.form.get('old_ep') or '').strip()
    if not old_ep or old_ep not in db["endpoints"]:
        return redirect('/admin')
    new_ep = (request.form.get('new_ep') or old_ep).strip().replace(" ", "").replace("/", "")
    d = db["endpoints"][old_ep]
    d["display_name"] = (request.form.get('new_display') or '').strip() or new_ep
    d["param"] = (request.form.get('new_param') or '').strip() or 'query'
    d["icon"] = (request.form.get('new_icon') or '').strip() or 'fa-plug'
    d["url"] = (request.form.get('new_url') or '').strip()
    d["maintenance"] = (request.form.get('new_maint') == 'on')
    d["hidden"] = False
    if new_ep and new_ep != old_ep:
        db["endpoints"].pop(new_ep, None)
        db["endpoints"].pop(old_ep, None)
        db["endpoints"][new_ep] = d
    else:
        db["endpoints"][old_ep] = d
    save_db(db); return redirect('/admin')

@app.route('/delete_feature', methods=['POST'])
@admin_required
def delete_feature():
    ep = (request.form.get('ep_name') or '').strip()
    if not ep: return redirect('/admin')
    db = load_db()
    if ep in db["endpoints"]:
        if db["endpoints"][ep].get("is_custom"):
            db["endpoints"].pop(ep, None)
        else:
            db["endpoints"][ep]["hidden"] = True
    save_db(db); return redirect('/admin')

@app.route('/save_maintenance', methods=['POST'])
@admin_required
def save_maintenance():
    db = load_db()
    for ep in list(db["endpoints"].keys()):
        db["endpoints"][ep]["maintenance"] = (request.form.get(f'maint_{ep}') == 'on')
    save_db(db)
    return redirect('/admin')

@app.route('/api/<api_type>', methods=['GET'])
def dynamic_api(api_type):
    db = load_db()
    d = db["endpoints"].get(api_type)
    if not d or d.get("hidden"):
        return jsonify({"error": "Invalid Endpoint"}), 404
    if d.get("maintenance"):
        return jsonify({"error": "Under Maintenance, try again later!", "developer": TELEGRAM_LINK}), 503
    param_name = d.get("param", "query")
    api_key = request.args.get('key'); query_val = request.args.get(param_name)
    if not api_key or not query_val:
        return jsonify({"error": f"Missing! Usage: /api/{api_type}?key=YOUR_KEY&{param_name}=VAL"}), 400
    key_info = db["api_keys"].get(api_key)
    if not key_info: return jsonify({"error": "Invalid Key"}), 401
    if api_type not in key_info.get("allowed_apis", []): return jsonify({"error": "Not Permitted for this API"}), 403
    if parse_expiry(key_info.get('expiry_date')) <= datetime.now(): return jsonify({"error": "Key Expired"}), 403
    if key_info['limit'] != 0 and key_info['used'] >= key_info['limit']: return jsonify({"error": "Limit Reached"}), 429
    base_url = d.get("url", "")
    if not base_url: return jsonify({"error": "Backend URL is missing in Admin Panel"}), 500
    try:
        resp = requests.get(base_url + query_val, timeout=15, headers={'User-Agent': 'Mozilla/5.0'})
        if resp.status_code == 200:
            try: raw = resp.json()
            except Exception: raw = {"result": resp.text}
            data = raw if isinstance(raw, dict) else {"result": raw}
            data = clean_response(data)
            data['credit'] = "@bigboss4203"
            db["api_keys"][api_key]["used"] += 1
            bump_analytics(db, api_type); save_db(db)
            return jsonify(data)
        return jsonify({"error": f"Original API Down ({resp.status_code})"}), 502
    except requests.exceptions.Timeout: return jsonify({"error": "Original API Timeout"}), 504
    except Exception: return jsonify({"error": "Original API Unreachable"}), 504

if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("DARK OSINT V500")
    print("PUBLIC : http://127.0.0.1:8080/")
    print("ADMIN  : http://127.0.0.1:8080/login")
    print("=" * 50 + "\n")
    app.run(host='0.0.0.0', port=8080, debug=False, threaded=True)