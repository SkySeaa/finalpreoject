"""HavaLab — Flask ve scikit-learn ile hava durumu sınıflandırması."""
import os, json, sqlite3, secrets, math
import urllib.request, urllib.parse
from pathlib import Path
from functools import wraps
from flask import Flask, render_template, request, session, redirect, url_for, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.metrics import accuracy_score, f1_score

BASE = Path(__file__).resolve().parent
app = Flask(__name__)
# Yerel kullanımda oturum anahtarı ilk açılışta üretilir ve tekrar kullanılır.
keyfile = BASE / '.session_key'
if not os.environ.get('SECRET_KEY') and not keyfile.exists():
    keyfile.write_text(secrets.token_hex(32))
app.secret_key = os.environ.get('SECRET_KEY') or keyfile.read_text().strip()
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
                  SESSION_COOKIE_SECURE=os.environ.get('HTTPS_ONLY') == '1')
AUTH_DB = BASE / 'havalab_users.db'
CSV = BASE / 'weather_classification_data.csv'
TARGET = 'Weather Type'
LABELS = {'Sunny':'Güneşli','Cloudy':'Bulutlu','Rainy':'Yağmurlu','Snowy':'Karlı',
          'clear':'Açık','cloudy':'Bulutlu','overcast':'Kapalı','partly cloudy':'Parçalı bulutlu',
          'Winter':'Kış','Spring':'İlkbahar','Summer':'Yaz','Autumn':'Sonbahar',
          'coastal':'Kıyı','inland':'İç bölge','mountain':'Dağlık'}
ICONS = {'Sunny':'☀','Cloudy':'☁','Rainy':'☂','Snowy':'❄'}
# (kolon, görünen ad, birim, minimum, maksimum, adım, varsayılan)
FIELDS = [
 ('Temperature','Sıcaklık','°C',-60,60,0.1,20),
 ('Humidity','Nem','%',0,100,1,65),
 ('Wind Speed','Rüzgâr hızı','ölçek',0,100,0.1,10),
 ('Atmospheric Pressure','Atmosfer basıncı','hPa',700,1200,0.01,1013),
 ('Precipitation (%)','Yağış oranı','%',0,100,0.1,20),
 ('UV Index','UV indeksi','',0,20,1,3),
 ('Visibility (km)','Görüş mesafesi','km',0,100,0.1,10),
 ('Cloud Cover','Bulut örtüsü','',None,None,None,'partly cloudy'),
 ('Season','Mevsim','',None,None,None,'Spring'),
 ('Location','Konum tipi','',None,None,None,'inland'),
]
NUM = [f[0] for f in FIELDS if f[3] is not None]
CAT = [f[0] for f in FIELDS if f[3] is None]
COLS = [f[0] for f in FIELDS]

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



