import os
import json
import urllib.request
import urllib.parse
import pandas as pd
import numpy as np
from flask import Flask, render_template, request

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.metrics import accuracy_score, f1_score

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
CSV_PATH = os.path.join(BASE_DIR, "weather_classification_data.csv")

os.makedirs(TEMPLATES_DIR, exist_ok=True)
app = Flask(__name__, template_folder=TEMPLATES_DIR)

TURKIYE_10_SEHIR = [
    {"ad": "İstanbul", "alt": "Marmara", "lat": 41.0082, "lon": 28.9784, "temp": 11.0, "nem": 76, "durum": "Bulutlu", "ikon": "cloudy"},
    {"ad": "Ankara", "alt": "İç Anadolu", "lat": 39.9334, "lon": 32.8597, "temp": 4.0, "nem": 71, "durum": "Parçalı Bulutlu", "ikon": "cloudy"},
    {"ad": "İzmir", "alt": "Ege", "lat": 38.4237, "lon": 27.1428, "temp": 15.0, "nem": 64, "durum": "Güneşli", "ikon": "sunny"},
    {"ad": "Antalya", "alt": "Akdeniz", "lat": 36.8969, "lon": 30.7133, "temp": 18.0, "nem": 61, "durum": "Güneşli", "ikon": "sunny"},
    {"ad": "Bursa", "alt": "Marmara", "lat": 40.1885, "lon": 29.0610, "temp": 10.0, "nem": 74, "durum": "Bulutlu", "ikon": "cloudy"},
    {"ad": "Adana", "alt": "Akdeniz", "lat": 37.0000, "lon": 35.3213, "temp": 17.0, "nem": 58, "durum": "Güneşli", "ikon": "sunny"},
    {"ad": "Konya", "alt": "İç Anadolu", "lat": 37.8746, "lon": 32.4932, "temp": 5.0, "nem": 68, "durum": "Açık", "ikon": "sunny"},
    {"ad": "Gaziantep", "alt": "Güneydoğu", "lat": 37.0662, "lon": 37.3833, "temp": 9.0, "nem": 55, "durum": "Açık", "ikon": "sunny"},
    {"ad": "Trabzon", "alt": "Karadeniz", "lat": 41.0027, "lon": 39.7168, "temp": 12.0, "nem": 83, "durum": "Yağmurlu", "ikon": "rainy"},
    {"ad": "Eskişehir", "alt": "İç Anadolu", "lat": 39.7767, "lon": 30.5206, "temp": 5.0, "nem": 70, "durum": "Bulutlu", "ikon": "cloudy"},
]

DUNYA_ULKELER = [
    {"ad": "Londra", "alt": "Birleşik Krallık", "lat": 51.5072, "lon": -0.1276, "temp": 8.0, "nem": 81, "durum": "Yağmurlu", "ikon": "rainy"},
    {"ad": "Berlin", "alt": "Almanya", "lat": 52.5200, "lon": 13.4050, "temp": 3.0, "nem": 79, "durum": "Bulutlu", "ikon": "cloudy"},
    {"ad": "Paris", "alt": "Fransa", "lat": 48.8566, "lon": 2.3522, "temp": 7.0, "nem": 75, "durum": "Bulutlu", "ikon": "cloudy"},
    {"ad": "Tokyo", "alt": "Japonya", "lat": 35.6762, "lon": 139.6503, "temp": 11.0, "nem": 52, "durum": "Güneşli", "ikon": "sunny"},
    {"ad": "New York", "alt": "ABD", "lat": 40.7128, "lon": -74.0060, "temp": 4.0, "nem": 63, "durum": "Açık", "ikon": "sunny"},
    {"ad": "Roma", "alt": "İtalya", "lat": 41.9028, "lon": 12.4964, "temp": 13.0, "nem": 67, "durum": "Güneşli", "ikon": "sunny"},
    {"ad": "Seul", "alt": "Güney Kore", "lat": 37.5665, "lon": 126.9780, "temp": 2.0, "nem": 59, "durum": "Açık", "ikon": "sunny"},
]

STATE = {
    "ready": False,
    "error": None,
    "summary": {},
    "models_table": [],
    "top_features": [],
    "feature_cols": [],
    "feature_icons": {},
    "encoders": {},
    "target_encoder": None,
    "dt_model": None,
    "knn_model": None,
    "nb_model": None,
    "scaler": None,
    "presets": {},
}


