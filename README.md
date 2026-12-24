# Automated Plant Disease Detection
FastAPI backend, web frontend, EfficientNetB0 with Grad-CAM.

## 1. Model
Copy everything in results.zip's models folder (model.keras, classes.json, report.txt, confusion_matrix.png) into models/.

## Retraining (Kaggle GPU)
Upload training/train.py, then:
`python train.py --data /path/to/class_folders --out /kaggle/working/models`
Download model.keras and classes.json into `models/`. Keep report.txt, confusion_matrix.png and the CSV logs for your report.

## 2. Run locally
    pip install -r requirements.txt
    uvicorn backend.main:app --reload
Open http://localhost:8000. API docs: /docs
Use the same TensorFlow version as training (check `tf.__version__`).

## 3. Deploy
Create a Docker Space on Hugging Face and push this folder, including models/ (use Git LFS for the model).

## Limits
History is stored in history.db and has no login, so do not expose it publicly with private data.
Trained on plain-background lab photos; field accuracy will likely be lower. Non-leaf images still get a label. Advice is general guidance.
