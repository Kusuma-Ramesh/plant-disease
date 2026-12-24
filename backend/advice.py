# key: (severity, symptoms, treatment, prevention)
ADVICE = {
 "healthy": ("None", "No disease signs detected.", "No treatment needed.", "Keep monitoring weekly and avoid overwatering."),
 "lateblight": ("High", "Dark water-soaked patches that spread fast.", "Remove infected plants. Ask about mancozeb or metalaxyl products.", "Use certified seed and keep foliage dry."),
 "earlyblight": ("Medium", "Brown spots with concentric rings.", "Remove affected leaves. Ask about mancozeb or chlorothalonil.", "Rotate crops and mulch the soil."),
 "bacterialspot": ("Medium", "Small dark spots, often with yellow edges.", "Ask about copper-based sprays.", "Use clean seed and avoid overhead watering."),
 "leafmold": ("Medium", "Yellow patches above, mould below.", "Remove affected leaves. Ask about a suitable fungicide.", "Improve airflow and lower humidity."),
 "septoria": ("Medium", "Many small round spots with grey centres.", "Ask about chlorothalonil or copper products.", "Clear crop debris and water at the base."),
 "spidermite": ("Medium", "Fine speckling and webbing.", "Wash leaf undersides. Ask about neem oil or a miticide.", "Reduce dust and water stress."),
 "targetspot": ("Medium", "Brown lesions with target-like rings.", "Ask about a suitable fungicide.", "Space plants and remove debris."),
 "curlvirus": ("High", "Upward curling, yellow leaf edges.", "No cure. Remove infected plants.", "Control whiteflies and use resistant varieties."),
 "mosaic": ("High", "Mottled light and dark green pattern.", "No cure. Remove infected plants.", "Disinfect tools and wash hands."),
}

def advise(label: str) -> dict:
    key = "".join(c for c in label.lower() if c.isalpha())
    sev, sym, treat, prev = next((v for k, v in ADVICE.items() if k in key),
                                 ("Unknown", "Not listed.", "Consult an expert.", "Monitor the crop."))
    return {"severity": sev, "symptoms": sym, "prevention": prev,
            "treatment": treat + " Confirm product and dose with your agriculture officer."}