def wmo_kodu_coz(code):
    try:
        c = int(code)
    except Exception:
        return "Bulutlu", "cloudy"
    if c == 0:
        return "Açık / Güneşli", "sunny"
    if c in (1, 2):
        return "Parçalı Bulutlu", "cloudy"
    if c == 3:
        return "Bulutlu", "cloudy"
    if c in (45, 48):
        return "Sisli", "cloudy"
    if c in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82):
        return "Yağmurlu", "rainy"
    if c in (71, 73, 75, 77, 85, 86):
        return "Karlı", "snowy"
    if c in (95, 96, 99):
        return "Fırtınalı", "rainy"
    return "Bulutlu", "cloudy"


def canli_hava_getir(liste):
    if not liste:
        return []
    lats = ",".join(str(x["lat"]) for x in liste)
    lons = ",".join(str(x["lon"]) for x in liste)
    query = urllib.parse.urlencode({
        "latitude": lats,
        "longitude": lons,
        "current": "temperature_2m,relative_humidity_2m,weather_code",
        "timezone": "auto",
    })
    url = f"https://api.open-meteo.com/v1/forecast?{query}"

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "WeatherPanel/1.0"})
        with urllib.request.urlopen(req, timeout=4) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        kayitlar = data if isinstance(data, list) else [data]
        sonuc = []
        for item, kayit in zip(liste, kayitlar):
            curr = kayit.get("current") or {}
            temp = curr.get("temperature_2m", item["temp"])
            nem = curr.get("relative_humidity_2m", item["nem"])
            code = curr.get("weather_code", 3)
            durum, ikon = wmo_kodu_coz(code)
            sonuc.append({
                **item,
                "temp": round(float(temp), 1),
                "nem": int(round(float(nem))),
                "durum": durum,
                "ikon": ikon,
                "canli": True,
            })
        return sonuc
    except Exception:
        return [{**item, "canli": False} for item in liste]


def hava_ikonu_bul(etiket):
    s = str(etiket).lower()
    if any(k in s for k in ["sun", "clear", "güneş", "açık"]):
        return "sunny"
    if any(k in s for k in ["rain", "drizzle", "shower", "storm", "yağmur", "sağanak", "fırtına"]):
        return "rainy"
    if any(k in s for k in ["snow", "ice", "frost", "kar", "buz"]):
        return "snowy"
    if any(k in s for k in ["cloud", "overcast", "fog", "mist", "bulut", "sis"]):
        return "cloudy"
    return "default"


def ozellik_ikonu_bul(col_adi):
    s = str(col_adi).lower()
    if any(k in s for k in ["temp", "sıcak"]):
        return "temp"
    if any(k in s for k in ["humid", "nem"]):
        return "humidity"
    if any(k in s for k in ["wind", "rüzgar", "rüzgâr"]):
        return "wind"
    if any(k in s for k in ["press", "basınç"]):
        return "pressure"
    if any(k in s for k in ["cloud", "bulut"]):
        return "cloud"
    if any(k in s for k in ["precip", "rain", "yağış", "yağmur"]):
        return "rain"
    if any(k in s for k in ["loc", "region", "city", "konum", "şehir", "bölge"]):
        return "location"
    if any(k in s for k in ["uv", "season", "mevsim"]):
        return "sun"
    return "param"


def ornek_veri_uret(n=400):
    rng = np.random.default_rng(42)
    sclasses = ["Sunny", "Cloudy", "Rainy", "Snowy"]
    rows = []
    for _ in range(n):
        w = rng.choice(sclasses)
        if w == "Sunny":
            temp = rng.normal(28, 4)
            hum = rng.normal(42, 10)
            wind = rng.normal(8, 3)
            press = rng.normal(1018, 5)
            cloud = rng.choice(["Clear", "Partly Cloudy"])
            loc = rng.choice(["Coastal", "Inland", "Mountain"])
        elif w == "Cloudy":
            temp = rng.normal(18, 4)
            hum = rng.normal(65, 10)
            wind = rng.normal(12, 4)
            press = rng.normal(1012, 6)
            cloud = rng.choice(["Partly Cloudy", "Overcast"])
            loc = rng.choice(["Coastal", "Inland", "Mountain"])
        elif w == "Rainy":
            temp = rng.normal(14, 3.5)
            hum = rng.normal(86, 7)
            wind = rng.normal(18, 5)
            press = rng.normal(1002, 6)
            cloud = rng.choice(["Overcast", "Partly Cloudy"])
            loc = rng.choice(["Coastal", "Inland"])
        else:
            temp = rng.normal(-3, 4)
            hum = rng.normal(78, 9)
            wind = rng.normal(15, 5)
            press = rng.normal(1008, 7)
            cloud = rng.choice(["Overcast", "Partly Cloudy"])
            loc = rng.choice(["Mountain", "Inland"])

        rows.append({
            "Temperature": round(float(temp), 1),
            "Humidity": round(float(np.clip(hum, 15, 100)), 1),
            "Wind Speed": round(float(max(0.5, wind)), 1),
            "Atmospheric Pressure": round(float(press), 1),
            "Cloud Cover": cloud,
            "Location": loc,
            "Weather Type": w,
        })
    return pd.DataFrame(rows)


