# Automated Plant Disease Detection (LeafScan)
Leaf disease detection with EfficientNetB0 transfer learning and Grad-CAM.

**Live app:** https://plant-disease-hobdtnasok7rv6quhcjyg9.streamlit.app/

## Features
Single-leaf diagnosis (upload or camera), heatmap, confidence, treatment advice, field inspection (batch), disease library, outbreak risk (weather rule of thumb), analytics and CSV export.

## Dataset and preprocessing
[PlantVillage (emmarex)](https://www.kaggle.com/datasets/emmarex/plantdisease): 20,638 images, 15 classes of pepper, potato and tomato.
Images are resized to 224x224 and augmented (flip, rotation, zoom, brightness). The data is split 70/15/15, with class weights for imbalance.
The baseline CNN scales pixels to 0-1; EfficientNet scales internally.

## Results (test set, 3,096 images)
| Model | Accuracy |
|---|---|
| Baseline CNN | 68.64% |
| EfficientNetB0, fine-tuned | 94.06% |

Full metrics: `models/report.txt` and `models/confusion_matrix.png`.

## Run locally
    pip install -r requirements.txt
    python run.py                        # web app, http://localhost:8000
    streamlit run streamlit_app.py       # Streamlit wrapper, http://localhost:8501

## Retrain (GPU)
    python training/train.py --data <folder containing the class folders>

## Deployment
Streamlit Community Cloud, main file `streamlit_app.py`. `bridge.js` connects the web frontend to the Python model.

## Limitations
Trained on plain-background photos, so field accuracy will likely be lower. Non-leaf images still get a label. Advice is general and not expert-reviewed. There is no login and scan history is shared.
