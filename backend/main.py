import base64, csv, io, json, logging, os, pathlib, sqlite3, time
from contextlib import closing
import matplotlib, numpy as np, tensorflow as tf
from fastapi import FastAPI, File, HTTPException, Response, UploadFile
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps
from .advice import advise

ROOT = pathlib.Path(__file__).resolve().parent.parent
MODELS = pathlib.Path(os.getenv("MODEL_DIR", ROOT / "models"))
MAX_BYTES = 8 * 1024 * 1024
DB = ROOT / "history.db"

def query(sql, args=()):
    with closing(sqlite3.connect(DB)) as con, con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(sql, args).fetchall()]

query("CREATE TABLE IF NOT EXISTS scans(id INTEGER PRIMARY KEY, ts TEXT DEFAULT (datetime('now','localtime')),"
      " file TEXT, label TEXT, confidence REAL, severity TEXT)")
log = logging.getLogger("uvicorn.error")
app = FastAPI(title="Plant Disease Detection API", version="1.0")
model = grad_model = None
load_error = ""
classes = []
try:
    model = tf.keras.models.load_model(MODELS / "model.keras")
    # The saved model keeps its random augmentation layers active at inference; make them pass-throughs
    for layer in model.layers:
        if type(layer).__name__.startswith("Random"):
            layer.call = lambda inputs, *args, **kwargs: inputs
    classes = json.loads((MODELS / "classes.json").read_text())
    grad_model = tf.keras.Model(model.inputs, [model.get_layer("top_activation").output, model.output])
except Exception as e:
    missing = [n for n in ("model.keras", "classes.json") if not (MODELS / n).exists()]
    load_error = (f"Missing {', '.join(missing)} in {MODELS}" if missing else f"{type(e).__name__}: {e}"[:300])
    log.exception("Model not loaded: %s", load_error)

def gradcam(x):
    with tf.GradientTape() as tape:
        conv, preds = grad_model(x, training=False)
        idx = int(tf.argmax(preds[0]))
        score = preds[:, idx]
    grads = tape.gradient(score, conv)
    cam = tf.nn.relu(tf.reduce_sum(conv * tf.reduce_mean(grads, axis=(1, 2), keepdims=True), axis=-1))[0]
    return (cam / (tf.reduce_max(cam) + 1e-8)).numpy(), preds.numpy()[0]

def data_url(img):
    buf = io.BytesIO(); img.save(buf, "JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()

@app.get("/api/health")
def health():
    return {"model_loaded": model is not None, "classes": len(classes), "error": load_error}

@app.post("/api/predict")
def predict(file: UploadFile = File(...)):
    if model is None:
        raise HTTPException(503, "Model not loaded. Train it and add it to models/.")
    raw = file.file.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, "Image must be under 8 MB.")
    try:
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
    except Exception:
        raise HTTPException(400, "That file is not a readable image.")
    start = time.perf_counter()
    gray = np.asarray(img.convert("L").resize((224, 224)), dtype="float32")
    lap = 4 * gray[1:-1, 1:-1] - gray[:-2, 1:-1] - gray[2:, 1:-1] - gray[1:-1, :-2] - gray[1:-1, 2:]
    quality = [msg for bad, msg in ((lap.var() < 60, "Image looks blurry"), (gray.mean() < 50, "Image is too dark"),
                                    (gray.mean() > 215, "Image is overexposed")) if bad]
    small = img.resize((224, 224), Image.BILINEAR)
    cam, probs = gradcam(np.asarray(small, dtype="float32")[None])
    heat = np.array(Image.fromarray(np.uint8(cam * 255)).resize((224, 224))) / 255
    colour = Image.fromarray(np.uint8(matplotlib.colormaps["jet"](heat)[..., :3] * 255))
    top = [{"label": classes[i], "confidence": float(probs[i])} for i in probs.argsort()[::-1][:3]]
    info = advise(top[0]["label"])
    ms = round((time.perf_counter() - start) * 1000)
    query("INSERT INTO scans(file,label,confidence,severity) VALUES(?,?,?,?)",
          (file.filename, top[0]["label"], top[0]["confidence"], info["severity"]))
    return {**top[0], **info, "top": top, "uncertain": top[0]["confidence"] < 0.6,
            "original": data_url(small), "heatmap": data_url(Image.blend(small, colour, 0.45)),
            "latency_ms": ms, "quality": quality}

@app.get("/api/history")
def history():
    return {"items": query("SELECT * FROM scans ORDER BY id DESC LIMIT 100"),
            "stats": query("SELECT COUNT(*) total, COALESCE(SUM(severity!='None'),0) diseased,"
                           " COALESCE(AVG(confidence),0) avg FROM scans")[0]}

@app.delete("/api/history")
def clear():
    query("DELETE FROM scans")
    return {"ok": True}

@app.get("/api/export")
def export():
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "time", "file", "label", "confidence", "severity"])
    for r in query("SELECT * FROM scans ORDER BY id"):
        r["file"] = "'" + r["file"] if str(r["file"]).startswith(("=", "+", "-", "@")) else r["file"]
        w.writerow(r.values())
    return Response(buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=scans.csv"})

@app.get("/api/metrics")
def metrics():
    report, matrix = MODELS / "report.txt", MODELS / "confusion_matrix.png"
    return {"report": report.read_text() if report.exists() else None,
            "matrix": data_url(Image.open(matrix).convert("RGB")) if matrix.exists() else None}

@app.get("/api/samples")
def samples():
    return [f.name for f in sorted((ROOT / "samples").glob("*.jpg"))]

@app.get("/api/library")
def library():
    return [{"name": f.stem, **advise(f.stem)} for f in sorted((ROOT / "library").glob("*.jpg"))]

app.mount("/library", StaticFiles(directory=ROOT / "library"))
app.mount("/samples", StaticFiles(directory=ROOT / "samples"))
app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True))