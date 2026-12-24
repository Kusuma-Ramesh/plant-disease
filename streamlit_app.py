import base64, io
from types import SimpleNamespace
import numpy as np, pandas as pd, streamlit as st
from PIL import Image
from backend import main as core
from backend.advice import advise

st.set_page_config(page_title="LeafScan", page_icon="🌿", layout="centered")
LIB = {p.stem: p for p in sorted((core.ROOT / "library").glob("*.jpg"))}
S = st.session_state
S.setdefault("page", "welcome")

st.markdown("""<style>
.block-container{max-width:520px;padding:2rem 1rem 8rem}
h1,h2,h3{color:#1f3521}
.stButton button,.stDownloadButton button{border-radius:99px;width:100%}
[data-testid="stImage"] img{border-radius:18px}
[data-testid="stHorizontalBlock"]{flex-wrap:nowrap;gap:.6rem}
[data-testid="stColumn"]{min-width:0!important}
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:20px}
.st-key-nav{position:fixed;bottom:0;left:0;right:0;z-index:99;background:#eef4e6;padding:.7rem;border-radius:24px 24px 0 0;display:flex;align-items:center}
.st-key-nav>div{margin:auto}
.hero{background:radial-gradient(circle,#dcebcb,#fff 70%);text-align:center;padding:2rem 0}
.hero img{width:230px;border-radius:50%;box-shadow:0 20px 40px #3d5a2b40}
.banner{background:#e3eed5;border-radius:22px;padding:1rem 1.2rem;margin:.5rem 0}
</style>""", unsafe_allow_html=True)

def nice(label):
    return " ".join(label.replace("_", " ").split())

def go(page, item=None):
    S.page, S.item = page, item

def decode(url):
    return base64.b64decode(url.split(",")[1])

def looks_like_leaf(data):
    try:
        hsv = np.asarray(Image.open(io.BytesIO(data)).convert("RGB").resize((128, 128)).convert("HSV"))
    except Exception:
        return True  # let the backend report unreadable files
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    return ((h > 12) & (h < 115) & (s > 50) & (v > 40)).mean() > 0.08

@st.cache_data(show_spinner="Scanning…", max_entries=100)
def diagnose(data, name):
    return core.predict(SimpleNamespace(file=io.BytesIO(data), filename=name))

def safe(data, name):
    try:
        return diagnose(data, name)
    except core.HTTPException as e:
        st.error(e.detail)

@st.dialog("No leaf found")
def no_leaf():
    st.write("We could not detect a leaf. Retake the photo with one leaf filling the frame.")
    if st.button("Retake photo", type="primary"):
        S.shot = S.get("shot", 0) + 1
        st.rerun()

def sheet(info):
    with st.container(border=True):
        for icon, key in (("🔎", "symptoms"), ("💊", "treatment"), ("🛡️", "prevention")):
            st.markdown(f"#### {icon} {key.title()}\n{info[key]}")

def cards(names, prefix):
    for i in range(0, len(names), 2):
        for col, name in zip(st.columns(2), names[i:i + 2]):
            col.image(str(LIB[name]), width="stretch")
            col.button(nice(name), key=prefix + name, on_click=go, args=("detail", name))

if S.page == "welcome":
    pic = base64.b64encode(LIB["Pepper__bell___healthy"].read_bytes()).decode()
    st.markdown(f'<div class="hero"><p>Welcome to</p><h1>Leaf<span style="color:#8aa86a">Scan</span></h1>'
                f'<img src="data:image/jpeg;base64,{pic}" alt="Healthy leaf">'
                '<p>Find plant disease and treatment in seconds.</p></div>', unsafe_allow_html=True)
    st.button("Get started →", type="primary", on_click=go, args=("home",))
    st.stop()

if core.model is None:
    st.error(f"Model not loaded. {core.load_error}")
    st.stop()

