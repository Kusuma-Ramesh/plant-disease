"""Train baseline CNN + EfficientNetB0, evaluate on a held-out test set.
python training/train.py --data <folder that directly contains the class folders>"""
import argparse, json, pathlib
import numpy as np, tensorflow as tf, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from tensorflow.keras import layers as L
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, ConfusionMatrixDisplay
from sklearn.utils.class_weight import compute_class_weight

p = argparse.ArgumentParser()
p.add_argument("--data", required=True); p.add_argument("--out", default="models")
p.add_argument("--epochs", type=int, default=8); p.add_argument("--fine", type=int, default=8)
a = p.parse_args()
out = pathlib.Path(a.out); out.mkdir(exist_ok=True)
dirs = sorted(d for d in pathlib.Path(a.data).iterdir() if d.is_dir())
files, y = [], []
for i, d in enumerate(dirs):
    for f in d.iterdir():
        if f.suffix.lower() in {".jpg", ".jpeg", ".png"}:
            files.append(str(f)); y.append(i)
names, n = [d.name for d in dirs], len(dirs)
xtr, xte, ytr, yte = train_test_split(files, y, test_size=0.3, stratify=y, random_state=42)
xva, xte, yva, yte = train_test_split(xte, yte, test_size=0.5, stratify=yte, random_state=42)

def load(f, label):
    img = tf.io.decode_image(tf.io.read_file(f), channels=3, expand_animations=False)
    return tf.image.resize(img, (224, 224)), label
def ds(x, t, train=False):
    d = tf.data.Dataset.from_tensor_slices((x, t))
    if train: d = d.shuffle(len(x))
    return d.map(load, num_parallel_calls=tf.data.AUTOTUNE).batch(32).prefetch(tf.data.AUTOTUNE)
train, val, test = ds(xtr, ytr, True), ds(xva, yva), ds(xte, yte)
weights = dict(enumerate(compute_class_weight("balanced", classes=np.arange(n), y=ytr)))

def augmented():
    inp = tf.keras.Input((224, 224, 3))
    x = L.RandomFlip()(inp); x = L.RandomRotation(0.15)(x)
    x = L.RandomZoom(0.15)(x); x = L.RandomBrightness(0.15)(x)
    return inp, x
def fit(m, lr, epochs, name):
    m.compile(tf.keras.optimizers.Adam(lr), "sparse_categorical_crossentropy", metrics=["accuracy"])
    return m.fit(train, validation_data=val, epochs=epochs, class_weight=weights, callbacks=[
        tf.keras.callbacks.EarlyStopping(patience=3, restore_best_weights=True),
        tf.keras.callbacks.CSVLogger(out / f"{name}.csv")])

inp, x = augmented(); x = L.Rescaling(1 / 255)(x)
for c in (32, 64, 128):
    x = L.MaxPooling2D()(L.Conv2D(c, 3, activation="relu")(x))
x = L.Dense(n, activation="softmax")(L.GlobalAveragePooling2D()(x))
baseline = tf.keras.Model(inp, x)
fit(baseline, 1e-3, a.epochs, "baseline")
base_acc = baseline.evaluate(test)[1]

# EfficientNet normalises 0-255 pixels internally
inp, x = augmented()
base = tf.keras.applications.EfficientNetB0(include_top=False, input_tensor=x)
base.trainable = False
x = L.Dropout(0.3)(L.GlobalAveragePooling2D()(base.output))
model = tf.keras.Model(inp, L.Dense(n, activation="softmax")(x))
fit(model, 1e-3, a.epochs, "transfer")
base.trainable = True
for i, l in enumerate(base.layers):
    l.trainable = i >= len(base.layers) - 30 and not isinstance(l, L.BatchNormalization)
fit(model, 1e-5, a.fine, "finetune")

pred = model.predict(test).argmax(1)
report = classification_report(yte, pred, target_names=names, digits=4)
(out / "report.txt").write_text(f"Baseline test accuracy: {base_acc:.4f}\n\nEfficientNetB0:\n{report}")
print(report)
fig, ax = plt.subplots(figsize=(14, 14))
ConfusionMatrixDisplay.from_predictions(yte, pred, display_labels=names, ax=ax,
                                        xticks_rotation=90, colorbar=False)
fig.tight_layout(); fig.savefig(out / "confusion_matrix.png", dpi=150)
model.save(out / "model.keras")
(out / "classes.json").write_text(json.dumps(names))