def veriyi_temizle_ve_egit():
    if os.path.exists(CSV_PATH):
        df_raw = pd.read_csv(CSV_PATH)
        kaynak = "weather_classification_data.csv"
    else:
        df_raw = ornek_veri_uret()
        kaynak = "Dahili Örnek Veri (CSV bulunamadı)"

    ham_satir = len(df_raw)
    df = df_raw.drop_duplicates().copy()

    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    cat_cols = df.select_dtypes(exclude=[np.number]).columns.tolist()

    for col in num_cols:
        if df[col].isna().any():
            df[col] = df[col].fillna(df[col].median())

    for col in cat_cols:
        if df[col].isna().any():
            mode_s = df[col].mode()
            df[col] = df[col].fillna(mode_s[0] if len(mode_s) > 0 else "Unknown")

    for col in num_cols:
        q1 = df[col].quantile(0.25)
        q3 = df[col].quantile(0.75)
        iqr = q3 - q1
        if iqr > 0:
            alt = q1 - 1.5 * iqr
            ust = q3 + 1.5 * iqr
            df[col] = df[col].clip(lower=alt, upper=ust)

    hedef_col = "Weather Type" if "Weather Type" in df.columns else df.columns[-1]
    X = df.drop(columns=[hedef_col]).copy()
    y = df[hedef_col].astype(str)
    feature_cols = X.columns.tolist()
    feature_icons = {col: ozellik_ikonu_bul(col) for col in feature_cols}

    encoders = {}
    for col in X.select_dtypes(exclude=[np.number]).columns:
        le = LabelEncoder()
        X[col] = le.fit_transform(X[col].astype(str))
        encoders[col] = le

    target_encoder = LabelEncoder()
    y_enc = target_encoder.fit_transform(y)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y_enc, test_size=0.2, random_state=42, stratify=y_enc
    )

    scaler = StandardScaler()
    X_train_sc = scaler.fit_transform(X_train)
    X_test_sc = scaler.transform(X_test)

    dt_model = DecisionTreeClassifier(max_depth=10, random_state=42)
    knn_model = KNeighborsClassifier(n_neighbors=5)
    nb_model = GaussianNB()

    model_calistirmalari = [
        ("Karar Ağacı", "Ham Özellikler", dt_model, X_train, X_test),
        ("KNN (k=5)", "StandardScaler", knn_model, X_train_sc, X_test_sc),
        ("Naive Bayes", "StandardScaler", nb_model, X_train_sc, X_test_sc),
    ]

    models_table = []
    for ad, olcek, mdl, tr, te in model_calistirmalari:
        mdl.fit(tr, y_train)
        pred = mdl.predict(te)
        acc = round(float(accuracy_score(y_test, pred)) * 100, 2)
        f1 = round(float(f1_score(y_test, pred, average="weighted")) * 100, 2)
        models_table.append({
            "ad": ad,
            "olcek": olcek,
            "accuracy": acc,
            "f1": f1,
        })

    models_table.sort(key=lambda item: item["accuracy"], reverse=True)
    for idx, item in enumerate(models_table):
        item["en_iyi"] = (idx == 0)

    onem_df = pd.DataFrame({
        "ozellik": feature_cols,
        "onem": dt_model.feature_importances_,
    }).sort_values("onem", ascending=False)

    max_onem = float(onem_df["onem"].max()) if len(onem_df) > 0 else 0.0
    top_features = []
    for _, r in onem_df.head(6).iterrows():
        yuzde = round(float(r["onem"]) * 100, 1)
        genislik = round((float(r["onem"]) / max_onem) * 100, 1) if max_onem > 0 else 0
        top_features.append({
            "ozellik": r["ozellik"],
            "ikon": ozellik_ikonu_bul(r["ozellik"]),
            "yuzde": yuzde,
            "genislik": genislik,
        })

    presets = {
        "p1": df[feature_cols].iloc[0].to_dict(),
        "p2": df[feature_cols].iloc[min(7, len(df) - 1)].to_dict(),
        "p3": df[feature_cols].iloc[min(19, len(df) - 1)].to_dict(),
    }

    STATE.update({
        "ready": True,
        "error": None,
        "summary": {
            "kaynak": kaynak,
            "ham_satir": ham_satir,
            "temiz_satir": len(df),
            "ozellik_sayisi": len(feature_cols),
            "sinif_sayisi": len(target_encoder.classes_),
            "en_iyi_model": models_table[0]["ad"] if models_table else "-",
            "en_iyi_skor": models_table[0]["accuracy"] if models_table else 0,
        },
        "models_table": models_table,
        "top_features": top_features,
        "feature_cols": feature_cols,
        "feature_icons": feature_icons,
        "encoders": encoders,
        "target_encoder": target_encoder,
        "dt_model": dt_model,
        "knn_model": knn_model,
        "nb_model": nb_model,
        "scaler": scaler,
        "presets": presets,
    })


