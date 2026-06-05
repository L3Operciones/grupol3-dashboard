import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import json, copy

# ══════════════════════════════════════════════════════════════════════════════
# CONFIG
# ══════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Dashboard Financiero — Grupo L3",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ══════════════════════════════════════════════════════════════════════════════
# STYLES
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
  /* Dark background */
  .stApp { background-color: #080A12; color: #E0E0F0; }
  section[data-testid="stSidebar"] { background-color: #0d0f1a; border-right: 1px solid rgba(255,255,255,0.06); }
  /* Hide default Streamlit header */
  header[data-testid="stHeader"] { background: transparent; }
  /* Metric cards */
  [data-testid="metric-container"] {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 10px;
    padding: 12px 16px;
  }
  /* Buttons */
  .stButton > button {
    border-radius: 20px;
    font-weight: 700;
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.1);
    color: #aaa;
  }
  .stButton > button:hover { background: rgba(255,255,255,0.1); color: #fff; }
  /* Inputs */
  .stTextInput input, .stSelectbox select {
    background: rgba(255,255,255,0.05) !important;
    border: 1px solid rgba(255,255,255,0.1) !important;
    color: #fff !important;
    border-radius: 8px !important;
  }
  /* Tabs */
  .stTabs [data-baseweb="tab"] { background: transparent; color: #555; font-weight: 600; }
  .stTabs [aria-selected="true"] { background: rgba(255,255,255,0.07) !important; color: #fff !important; border-radius: 8px; }
  /* Dividers */
  hr { border-color: rgba(255,255,255,0.06); }
  /* Section labels */
  .section-label {
    font-size: 10px; color: #444; text-transform: uppercase;
    letter-spacing: 1.5px; font-weight: 700; margin-bottom: 6px;
  }
  /* KPI cards */
  .kpi-card {
    background: rgba(255,255,255,0.03);
    border-radius: 10px; padding: 14px 16px;
    border-left: 3px solid;
  }
  .kpi-value { font-size: 20px; font-weight: 800; font-family: monospace; }
  .kpi-label { font-size: 10px; color: #555; text-transform: uppercase; letter-spacing: 1px; }
  .kpi-sub   { font-size: 11px; color: #555; margin-top: 2px; }
  /* Alert boxes */
  .alert-red    { background: rgba(255,80,80,0.1); border: 1px solid rgba(255,80,80,0.2); border-radius:8px; padding:10px 14px; color:#FF6B6B; font-size:12px; }
  .alert-green  { background: rgba(0,200,150,0.1); border: 1px solid rgba(0,200,150,0.2); border-radius:8px; padding:10px 14px; color:#00C896; font-size:12px; }
  .alert-yellow { background: rgba(245,166,35,0.1);border: 1px solid rgba(245,166,35,0.2); border-radius:8px; padding:10px 14px; color:#F5A623; font-size:12px; }
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════════════════════════════════════
def fmt(n):
    if n is None or (isinstance(n, float) and (n != n)): return "$0"
    a = abs(n)
    s = "-" if n < 0 else ""
    if a >= 1e9:  return f"{s}${a/1e9:.2f}B"
    if a >= 1e6:  return f"{s}${a/1e6:.1f}M"
    if a >= 1e3:  return f"{s}${a/1e3:.0f}K"
    return f"{s}${a:.0f}"

def pct(n):
    if n is None or (isinstance(n, float) and not (-1e10 < n < 1e10)): return "0.0%"
    return f"{n*100:.1f}%"

def color_val(v, thresholds, colors=("#00C896","#F5A623","#FF6B6B")):
    if v >= thresholds[0]: return colors[0]
    if v >= thresholds[1]: return colors[1]
    return colors[2]

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#888", size=11),
    margin=dict(l=10, r=10, t=30, b=10),
    legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#666", size=10)),
    xaxis=dict(gridcolor="#0f111a", linecolor="rgba(0,0,0,0)", tickcolor="rgba(0,0,0,0)"),
    yaxis=dict(gridcolor="#0f111a", linecolor="rgba(0,0,0,0)", tickcolor="rgba(0,0,0,0)"),
)

# ══════════════════════════════════════════════════════════════════════════════
# DEFAULT DATA
# ══════════════════════════════════════════════════════════════════════════════
DEFAULT_DATA = {
    "L3 INM": {
        "color":"#00C896","accent":"#00FFB2","desc":"Gestión de Arrendamientos y Ventas",
        "months":["Ene","Feb","Mar","Abr","May"],
        "ingresos":        [99111197,87407004,81492027,95779162,89351387],
        "ingArrendamiento":[47234080,43204030,40215060,48231040,37831861],
        "ingComisiones":   [31830007,28130007,22155007,31630007,36580007],
        "ingClausulas":    [6021433, 5871433, 8121433, 6021433, 3720700],
        "ingOtros":        [14025677,10201534,11000527, 9896682,11218819],
        "gastoAdm":        [42726414,34158961,48130307,38586221,36460930],
        "gastoVtas":       [0,0,0,2160000,200000],
        "utOp":            [56384783,53248044,33361720,55032942,52690457],
        "ingNoOp":         [221357,  609837,  274973,  787278,  300059],
        "gastoNoOp":       [10470376,12508386,15116163,15412068,11242371],
        "utNeta":          [46135764,41349495,18520530,40408152,41748145],
        "cobros":          [99332554,88016841,81767000,96566440,89651446],
        "pagosOp":         [42726414,34158961,48130307,40746221,36660930],
        "intereses":       [6033428, 5172019, 2410668, 2462004, 2093563],
        "gastosBanc":      [2195008, 1882469, 2173976, 1612391, 1958212],
        "pagosNoOpOtros":  [2241940, 5453898,10531519,11337673, 7190596],
    },
    "L3 Loft": {
        "color":"#4A90D9","accent":"#7BB8FF","desc":"Apartamentos Amoblados y Turísticos",
        "months":["Ene","Feb","Mar","Abr","May"],
        "ingresos":        [61422090,46416413,40128042,37335698,34781644],
        "ingArrendamiento":[34255090,24110413,21680042,20600698,22131644],
        "ingComisiones":   [1206936,0,0,0,100000],
        "ingClausulas":    [0,0,0,0,0],
        "ingOtros":        [25960064,22306000,18448000,16735000,12550000],
        "gastoAdm":        [11717633,10903648, 9191109, 6367151, 8491202],
        "gastoVtas":       [27456166,28238278,27696487,27295322,23328869],
        "utOp":            [22248291, 7274487, 3240445, 3673224, 2961572],
        "ingNoOp":         [76991,18406,5218553,16471,1410661],
        "gastoNoOp":       [10213075, 5961808, 6274326,10158867, 6686911],
        "utNeta":          [12112207, 1331085, 2184671,-6469171,-2314677],
        "cobros":          [61499082,46434819,45346594,37352169,36192305],
        "pagosOp":         [39173799,39141926,36887596,33662473,31820071],
        "intereses":       [2160000,0,1220000,1056303,1100000],
        "gastosBanc":      [901612,442529,449428,447851,350728],
        "pagosNoOpOtros":  [7151463,5519279,4604898,8654713,5236183],
    },
    "Sebastián": {
        "color":"#F5A623","accent":"#FFD07A","desc":"Portafolio Inmobiliario Personal",
        "months":["Ene","Feb","Mar","Abr","May"],
        "ingresos":        [39912424,32143695,35243072,34186628,32451762],
        "ingArrendamiento":[26580424,20850695,23350072,22580628,21420762],
        "ingComisiones":   [0,0,0,0,0],
        "ingClausulas":    [0,0,0,0,0],
        "ingOtros":        [13332000,11293000,11893000,11606000,11031000],
        "gastoAdm":        [19951412,20721789,16994450,12946585,12614661],
        "gastoVtas":       [0,0,0,0,0],
        "utOp":            [19961012,11421905,18248622,21240043,19837101],
        "ingNoOp":         [0,0,0,0,0],
        "gastoNoOp":       [28747726,21088597,23652212,35054655,31093244],
        "utNeta":          [-8786714,-9666692,-5403590,-13814612,-11256143],
        "cobros":          [39912424,32143695,35243072,34186628,32451762],
        "pagosOp":         [19951412,20721789,16994450,12946585,12614661],
        "intereses":       [4576114,4576020,6361020,6331789,6331718],
        "gastosBanc":      [0,0,0,0,0],
        "pagosNoOpOtros":  [24171612,16512577,17291192,28722866,24761526],
    },
    "GL3": {
        "color":"#E85D75","accent":"#FF8FA3","desc":"Grupo Consolidado",
        "months":["Ene","Feb","Mar","Abr","May"],
        "ingresos":        [200445712,165967111,156863141,167301488,156584794],
        "ingArrendamiento":[108069594,88165138,85245174,91412366,81384267],
        "ingComisiones":   [33036943,28130007,22155007,31630007,36680007],
        "ingClausulas":    [6021433,5871433,8121433,6021433,3720700],
        "ingOtros":        [53317742,43800533,41341527,38237682,34799820],
        "gastoAdm":        [74395459,65784398,74315866,57899957,57566794],
        "gastoVtas":       [27456166,28238278,27696487,29455322,23528869],
        "utOp":            [98594087,71944436,54850787,79946209,75489130],
        "ingNoOp":         [298348,628244,5493525,803749,1710720],
        "gastoNoOp":       [49431177,39558792,45042702,60625589,49022526],
        "utNeta":          [49461258,33013888,15301611,20124369,28177325],
        "cobros":          [200744060,166595355,162356666,168105237,158295514],
        "pagosOp":         [101851625,93924226,102012303,87354879,81143595],
        "intereses":       [12769542,9748039,9991688,9850096,9525281],
        "gastosBanc":      [3096620,2325000,2623404,2060243,2308940],
        "pagosNoOpOtros":  [33565015,27485754,32427609,48715252,37188305],
    },
}

# ══════════════════════════════════════════════════════════════════════════════
# SESSION STATE
# ══════════════════════════════════════════════════════════════════════════════
if "logged_in"  not in st.session_state: st.session_state.logged_in  = False
if "user_info"  not in st.session_state: st.session_state.user_info  = {}
if "raw_data"   not in st.session_state: st.session_state.raw_data   = copy.deepcopy(DEFAULT_DATA)

# ══════════════════════════════════════════════════════════════════════════════
# LOGIN
# ══════════════════════════════════════════════════════════════════════════════
def show_login():
    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("""
        <div style='text-align:center; margin-bottom:28px;'>
          <div style='width:60px;height:60px;border-radius:16px;background:linear-gradient(135deg,#00C896,#4A90D9);
               display:inline-flex;align-items:center;justify-content:center;
               font-size:24px;font-weight:900;color:#000;margin-bottom:12px;'>L3</div>
          <div style='font-size:22px;font-weight:800;color:#fff;'>Dashboard Financiero</div>
          <div style='font-size:12px;color:#555;margin-top:4px;'>Grupo L3 · Acceso Seguro</div>
        </div>
        """, unsafe_allow_html=True)

        with st.container():
            username = st.text_input("👤 Usuario", placeholder="Ingresa tu usuario", key="login_user")
            password = st.text_input("🔒 Contraseña", type="password", placeholder="Ingresa tu contraseña", key="login_pass")
            st.markdown("<br>", unsafe_allow_html=True)

            if st.button("Ingresar →", use_container_width=True, type="primary"):
                try:
                    users = st.secrets.get("users", {})
                    if username in users and users[username]["password"] == password:
                        st.session_state.logged_in = True
                        st.session_state.user_info = {
                            "username": username,
                            "name":     users[username].get("name", username),
                            "role":     users[username].get("role", "viewer"),
                        }
                        st.rerun()
                    else:
                        st.markdown('<div class="alert-red">❌ Usuario o contraseña incorrectos</div>', unsafe_allow_html=True)
                except Exception:
                    # Fallback si no hay secrets configurados (desarrollo local)
                    FALLBACK = {
                        "admin":     {"password":"L3admin2026",  "role":"admin",  "name":"Administrador"},
                        "sebastian": {"password":"SL2026",        "role":"viewer", "name":"Sebastián Lindarte"},
                        "l3team":    {"password":"Equipo2026",    "role":"viewer", "name":"Equipo L3"},
                    }
                    if username in FALLBACK and FALLBACK[username]["password"] == password:
                        st.session_state.logged_in = True
                        st.session_state.user_info = {"username":username, **FALLBACK[username]}
                        st.rerun()
                    else:
                        st.markdown('<div class="alert-red">❌ Usuario o contraseña incorrectos</div>', unsafe_allow_html=True)

        st.markdown("""
        <div style='margin-top:28px;padding:14px;border-radius:10px;
             background:rgba(255,255,255,0.02);border:1px solid rgba(255,255,255,0.05);'>
          <div style='font-size:10px;color:#444;text-transform:uppercase;letter-spacing:1px;margin-bottom:8px;'>Accesos disponibles</div>
          <div style='font-size:11px;color:#555;line-height:1.9;'>
            👤 <b style='color:#666'>admin</b> — Administrador (puede cargar datos)<br>
            👤 <b style='color:#666'>sebastian</b> — Sebastián Lindarte<br>
            👤 <b style='color:#666'>l3team</b> — Equipo L3
          </div>
        </div>
        """, unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# EXCEL UPLOAD PARSER
# ══════════════════════════════════════════════════════════════════════════════
def parse_excel(uploaded_file):
    try:
        xl = pd.ExcelFile(uploaded_file)
        new_data = copy.deepcopy(DEFAULT_DATA)
        loaded = []

        for sheet in xl.sheet_names:
            if sheet not in new_data:
                continue
            df = xl.parse(sheet)
            if df.empty or len(df.columns) < 2:
                continue

            df.columns = [str(c).strip() for c in df.columns]
            col0 = df.columns[0]
            months = df[col0].astype(str).tolist()
            new_data[sheet]["months"] = months

            field_map = {
                "ingresos":"ingresos","ingArrendamiento":"ingArrendamiento",
                "ingComisiones":"ingComisiones","ingClausulas":"ingClausulas",
                "ingOtros":"ingOtros","gastoAdm":"gastoAdm","gastoVtas":"gastoVtas",
                "utOp":"utOp","ingNoOp":"ingNoOp","gastoNoOp":"gastoNoOp",
                "utNeta":"utNeta","cobros":"cobros","pagosOp":"pagosOp",
                "intereses":"intereses","gastosBanc":"gastosBanc",
                "pagosNoOpOtros":"pagosNoOpOtros",
            }
            for col in df.columns[1:]:
                col_clean = col.strip()
                if col_clean in field_map:
                    vals = pd.to_numeric(df[col_clean], errors="coerce").fillna(0).tolist()
                    new_data[sheet][field_map[col_clean]] = vals

            loaded.append(sheet)

        return new_data, loaded
    except Exception as e:
        return None, str(e)

# ══════════════════════════════════════════════════════════════════════════════
# GAUGE CHART
# ══════════════════════════════════════════════════════════════════════════════
def make_gauge(value, max_val, label, color):
    safe = max(0, min(value / max_val if max_val else 0, 1))
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value * 100 if max_val <= 1 else value,
        number={"suffix": "%" if max_val <= 1 else "x", "font": {"size": 18, "color": "#fff", "family": "monospace"}},
        gauge={
            "axis":  {"range": [0, max_val * 100 if max_val <= 1 else max_val],
                      "tickcolor": "#333", "tickfont": {"color":"#444","size":8}},
            "bar":   {"color": color, "thickness": 0.7},
            "bgcolor": "#1c1e2a",
            "borderwidth": 0,
            "steps": [{"range":[0, max_val*100 if max_val<=1 else max_val], "color":"#12141e"}],
        },
        title={"text": label, "font": {"size": 10, "color": "#555"}},
        domain={"x":[0,1], "y":[0,1]},
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", height=160,
        margin=dict(l=10, r=10, t=30, b=0), font={"color":"#888"},
    )
    return fig

# ══════════════════════════════════════════════════════════════════════════════
# MAIN DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
def show_dashboard():
    RAW = st.session_state.raw_data
    user = st.session_state.user_info

    # ── SIDEBAR ──────────────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown(f"""
        <div style='padding:16px 0 20px;'>
          <div style='width:44px;height:44px;border-radius:12px;background:linear-gradient(135deg,#00C896,#4A90D9);
               display:inline-flex;align-items:center;justify-content:center;
               font-size:18px;font-weight:900;color:#000;margin-bottom:10px;'>L3</div>
          <div style='font-size:15px;font-weight:800;color:#fff;'>Dashboard Financiero</div>
          <div style='font-size:10px;color:#444;margin-top:2px;'>Grupo L3</div>
        </div>
        """, unsafe_allow_html=True)
        st.divider()

        # Company selector
        st.markdown('<div class="section-label">Empresa</div>', unsafe_allow_html=True)
        company_labels = {
            "L3 INM":"🏠 L3 Inmobiliaria",
            "L3 Loft":"🛏 L3 Loft",
            "Sebastián":"👤 Sebastián",
            "GL3":"🏢 GL3 Consolidado",
        }
        ent = st.radio("", list(company_labels.values()), label_visibility="collapsed")
        active_ent = {v:k for k,v in company_labels.items()}[ent]
        d = RAW[active_ent]
        months = d["months"]
        n = len(months)

        st.divider()

        # Filters
        st.markdown('<div class="section-label">Período</div>', unsafe_allow_html=True)
        sel_months = st.multiselect("Meses", months, default=months, label_visibility="collapsed")
        if not sel_months: sel_months = months
        mx = [months.index(m) for m in sel_months if m in months]

        st.markdown('<div class="section-label">Tipo de Ingreso</div>', unsafe_allow_html=True)
        tipo_ing = st.selectbox("", ["Todos","Arrendamiento","Comisiones","Cláusulas","Otros"], label_visibility="collapsed")

        st.markdown('<div class="section-label">Tipo de Gasto</div>', unsafe_allow_html=True)
        tipo_gto = st.selectbox("", ["Todos","Administrativo","Ventas","No Operacional","Financiero"], label_visibility="collapsed")

        st.divider()

        # Upload (admin only)
        if user.get("role") == "admin":
            st.markdown('<div class="section-label">📂 Actualizar datos</div>', unsafe_allow_html=True)
            uploaded = st.file_uploader("Sube tu Excel (.xlsx)", type=["xlsx","xls"], label_visibility="collapsed")
            if uploaded:
                new_data, result = parse_excel(uploaded)
                if new_data:
                    st.session_state.raw_data = new_data
                    RAW = new_data
                    d = RAW[active_ent]
                    months = d["months"]
                    st.success(f"✓ Datos actualizados: {', '.join(result)}")
                    st.rerun()
                else:
                    st.error(f"Error: {result}")
            st.divider()

        # User info + logout
        st.markdown(f"""
        <div style='font-size:11px;color:#555;margin-bottom:8px;'>
          👤 {user.get('name','')}<br>
          <span style='color:#333;font-size:10px;'>{user.get('role','')}</span>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Cerrar sesión", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.user_info = {}
            st.rerun()

    # ── COMPUTED VALUES ───────────────────────────────────────────────────────
    def s(field):
        return sum(d[field][i] for i in mx)

    def get_ing(i):
        if tipo_ing == "Arrendamiento": return d["ingArrendamiento"][i]
        if tipo_ing == "Comisiones":    return d["ingComisiones"][i]
        if tipo_ing == "Cláusulas":     return d["ingClausulas"][i]
        if tipo_ing == "Otros":         return d["ingOtros"][i]
        return d["ingresos"][i]

    def get_gto(i):
        if tipo_gto == "Administrativo":  return d["gastoAdm"][i]
        if tipo_gto == "Ventas":          return d["gastoVtas"][i]
        if tipo_gto == "No Operacional":  return d["gastoNoOp"][i]
        if tipo_gto == "Financiero":      return d["intereses"][i] + d["gastosBanc"][i]
        return d["gastoAdm"][i] + d["gastoVtas"][i] + d["gastoNoOp"][i]

    filt_ing  = sum(get_ing(i) for i in mx)
    filt_gto  = sum(get_gto(i) for i in mx)
    total_ing = s("ingresos")
    total_utop= s("utOp")
    total_utn = s("utNeta")
    total_gadm= s("gastoAdm")
    total_gvts= s("gastoVtas")
    total_gnop= s("gastoNoOp")
    total_int = s("intereses")
    total_gbnc= s("gastosBanc")

    mg_op  = total_utop / filt_ing if filt_ing else 0
    mg_net = total_utn  / filt_ing if filt_ing else 0
    cobtura= total_utop / total_int if total_int else 0
    rot_gto= (total_gadm + total_gvts) / total_ing if total_ing else 0
    peso_fn= total_gnop / total_ing if total_ing else 0

    # Growth (first vs last selected month)
    first, last = mx[0], mx[-1]
    gi0, gi1 = get_ing(first), get_ing(last)
    uo0, uo1 = d["utOp"][first], d["utOp"][last]
    un0, un1 = d["utNeta"][first], d["utNeta"][last]
    g_ing  = (gi1-gi0)/abs(gi0) if gi0 else 0
    g_utop = (uo1-uo0)/abs(uo0) if uo0 else 0
    g_utn  = (un1-un0)/abs(un0) if un0 else 0
    mg0_op = uo0/gi0 if gi0 else 0; mg1_op = uo1/gi1 if gi1 else 0
    mg0_nt = un0/gi0 if gi0 else 0; mg1_nt = un1/gi1 if gi1 else 0

    # ── HEADER ───────────────────────────────────────────────────────────────
    c1, c2 = st.columns([3,1])
    with c1:
        st.markdown(f"""
        <div style='display:flex;align-items:center;gap:10px;margin-bottom:4px;'>
          <div style='width:10px;height:10px;border-radius:50%;background:{d["color"]};'></div>
          <span style='font-size:18px;font-weight:800;color:#fff;'>{active_ent}</span>
          <span style='color:#333;'>·</span>
          <span style='font-size:13px;color:#555;'>{d["desc"]}</span>
        </div>
        <div style='font-size:11px;color:#444;'>Período: {", ".join(sel_months)}</div>
        """, unsafe_allow_html=True)
    with c2:
        badge_color = "#FF6B6B" if total_utn < 0 else "#00C896"
        badge_text  = "⚠ Pérdida Neta" if total_utn < 0 else "✓ Rentable"
        st.markdown(f'<div style="text-align:right;padding-top:6px;"><span style="background:rgba(0,0,0,0.3);border:1px solid {badge_color}40;border-radius:20px;padding:4px 14px;color:{badge_color};font-size:12px;font-weight:700;">{badge_text}</span></div>', unsafe_allow_html=True)

    st.divider()

    # ── TABS ─────────────────────────────────────────────────────────────────
    tab1, tab2, tab3 = st.tabs(["📊  Indicadores", "💧  Flujo de Caja", "📈  Gráficas"])

    # ════════════════════ TAB 1: INDICADORES ═════════════════════════════════
    with tab1:

        # Rentabilidad
        st.markdown('<div class="section-label">Rentabilidad</div>', unsafe_allow_html=True)
        cols = st.columns(4)
        kpis = [
            ("Ingresos Filtrados", fmt(filt_ing),  tipo_ing,                    d["color"]),
            ("Gastos Filtrados",   fmt(filt_gto),  tipo_gto,                    "#aaa"),
            ("Ut. Operacional",    fmt(total_utop), pct(mg_op)+" del ing.",     d["color"] if total_utop>=0 else "#FF6B6B"),
            ("Ut. Neta",           fmt(total_utn),  pct(mg_net)+" del ing.",    d["color"] if total_utn>=0  else "#FF6B6B"),
            ("Margen Operacional", pct(mg_op),      "Ut.Op./Ingresos",          color_val(mg_op,(0.3,0.1))),
            ("Margen Neto",        pct(mg_net),     "Ut.Neta/Ingresos",         color_val(mg_net,(0.15,0))),
            ("Cobertura Intereses",f"{cobtura:.1f}x" if total_int else "N/A","Ut.Op./Intereses", color_val(cobtura,(2,1))),
            ("Margen Bruto",       "100%",          "Sin costo de ventas",      d["color"]),
        ]
        for i, (lbl, val, sub, col) in enumerate(kpis):
            with cols[i % 4]:
                st.markdown(f"""
                <div class="kpi-card" style="border-color:{col};margin-bottom:10px;">
                  <div class="kpi-label">{lbl}</div>
                  <div class="kpi-value" style="color:{col};">{val}</div>
                  <div class="kpi-sub">{sub}</div>
                </div>""", unsafe_allow_html=True)

        # Estructura de Costos
        st.markdown('<div class="section-label" style="margin-top:16px;">Estructura de Costos</div>', unsafe_allow_html=True)
        cols2 = st.columns(4)
        raz_op = (total_gadm+total_gvts)/total_ing if total_ing else 0
        raz_gt = (total_gadm+total_gvts+total_gnop)/total_ing if total_ing else 0
        cost_kpis = [
            ("Gastos Adm.",         fmt(total_gadm),  pct(total_gadm/total_ing if total_ing else 0)+" del ing.", "#aaa"),
            ("Gastos Ventas",       fmt(total_gvts),  pct(total_gvts/total_ing if total_ing else 0)+" del ing.", "#aaa"),
            ("Gastos No Op.",       fmt(total_gnop),  pct(peso_fn)+" del ing.",  "#FF6B6B" if peso_fn>0.3 else "#aaa"),
            ("Intereses",           fmt(total_int),   "Costo financiero",         "#F5A623"),
            ("Razón Gtos Operac.",  pct(raz_op),      "(Adm+Vtas)/Ingresos",     color_val(raz_op,(0,0.4),("#00C896","#F5A623","#FF6B6B"))[::-1] if False else color_val(1-raz_op,(0.6,0.4))),
            ("Razón Gtos Totales",  pct(raz_gt),      "GastosTotal/Ingresos",    color_val(1-raz_gt,(0.4,0.15))),
            ("Peso Fin./Ing.",      pct(peso_fn),     "GtoNoOp/Ingresos",        color_val(1-peso_fn,(0.85,0.7))),
            ("Gastos Bancarios",    fmt(total_gbnc),  "4x1000 + comisiones",     "#F5A623"),
        ]
        for i, (lbl, val, sub, col) in enumerate(cost_kpis):
            with cols2[i % 4]:
                st.markdown(f"""
                <div class="kpi-card" style="border-color:{col};margin-bottom:10px;">
                  <div class="kpi-label">{lbl}</div>
                  <div class="kpi-value" style="color:{col};">{val}</div>
                  <div class="kpi-sub">{sub}</div>
                </div>""", unsafe_allow_html=True)

        # Crecimiento
        if len(mx) > 1:
            st.markdown(f'<div class="section-label" style="margin-top:16px;">Crecimiento ({months[first]} → {months[last]})</div>', unsafe_allow_html=True)
            cols3 = st.columns(4)
            def gfmt(v): return ("▲ +" if v>=0 else "▼ ") + f"{v*100:.1f}%"
            def pfmt(v): return ("▲ +" if v>=0 else "▼ ") + f"{v*100:.1f} pp"
            n_m = len(mx)-1
            cagr = (gi1/gi0)**(1/n_m)-1 if gi0>0 and gi1>0 and n_m>0 else 0
            grow_kpis = [
                ("Crecim. Ingresos",  gfmt(g_ing),   f"{fmt(gi0)} → {fmt(gi1)}",          color_val(g_ing,(0.05,0))),
                ("Crecim. Ut. Op.",   gfmt(g_utop),  f"{fmt(uo0)} → {fmt(uo1)}",           color_val(g_utop,(0.05,0))),
                ("Crecim. Ut. Neta",  gfmt(g_utn),   f"{fmt(un0)} → {fmt(un1)}",           color_val(g_utn,(0.05,0))),
                ("Δ Margen Op.",      pfmt(mg1_op-mg0_op), f"{pct(mg0_op)} → {pct(mg1_op)}",color_val(mg1_op-mg0_op,(0.02,0))),
                ("Δ Margen Neto",     pfmt(mg1_nt-mg0_nt), f"{pct(mg0_nt)} → {pct(mg1_nt)}",color_val(mg1_nt-mg0_nt,(0.02,0))),
                ("Tasa Crecim. Mens.",gfmt(cagr),    "CAGR mensual ingresos",               color_val(cagr,(0.05,0))),
            ]
            for i, (lbl, val, sub, col) in enumerate(grow_kpis):
                with cols3[i % 4]:
                    st.markdown(f"""
                    <div class="kpi-card" style="border-color:{col};margin-bottom:10px;">
                      <div class="kpi-label">{lbl}</div>
                      <div class="kpi-value" style="color:{col};">{val}</div>
                      <div class="kpi-sub">{sub}</div>
                    </div>""", unsafe_allow_html=True)

        st.divider()

        # Charts row: Radar + Donut gastos + Donut ingresos
        c1, c2, c3 = st.columns(3)

        with c1:
            st.markdown('<div class="section-label">Perfil de Desempeño</div>', unsafe_allow_html=True)
            radar_vals = [
                max(0,min(mg_op*100,100)),
                max(0,min(mg_net*100,100)),
                max(0,min(cobtura*10,100)),
                max(0,min((1-rot_gto)*100,100)),
                max(0,min((1-peso_fn)*100,100)),
            ]
            cats = ["Mg. Op.","Mg. Neto","Cobertura","Efic. Costos","Indep. Fin."]
            fig = go.Figure(go.Scatterpolar(
                r=radar_vals+[radar_vals[0]], theta=cats+[cats[0]],
                fill="toself", fillcolor=d["color"]+"30",
                line=dict(color=d["color"], width=2),
            ))
            fig.update_layout(
                polar=dict(
                    bgcolor="#0d0f1a",
                    radialaxis=dict(visible=True, range=[0,100], tickfont=dict(color="#333",size=8), gridcolor="#1a1c28"),
                    angularaxis=dict(tickfont=dict(color="#666",size=10), gridcolor="#1a1c28"),
                ),
                paper_bgcolor="rgba(0,0,0,0)", height=260,
                margin=dict(l=20,r=20,t=20,b=20), showlegend=False,
            )
            st.plotly_chart(fig, use_container_width=True)

        with c2:
            st.markdown('<div class="section-label">Estructura del Gasto</div>', unsafe_allow_html=True)
            gasto_vals = {"G. Adm.":total_gadm,"G. Ventas":total_gvts,"G. No Op.":total_gnop,"Ut. Neta":max(0,total_utn)}
            gasto_vals = {k:v for k,v in gasto_vals.items() if v>0}
            if gasto_vals:
                fig2 = go.Figure(go.Pie(
                    labels=list(gasto_vals.keys()), values=list(gasto_vals.values()),
                    hole=0.55, marker_colors=[d["color"],d["accent"],"#FF6B6B","#333"],
                    textfont=dict(color="#aaa",size=10),
                    hovertemplate="<b>%{label}</b><br>%{value:,.0f}<br>%{percent}<extra></extra>",
                ))
                fig2.update_layout(paper_bgcolor="rgba(0,0,0,0)", height=260,
                    margin=dict(l=10,r=10,t=10,b=10),
                    legend=dict(bgcolor="rgba(0,0,0,0)",font=dict(color="#666",size=10)))
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.markdown('<div style="height:260px;display:flex;align-items:center;justify-content:center;color:#444;">Sin datos</div>', unsafe_allow_html=True)

        with c3:
            st.markdown('<div class="section-label">Composición de Ingresos</div>', unsafe_allow_html=True)
            ing_vals = {
                "Arrendamiento": sum(d["ingArrendamiento"][i] for i in mx),
                "Comisiones":    sum(d["ingComisiones"][i]    for i in mx),
                "Cláusulas":     sum(d["ingClausulas"][i]     for i in mx),
                "Otros":         sum(d["ingOtros"][i]         for i in mx),
            }
            ing_vals = {k:v for k,v in ing_vals.items() if v>0}
            if ing_vals:
                fig3 = go.Figure(go.Pie(
                    labels=list(ing_vals.keys()), values=list(ing_vals.values()),
                    hole=0.55, marker_colors=["#00C896","#4A90D9","#F5A623","#888"],
                    textfont=dict(color="#aaa",size=10),
                    hovertemplate="<b>%{label}</b><br>%{value:,.0f}<br>%{percent}<extra></extra>",
                ))
                fig3.update_layout(paper_bgcolor="rgba(0,0,0,0)", height=260,
                    margin=dict(l=10,r=10,t=10,b=10),
                    legend=dict(bgcolor="rgba(0,0,0,0)",font=dict(color="#666",size=10)))
                st.plotly_chart(fig3, use_container_width=True)

        st.divider()

        # Semáforo de márgenes
        st.markdown('<div class="section-label">Semáforo de Márgenes</div>', unsafe_allow_html=True)
        g1,g2,g3,g4,g5 = st.columns(5)
        gauges = [
            (g1, mg_op,       0.7,  "Mg. Operacional", color_val(mg_op,(0.3,0.1))),
            (g2, mg_net,      0.5,  "Mg. Neto",        color_val(mg_net,(0.15,0))),
            (g3, cobtura,     10.0, "Cobertura Int.",  color_val(cobtura,(3,1.2))),
            (g4, 1-rot_gto,   1.0,  "Efic. Costos",    color_val(1-rot_gto,(0.5,0.3))),
            (g5, 1-peso_fn,   1.0,  "Indep. Fin.",     color_val(1-peso_fn,(0.75,0.5))),
        ]
        for col, val, mx_v, lbl, clr in gauges:
            with col:
                st.plotly_chart(make_gauge(max(0,val), mx_v, lbl, clr), use_container_width=True)

        st.divider()

        # P&G Table
        st.markdown('<div class="section-label">Estado de Resultados Mensual (COP)</div>', unsafe_allow_html=True)
        rows_data = {
            "Ingresos Operac.": [d["ingresos"][i] for i in mx],
            "(−) Gastos Adm.":  [d["gastoAdm"][i] for i in mx],
            "(−) Gastos Vtas.": [d["gastoVtas"][i] for i in mx],
            "= Ut. Operacional":[d["utOp"][i] for i in mx],
            "(+) Ing. No Op.":  [d["ingNoOp"][i] for i in mx],
            "(−) Gtos No Op.":  [d["gastoNoOp"][i] for i in mx],
            "= Ut. Antes Imp.": [d["utNeta"][i] for i in mx],
            "Impuesto Renta":   [0]*len(mx),
            "UTILIDAD NETA":    [d["utNeta"][i] for i in mx],
        }
        df_pyg = pd.DataFrame(rows_data, index=[months[i] for i in mx]).T
        df_pyg["TOTAL"] = df_pyg.sum(axis=1)
        df_pyg = df_pyg.map(lambda x: fmt(x))
        st.dataframe(df_pyg, use_container_width=True)

    # ════════════════════ TAB 2: FLUJO DE CAJA ════════════════════════════════
    with tab2:
        cf_data = []
        for i in mx:
            cobros  = d["cobros"][i]
            pagos_op= d["pagosOp"][i]
            fc_op   = cobros - pagos_op
            fc_fin  = -(d["intereses"][i]+d["gastosBanc"][i]+d["pagosNoOpOtros"][i]) + d["ingNoOp"][i]
            fc_neto = fc_op + fc_fin
            cf_data.append({"mes":months[i],"FC Operativo":fc_op,"FC Financiero":fc_fin,"FC Neto":fc_neto,"Cobros":cobros})

        fc_total_op  = sum(r["FC Operativo"]  for r in cf_data)
        fc_total_fin = sum(r["FC Financiero"] for r in cf_data)
        fc_total_net = sum(r["FC Neto"]       for r in cf_data)

        # KPIs
        c1,c2,c3,c4 = st.columns(4)
        fc_kpis = [
            (c1,"Cobros Totales",   fmt(sum(d["cobros"][i] for i in mx)), "Entradas de caja",  d["color"]),
            (c2,"FC Operativo",     fmt(fc_total_op),  "Generación operativa", "#00C896" if fc_total_op>=0 else "#FF6B6B"),
            (c3,"FC Financiero",    fmt(fc_total_fin), "Intereses + No op.",   "#F5A623"),
            (c4,"FC Neto Período",  fmt(fc_total_net), "Resultado neto caja",  "#00C896" if fc_total_net>=0 else "#FF6B6B"),
        ]
        for col, lbl, val, sub, clr in fc_kpis:
            with col:
                st.markdown(f"""
                <div class="kpi-card" style="border-color:{clr};margin-bottom:16px;">
                  <div class="kpi-label">{lbl}</div>
                  <div class="kpi-value" style="color:{clr};">{val}</div>
                  <div class="kpi-sub">{sub}</div>
                </div>""", unsafe_allow_html=True)

        # Bar chart
        df_cf = pd.DataFrame(cf_data)
        cl, cr = st.columns([2,1])
        with cl:
            fig_cf = go.Figure()
            for serie, col in [("FC Operativo",d["color"]),("FC Financiero","#F5A623"),("FC Neto",d["accent"])]:
                fig_cf.add_bar(x=df_cf["mes"], y=df_cf[serie], name=serie,
                               marker_color=col, opacity=0.85)
            fig_cf.update_layout(**PLOTLY_LAYOUT, title="Flujo de Caja por Componente", height=300, barmode="group")
            st.plotly_chart(fig_cf, use_container_width=True)

        with cr:
            # Acumulado
            acum, vals_acum = 0, []
            for r in cf_data:
                acum += r["FC Neto"]
                vals_acum.append(acum)
            clr_acum = "#00C896" if vals_acum[-1] >= 0 else "#FF6B6B"
            fig_acum = go.Figure(go.Scatter(
                x=[r["mes"] for r in cf_data], y=vals_acum,
                fill="tozeroy", fillcolor=clr_acum+"20",
                line=dict(color=clr_acum, width=2.5),
                name="FC Acumulado",
            ))
            fig_acum.update_layout(**PLOTLY_LAYOUT, title="FC Neto Acumulado", height=300)
            st.plotly_chart(fig_acum, use_container_width=True)

        # FC Table
        st.markdown('<div class="section-label" style="margin-top:8px;">Estado de Flujo de Caja Detallado</div>', unsafe_allow_html=True)
        acum_vals, acum = [], 0
        for r in cf_data:
            acum += r["FC Neto"]
            acum_vals.append(acum)
        cf_rows = {
            "(+) Cobros de clientes":   [d["cobros"][i] for i in mx],
            "(−) Pagos operativos":     [-d["pagosOp"][i] for i in mx],
            "= FC OPERATIVO":           [r["FC Operativo"] for r in cf_data],
            "(−) Intereses bancarios":  [-d["intereses"][i] for i in mx],
            "(−) Gastos bancarios":     [-d["gastosBanc"][i] for i in mx],
            "(−) Otros pagos no op.":   [-d["pagosNoOpOtros"][i] for i in mx],
            "(+) Ingresos no op.":      [d["ingNoOp"][i] for i in mx],
            "= FC FINANCIERO":          [r["FC Financiero"] for r in cf_data],
            "= FC NETO DEL PERÍODO":    [r["FC Neto"] for r in cf_data],
            "FC NETO ACUMULADO":        acum_vals,
        }
        df_fc = pd.DataFrame(cf_rows, index=[months[i] for i in mx]).T
        df_fc["TOTAL"] = df_fc.sum(axis=1)
        df_fc = df_fc.map(lambda x: fmt(x))
        st.dataframe(df_fc, use_container_width=True)

    # ════════════════════ TAB 3: GRÁFICAS ════════════════════════════════════
    with tab3:
        mes_labels = [months[i] for i in mx]

        # Ingresos vs Utilidades
        fig1 = go.Figure()
        fig1.add_trace(go.Scatter(x=mes_labels, y=[get_ing(i) for i in mx],
            name="Ingresos", fill="tozeroy", fillcolor=d["color"]+"25",
            line=dict(color=d["color"],width=2.5)))
        fig1.add_trace(go.Scatter(x=mes_labels, y=[d["utOp"][i] for i in mx],
            name="Ut. Operacional", line=dict(color=d["accent"],width=2),
            mode="lines+markers", marker=dict(size=6)))
        fig1.add_trace(go.Scatter(x=mes_labels, y=[d["utNeta"][i] for i in mx],
            name="Ut. Neta", line=dict(color="#FF8FA3",width=2,dash="dot"),
            mode="lines+markers", marker=dict(size=5)))
        fig1.update_layout(**PLOTLY_LAYOUT, title=f"Ingresos vs Utilidades — {tipo_ing}", height=300)
        st.plotly_chart(fig1, use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            # Gastos apilados
            fig2 = go.Figure()
            for key, lbl, col in [("gastoAdm","G. Adm.",d["color"]),("gastoVtas","G. Ventas",d["accent"]),("gastoNoOp","G. No Op.","#FF6B6B")]:
                if tipo_gto in ("Todos", {"gastoAdm":"Administrativo","gastoVtas":"Ventas","gastoNoOp":"No Operacional"}[key]):
                    fig2.add_bar(x=mes_labels, y=[d[key][i] for i in mx], name=lbl, marker_color=col, opacity=0.85)
            fig2.update_layout(**PLOTLY_LAYOUT, title=f"Composición de Gastos — {tipo_gto}", height=280, barmode="stack")
            st.plotly_chart(fig2, use_container_width=True)

        with c2:
            # Evolución de márgenes
            fig3 = go.Figure()
            fig3.add_trace(go.Scatter(
                x=mes_labels,
                y=[round(d["utOp"][i]/get_ing(i)*100,2) if get_ing(i) else 0 for i in mx],
                name="Mg. Op. (%)", line=dict(color=d["color"],width=2.5),
                mode="lines+markers", marker=dict(size=6),
            ))
            fig3.add_trace(go.Scatter(
                x=mes_labels,
                y=[round(d["utNeta"][i]/get_ing(i)*100,2) if get_ing(i) else 0 for i in mx],
                name="Mg. Neto (%)", line=dict(color="#FF8FA3",width=2,dash="dot"),
                mode="lines+markers", marker=dict(size=5),
            ))
            fig3.update_layout(**PLOTLY_LAYOUT, title="Evolución de Márgenes (%)", height=280,
                yaxis=dict(ticksuffix="%", gridcolor="#0f111a", linecolor="rgba(0,0,0,0)"))
            st.plotly_chart(fig3, use_container_width=True)

        # Comparativo todas las empresas
        fig4 = go.Figure()
        colors_map = {"L3 INM":"#00C896","L3 Loft":"#4A90D9","Sebastián":"#F5A623","GL3":"#E85D75"}
        all_months_base = list(RAW["GL3"]["months"])
        for ent_key, clr in colors_map.items():
            y_vals = [RAW[ent_key]["utNeta"][i] if i < len(RAW[ent_key]["utNeta"]) else 0
                      for i in range(len(all_months_base))]
            fig4.add_trace(go.Scatter(
                x=all_months_base, y=y_vals, name=ent_key,
                line=dict(color=clr, width=2.5 if ent_key=="GL3" else 2,
                          dash="dot" if ent_key=="GL3" else "solid"),
                mode="lines+markers", marker=dict(size=6 if ent_key=="GL3" else 5),
            ))
        fig4.update_layout(**PLOTLY_LAYOUT, title="Comparativo Utilidad Neta — Todas las Empresas", height=300)
        st.plotly_chart(fig4, use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# ROUTER
# ══════════════════════════════════════════════════════════════════════════════
if not st.session_state.logged_in:
    show_login()
else:
    show_dashboard()