def connect():
    conn = sqlite3.connect(AUTH_DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE COLLATE NOCASE, password_hash TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS predictions(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL,
            inputs TEXT NOT NULL, results TEXT NOT NULL, created_at TEXT DEFAULT (datetime('now','localtime')),
            FOREIGN KEY(user_id) REFERENCES users(id));
        """)

        # Yerel ders demosu: mevcut admin hesabının şifresini değiştirmeden ekle.
        # İnternete açılacak kurulumda DEMO_ADMIN=0 kullanılmalıdır.
        if os.environ.get('DEMO_ADMIN', '1') == '1':
            if db.execute("SELECT 1 FROM users WHERE username=?", ('admin',)).fetchone() is None:
                db.execute('INSERT OR IGNORE INTO users(username,password_hash) VALUES (?,?)',
                           ('admin', generate_password_hash('1234')))

init_db()
RAW = pd.read_csv(CSV)
# Hatalı fiziksel değerleri eğitim verisinden çıkar; kaynak CSV değiştirilmez.
DATA = RAW.drop_duplicates().dropna(subset=COLS+[TARGET]).copy()
for name,_,_,lo,hi,_,_ in FIELDS:
    if lo is not None:
        DATA = DATA[DATA[name].between(lo,hi)]
OPTIONS = {c: sorted(DATA[c].unique().tolist()) for c in CAT}
TRAIN, TEST = train_test_split(DATA, test_size=.2, random_state=42, stratify=DATA[TARGET])
MODELS = {}
SCORES = []
for name, model, scale in [('Karar Ağacı', DecisionTreeClassifier(max_depth=10,random_state=42),False),
                         ('KNN (k=5)',KNeighborsClassifier(n_neighbors=5),True),
                         ('Naive Bayes',GaussianNB(),True)]:
    pre = ColumnTransformer([('numeric',StandardScaler() if scale else 'passthrough',NUM),
                             ('category',OneHotEncoder(handle_unknown='ignore',sparse_output=False),CAT)])
    pipe = Pipeline([('preprocess', pre),('model',model)])
    pipe.fit(TRAIN[COLS], TRAIN[TARGET])
    yhat = pipe.predict(TEST[COLS])
    MODELS[name] = pipe
    SCORES.append({'name':name,'accuracy':round(accuracy_score(TEST[TARGET],yhat)*100,2),
                   'f1':round(f1_score(TEST[TARGET],yhat,average='weighted')*100,2)})
SCORES.sort(key=lambda x:x['accuracy'],reverse=True)
COUNTS = RAW[TARGET].value_counts().sort_index().to_dict()
tree = MODELS['Karar Ağacı']
feature_names = tree.named_steps['preprocess'].get_feature_names_out()
importance = {c:0.0 for c in COLS}
for n,v in zip(feature_names,tree.named_steps['model'].feature_importances_):
    key = n.split('__',1)[1]
    for c in COLS:
        if key==c or key.startswith(c+'_'):
            importance[c]+=float(v)
            break
IMPORTANCE = sorted(importance.items(),key=lambda x:x[1],reverse=True)

def csrf():
    if 'csrf' not in session: session['csrf'] = secrets.token_hex(24)
    return session['csrf']

@app.before_request
def protect_post():
    if request.method == 'POST' and not secrets.compare_digest(request.form.get('csrf',''),session.get('csrf','missing')):
        abort(400, 'Geçersiz form oturumu. Sayfayı yenileyin.')

@app.context_processor
def shared():
    return dict(csrf=csrf, labels=LABELS, icons=ICONS, username=session.get('username'))

def login_required(fn):
    @wraps(fn)
    def wrapper(*a,**kw):
        if not session.get('user_id'): return redirect(url_for('login'))
        return fn(*a,**kw)
    return wrapper

@app.route('/login',methods=['GET','POST'])
def login():
    if session.get('user_id'): return redirect(url_for('index'))
    if request.method=='POST':
        name=request.form.get('username','').strip()
        password=request.form.get('password','')
        with connect() as db:
            u=db.execute('SELECT * FROM users WHERE username=?',(name,)).fetchone()
        if u and check_password_hash(u['password_hash'],password):
            session.clear()
            session.update(user_id=u['id'],username=u['username'])
            return redirect(url_for('index'))
        flash('Kullanıcı adı veya şifre yanlış.','error')
    return render_template('auth.html',register=False)

@app.route('/register',methods=['GET','POST'])
def register():
    if session.get('user_id'): return redirect(url_for('index'))
    if request.method=='POST':
        name=request.form.get('username','').strip()
        password=request.form.get('password','')
        if not 3<=len(name)<=30 or not all(c.isalnum() or c in '_-' for c in name):
            flash('Kullanıcı adı 3–30 karakter olmalı; harf, rakam, _ ve - kullan.','error')
        elif not 8<=len(password)<=128:
            flash('Şifre 8–128 karakter olmalı.','error')
        elif password!=request.form.get('confirm',''):
            flash('Şifreler eşleşmiyor.','error')
        else:
            try:
                with connect() as db:
                    db.execute('INSERT INTO users(username,password_hash) VALUES (?,?)',(name,generate_password_hash(password)))
                flash('Hesabın oluşturuldu. Şimdi giriş yapabilirsin.','success')
                return redirect(url_for('login'))
            except sqlite3.IntegrityError:
                flash('Bu kullanıcı adı zaten kayıtlı.','error')
    return render_template('auth.html',register=True)

@app.post('/logout')
@login_required
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/',methods=['GET','POST'])
@login_required
def index():
    values={f[0]:f[-1] for f in FIELDS}
    results=[]
    for c,param,lo,hi in [('Temperature','temp',-60,60),('Humidity','humidity',0,100)]:
        v=request.args.get(param,type=float)
        if v is not None and math.isfinite(v) and lo<=v<=hi: values[c]=v
    if request.args.get('temp') is not None or request.args.get('humidity') is not None:
        flash('Şehirden yalnızca sıcaklık ve nem aktarıldı. Diğer alanları kontrol et.','success')
    sample=request.args.get('sample')
    if sample in COUNTS:
        row=DATA[DATA[TARGET]==sample].iloc[0]
        values={c:row[c] for c in COLS}
    if request.method=='POST':
        values={c:request.form.get(c,'') for c in COLS}
        try:
            inputs={}
            for c,label,unit,lo,hi,step,default in FIELDS:
                if c in CAT:
                    if values[c] not in OPTIONS[c]: raise ValueError(f'{label}: geçerli bir seçenek seç.')
                    inputs[c]=values[c]
                else:
                    try: x=float(values[c])
                    except ValueError: raise ValueError(f'{label}: sayısal bir değer gir.')
                    if not math.isfinite(x) or not lo<=x<=hi: raise ValueError(f'{label}: {lo} ile {hi} arasında olmalı.')
                    inputs[c]=x
            frame=pd.DataFrame([inputs],columns=COLS)
            for score in SCORES:
                name=score['name']; model=MODELS[name]
                result=str(model.predict(frame)[0])
                probability=round(float(model.predict_proba(frame).max())*100,1)
                results.append(dict(model=name,result=result,probability=probability,accuracy=score['accuracy']))
            with connect() as db:
                db.execute('INSERT INTO predictions(user_id,inputs,results) VALUES (?,?,?)',
                           (session['user_id'],json.dumps(inputs,ensure_ascii=False),json.dumps(results,ensure_ascii=False)))
        except ValueError as err: flash(str(err),'error')
    with connect() as db:
        total=db.execute('SELECT COUNT(*) FROM predictions WHERE user_id=?',(session['user_id'],)).fetchone()[0]
    return render_template('index.html',page='predict',fields=FIELDS,options=OPTIONS,values=values,results=results,
                           rows=len(RAW),clean_rows=len(DATA),best=SCORES[0],total=total,counts=COUNTS)

@app.get('/dataset')
@login_required
def dataset():
    selected=request.args.get('weather','')
    view=RAW if selected not in COUNTS else RAW[RAW[TARGET]==selected]
    page=max(1,request.args.get('page',1,type=int))
    maxpage=max(1,math.ceil(len(view)/25))
    page=min(page,maxpage)
    return render_template('dataset.html',page='dataset',records=view.iloc[(page-1)*25:page*25].values.tolist(),
                           columns=RAW.columns.tolist(),counts=COUNTS,selected=selected,p=page,maxpage=maxpage,
                           total=len(view),raw_rows=len(RAW),clean_rows=len(DATA))

@app.get('/models')
@login_required
def models():
    return render_template('models.html',page='models',scores=SCORES,importance=IMPORTANCE,
                           field_labels={f[0]:f[1] for f in FIELDS},train_n=len(TRAIN),test_n=len(TEST))

@app.get('/history')
@login_required
def history():
    with connect() as db:
        rows=db.execute('SELECT * FROM predictions WHERE user_id=? ORDER BY id DESC',(session['user_id'],)).fetchall()
    return render_template('history.html',page='history',records=[dict(r,inputs=json.loads(r['inputs']),results=json.loads(r['results'])) for r in rows])

@app.get('/cities')
@login_required
def cities():
    with sqlite3.connect(BASE/'weather_cities.db') as db:
        db.row_factory=sqlite3.Row
        rows=db.execute('SELECT * FROM sehir_hava ORDER BY id').fetchall()
    live_records = canli_hava_getir(TURKIYE_10_SEHIR+DUNYA_ULKELER) if request.args.get('live')=='1' else []
    return render_template('cities.html',page='cities',records=rows,live_records=live_records)

if __name__=='__main__':
    app.run(host='127.0.0.1',port=5000,debug=False)