if S.page == "home":
    st.markdown("### Find plant disease health solutions")
    term = st.text_input("Search", placeholder="Search a disease", label_visibility="collapsed")
    crop = st.pills("Categories", ["Tomato", "Potato", "Pepper"])
    st.markdown('<div class="banner"><b>Your plants’ health is our mission</b><br>'
                'Take a photo of a leaf to check it.</div>', unsafe_allow_html=True)
    st.button("📷 Scan a leaf", type="primary", on_click=go, args=("scan",))
    names = [n for n in LIB if (not crop or n.startswith(crop)) and term.lower() in nice(n).lower()
             and (crop or term or not n.endswith("healthy"))]
    st.markdown("#### Common problems" if not (crop or term) else f"#### {len(names)} results")
    cards(names if crop or term else names[:6], "home")

elif S.page == "detail":
    st.button("← Back", on_click=go, args=("home",))
    st.image(str(LIB[S.item]), width="stretch")
    info = advise(S.item)
    st.subheader(nice(S.item))
    st.caption(f"Severity: {info['severity']}")
    sheet(info)

elif S.page == "scan":
    st.markdown("### Scan a leaf")
    mode = st.segmented_control("Source", ["Camera", "Gallery", "Field batch"], default="Gallery")
    key = f"{mode}{S.get('shot', 0)}"
    if mode == "Field batch":
        files = st.file_uploader("Up to 50 photos", ["jpg", "jpeg", "png"], True, key=key)
        rows = [r for f in files[:50] if (r := safe(f.getvalue(), f.name))]
        if rows:
            st.metric("Healthy share", f"{np.mean([r['severity'] == 'None' for r in rows]):.0%}")
            st.bar_chart(pd.Series([nice(r["label"]) for r in rows]).value_counts(), horizontal=True)
    else:
        f = (st.camera_input("Take a photo", key=key) if mode == "Camera"
             else st.file_uploader("Choose a photo", ["jpg", "jpeg", "png"], key=key))
        if f:
            data = f.getvalue()
            if not looks_like_leaf(data):
                no_leaf()
            elif r := safe(data, f.name):
                a, b = st.columns(2)
                a.image(decode(r["original"]), caption="Your leaf", width="stretch")
                b.image(decode(r["heatmap"]), caption="Model focus", width="stretch")
                st.subheader(nice(r["label"]))
                a, b = st.columns(2)
                a.metric("Confidence", f"{r['confidence']:.1%}")
                b.metric("Severity", r["severity"])
                if r["quality"] or r["uncertain"]:
                    st.warning(". ".join(r["quality"] + ["Low confidence, retake the photo"] * r["uncertain"]))
                sheet(r)
                text = "\n".join(f"{k}: {r[k]}" for k in ("label", "confidence", "severity", "treatment", "prevention"))
                st.download_button("Download report", text, "diagnosis.txt")

elif S.page == "history":
    st.markdown("### My scans")
    h = core.history()
    a, b, c = st.columns(3)
    a.metric("Scans", h["stats"]["total"])
    b.metric("Diseased", h["stats"]["diseased"])
    c.metric("Confidence", f"{h['stats']['avg']:.0%}")
    for r in h["items"][:20]:
        with st.container(border=True):
            st.markdown(f"**{nice(r['label'])}**")
            st.caption(f"{r['ts']} · {r['confidence']:.1%} · severity {r['severity']}")
    if h["items"]:
        st.download_button("Export CSV", pd.DataFrame(h["items"]).to_csv(index=False), "scans.csv")

else:
    st.markdown("### Model performance")
    m = core.metrics()
    st.code(m["report"] or "Add report.txt to models/")
    if m["matrix"]:
        st.image(decode(m["matrix"]), width="stretch")

with st.container(key="nav"):
    pages = {"home": "🏠 Home", "scan": "📷 Scan", "history": "🕘 History", "model": "📊 Model"}
    S.tab = S.page if S.page in pages else "home"
    st.segmented_control("Menu", list(pages), format_func=pages.get, key="tab", label_visibility="collapsed",
                         on_change=lambda: go(S.tab or "home"))
