"""Streamlit Cloud entry point: shows the Tailwind frontend and answers its API calls."""
import base64, pathlib, shutil, tempfile
import streamlit as st
import streamlit.components.v1 as components
from fastapi.testclient import TestClient
from backend.main import app

ROOT = pathlib.Path(__file__).resolve().parent
st.set_page_config(page_title="LeafScan", page_icon="🌿", layout="wide")
st.markdown("""<style>
header,footer,[data-testid="stToolbar"]{display:none!important}
.stApp{background:#050b12}
.block-container{padding:0!important;max-width:100%!important}
[data-testid="stVerticalBlock"]{gap:0}
iframe{height:100vh!important;width:100%!important}
</style>""", unsafe_allow_html=True)

@st.cache_resource
def build():
    """Copy the frontend and images into one folder that the component can serve."""
    out = pathlib.Path(tempfile.mkdtemp())
    for folder in ("library", "samples"):
        shutil.copytree(ROOT / folder, out / folder)
    shutil.copy(ROOT / "bridge.js", out)
    for name in ("index.html", "app.js", "style.css"):
        text = (ROOT / "frontend" / name).read_text(encoding="utf-8")
        text = text.replace("/library/", "library/").replace('"/samples/"', '"samples/"')
        text = text.replace('<script src="app.js', '<script src="bridge.js"></script><script src="app.js')
        (out / name).write_text(text, encoding="utf-8")
    return str(out)

@st.cache_resource
def client():
    return TestClient(app)

view = components.declare_component("leafscan", path=build())
request = view(response=st.session_state.get("response"), key="app", default=None)

if request and request["id"] != st.session_state.get("last_id"):
    files = None
    if "data" in request:
        files = {"file": (request["name"], base64.b64decode(request["data"]))}
    reply = client().request(request["method"], request["url"], files=files)
    st.session_state.last_id = request["id"]
    st.session_state.response = {"id": request["id"], "status": reply.status_code, "body": reply.text}
    st.rerun()