def form_varsayilan_al(preset_key="p1"):
    secili = STATE["presets"].get(preset_key, {})
    degerler = {}
    for col in STATE["feature_cols"]:
        if col in STATE["encoders"]:
            varsayilan = str(STATE["encoders"][col].classes_[0])
            val = secili.get(col, varsayilan)
            degerler[col] = str(val)
        else:
            val = secili.get(col, 0.0)
            degerler[col] = str(round(float(val), 2))
    return degerler


def sehir_degerlerini_forma_uygula(form_vals, temp_val, nem_val):
    guncel = dict(form_vals)
    for col in STATE["feature_cols"]:
        low = col.lower()
        if any(k in low for k in ["temp", "sıcak"]):
            guncel[col] = str(round(float(temp_val), 1))
        elif any(k in low for k in ["humid", "nem"]):
            guncel[col] = str(int(round(float(nem_val))))
    return guncel


@app.route("/", methods=["GET", "POST"])
def index():
    tahminler = None
    hata = STATE["error"]
    form_vals = form_varsayilan_al("p1") if STATE["ready"] else {}

    tr_sehirler = canli_hava_getir(TURKIYE_10_SEHIR)
    dunya_sehirler = canli_hava_getir(DUNYA_ULKELER)

    if STATE["ready"] and request.method == "POST":
        action = request.form.get("action", "predict")

        if action.startswith("preset_"):
            p_key = action.replace("preset_", "")
            form_vals = form_varsayilan_al(p_key)

        elif action == "from_city":
            sec_ad = request.form.get("secili_sehir_ad", "")
            sec_temp = request.form.get("secili_sehir_temp", "15")
            sec_nem = request.form.get("secili_sehir_nem", "65")
            form_vals = sehir_degerlerini_forma_uygula(form_vals, sec_temp, sec_nem)
            if sec_ad:
                hata = None

        elif action == "predict":
            try:
                girdi = {}
                for col in STATE["feature_cols"]:
                    raw = request.form.get(col, "").strip()
                    form_vals[col] = raw
                    if col in STATE["encoders"]:
                        girdi[col] = STATE["encoders"][col].transform([raw])[0]
                    else:
                        girdi[col] = float(raw)

                df_x = pd.DataFrame([girdi])[STATE["feature_cols"]]
                df_x_sc = STATE["scaler"].transform(df_x)

                te = STATE["target_encoder"]
                dt_pred = te.inverse_transform([STATE["dt_model"].predict(df_x)[0]])[0]
                knn_pred = te.inverse_transform([STATE["knn_model"].predict(df_x_sc)[0]])[0]
                nb_pred = te.inverse_transform([STATE["nb_model"].predict(df_x_sc)[0]])[0]

                nb_probs = STATE["nb_model"].predict_proba(df_x_sc)[0]
                nb_guven = round(float(np.max(nb_probs)) * 100, 1)

                tahminler = [
                    {
                        "model": "Karar Ağacı",
                        "not_metni": "Ham veri ağacı",
                        "sonuc": dt_pred,
                        "ikon": hava_ikonu_bul(dt_pred),
                        "guven": None,
                    },
                    {
                        "model": "KNN (k=5)",
                        "not_metni": "Ölçeklenmiş komşuluk",
                        "sonuc": knn_pred,
                        "ikon": hava_ikonu_bul(knn_pred),
                        "guven": None,
                    },
                    {
                        "model": "Naive Bayes",
                        "not_metni": "Olasılıksal sınıf",
                        "sonuc": nb_pred,
                        "ikon": hava_ikonu_bul(nb_pred),
                        "guven": nb_guven,
                    },
                ]
            except Exception as exc:
                hata = f"Tahmin hatası: {exc}"

    return render_template(
        "index.html",
        ready=STATE["ready"],
        error=hata,
        summary=STATE["summary"],
        models_table=STATE["models_table"],
        top_features=STATE["top_features"],
        feature_cols=STATE["feature_cols"],
        feature_icons=STATE["feature_icons"],
        encoders=STATE["encoders"],
        form_vals=form_vals,
        tahminler=tahminler,
        tr_sehirler=tr_sehirler,
        dunya_sehirler=dunya_sehirler,
    )


if __name__ == "__main__":
    veriyi_temizle_ve_egit()
    app.run(debug=True, port=5000)