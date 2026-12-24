import base64, io
from types import SimpleNamespace
import pandas as pd
import streamlit as st
from backend import main as core

st.set_page_config(page_title="LeafScan", page_icon="🌿", layout="wide")

def nice(label):
    return " ".join(label.replace("_", " ").split())

def image(url):
    return base64.b64decode(url.split(",")[1])

@st.cache_data(show_spinner="Analysing…", max_entries=100)
def diagnose(data, name):
    return core.predict(SimpleNamespace(file=io.BytesIO(data), filename=name))

def safe(data, name):
    try:
        return diagnose(data, name)
    except core.HTTPException as e:
        st.error(f"{name}: {e.detail}")

st.title("🌿 LeafScan")
st.caption("Explainable disease detection for pepper, potato and tomato leaves")
if core.model is None:
    st.error(f"Model not loaded. {core.load_error}")
    st.stop()
single, field, analytics, performance = st.tabs(["Diagnose", "Field scan", "Analytics", "Model"])

with single:
    source = st.radio("Image source", ["Upload", "Camera", "Sample"], horizontal=True)
    if source == "Upload":
        f = st.file_uploader("Leaf photo", type=["jpg", "jpeg", "png"])
    elif source == "Camera":
        f = st.camera_input("Take a photo")
    else:
        choice = st.selectbox("Sample leaf", core.samples(), format_func=lambda n: nice(n[:-4]))
        f = core.ROOT / "samples" / choice
    if f:
        data = f.read_bytes() if source == "Sample" else f.getvalue()
        r = safe(data, f.name)
        if r:
            left, right = st.columns(2)
            left.image(image(r["original"]), caption="Leaf", width="stretch")
            right.image(image(r["heatmap"]), caption="Grad-CAM: where the model looked", width="stretch")
            st.subheader(nice(r["label"]))
            a, b, c = st.columns(3)
            a.metric("Confidence", f"{r['confidence']:.1%}")
            b.metric("Severity", r["severity"])
            c.metric("Latency", f"{r['latency_ms']} ms")
            warnings = r["quality"] + (["Low confidence, retake the photo"] if r["uncertain"] else [])
            if warnings:
                st.warning(". ".join(warnings))
            for t in r["top"]:
                st.progress(t["confidence"], text=f"{nice(t['label'])}: {t['confidence']:.1%}")
            for key in ("symptoms", "treatment", "prevention"):
                st.markdown(f"**{key.title()}:** {r[key]}")
            report = "\n".join(f"{k}: {r[k]}" for k in ("label", "confidence", "severity", "treatment", "prevention"))
            st.download_button("Download report", report, "diagnosis.txt")

with field:
    files = st.file_uploader("Photos from one plot (up to 50)", type=["jpg", "jpeg", "png"],
                             accept_multiple_files=True, key="batch")
    results = [(f.name, safe(f.getvalue(), f.name)) for f in files[:50]]
    table = pd.DataFrame([{"File": n, "Result": nice(r["label"]), "Confidence": f"{r['confidence']:.1%}",
                           "Severity": r["severity"]} for n, r in results if r])
    if not table.empty:
        st.metric("Healthy share", f"{(table['Severity'] == 'None').mean():.0%}")
        st.bar_chart(table["Result"].value_counts(), horizontal=True)
        st.dataframe(table, hide_index=True, width="stretch")

with analytics:
    h = core.history()
    a, b, c = st.columns(3)
    a.metric("Total scans", h["stats"]["total"])
    b.metric("Diseased", h["stats"]["diseased"])
    c.metric("Average confidence", f"{h['stats']['avg']:.1%}")
    if h["items"]:
        past = pd.DataFrame(h["items"])
        st.bar_chart(past["label"].map(nice).value_counts(), horizontal=True)
        st.dataframe(past, hide_index=True, width="stretch")
        st.download_button("Export CSV", past.to_csv(index=False), "scans.csv")

with performance:
    m = core.metrics()
    st.code(m["report"] or "Add report.txt to models/")
    if m["matrix"]:
        st.image(image(m["matrix"]), caption="Confusion matrix")
