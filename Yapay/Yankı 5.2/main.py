import actions
import channels,threading
import sounddevice, speech_recognition
import ctypes as ct, ctypes.wintypes as wt
import re
from urllib.parse import quote
from control import norm
import sys, os, math, hashlib, sqlite3, hmac, time
from pathlib import Path
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from control import parse, launch, videos

STYLE="""
QWidget{background:#0d101a;color:#f5f6ff;font:10pt 'Segoe UI'}
QFrame#panel{background:#171c2c;border:1px solid #292f43;border-radius:18px}
QLabel{background:transparent}
QLabel#title{font: bold 23pt 'Segoe UI'}
QLabel#sub{color:#aab3cc}
QLabel#tag{font:bold 9pt 'Segoe UI';color:#6ae2ce}
QLabel#brand{font:bold 15pt 'Segoe UI';color:#c3baff}
QPushButton,QLineEdit,QListWidget{background:#20263a;border:1px solid #323952;border-radius:11px;padding:11px 15px}
QPushButton:hover{background:#323951;border-color:#8277da}
QPushButton:disabled{color:#888da9}
QPushButton#main{background:#ab99ff;color:#100e22;font-weight:bold;border:none;padding:13px 23px}
QPushButton#main:hover{background:#c0b3ff}
QPushButton#link{background:transparent;color:#c4bcff;border:none}
QPushButton#card{text-align:left;padding:16px;background:#191e30;font-weight:bold}
QPushButton#card:hover{background:#292744}
QLineEdit,QPlainTextEdit{border:1px solid #323952;border-radius:11px;background:#111523;padding:13px;selection-background-color:#6657bf}
QLineEdit:focus,QPlainTextEdit:focus{border-color:#b399ff}
QListWidget{background:#151928;padding:5px}
QListWidget::item{padding:7px}
"""
def label(s,kind=''):
    w=QLabel(s);w.setTextFormat(Qt.PlainText);w.setObjectName(kind);w.setWordWrap(True);return w
def btn(s,fn,kind=''):
    w=QPushButton(s);w.setCursor(Qt.PointingHandCursor);w.setObjectName(kind);w.clicked.connect(lambda:fn());return w
def box(parent=None,h=False,pad=0,gap=12):
    l=(QHBoxLayout if h else QVBoxLayout)(parent);l.setContentsMargins(*([pad]*4));l.setSpacing(gap);return l
def panel():
    w=QFrame();w.setObjectName('panel');return w

class Wave(QFrame):
    def __init__(self):
        super().__init__();self.setMinimumHeight(138);self.phase=0;self.power=0
        self.timer=QTimer(self);self.timer.timeout.connect(self.tick)
    def tick(self):
        self.phase+=.15;self.update()
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        w,h=self.width(),self.height()
        g=QLinearGradient(0,0,w,h);g.setColorAt(0,QColor('#27204c'));g.setColorAt(1,QColor('#102b39'))
        p.setPen(Qt.NoPen);p.setBrush(g);p.drawRoundedRect(self.rect(),20,20)
        for i in range(26):
            line=QPainterPath()
            for j in range(221):
                x=j/220
                y=.5+(.25+self.power*.18)*math.sin(math.pi*x)**2*math.sin(x*13+i*.084+self.phase)+.115*math.cos(20*x-i*.09-self.phase)
                (line.moveTo if not j else line.lineTo)(x*w,y*h)
            a=QLinearGradient(0,0,w,0)
            for at,color in [(0,'#464280'),(.32,'#bb92ff'),(.57,'#858bff'),(.77,'#61f5dc'),(1,'#235065')]:
                col=QColor(color);col.setAlpha(75+i*5);a.setColorAt(at,col)
            p.setPen(QPen(QBrush(a),1.25));p.setBrush(Qt.NoBrush);p.drawPath(line)

class Task(QThread):
    done=pyqtSignal(object)
    state=pyqtSignal(str)
    level=pyqtSignal(float)
    def __init__(self,text,roots):
        super().__init__();self.text=text;self.roots=roots;self.release=threading.Event();self.hold=False
    def listen(self):
        import sounddevice as sd, speech_recognition as sr
        import array
        frames=[];quiet=0;started=False;noise=[]
        with sd.RawInputStream(samplerate=16000,channels=1,dtype='int16',blocksize=800) as mic:
            self.state.emit('Dinliyorum…')
            for i in range(400 if self.hold else 240):
                if self.hold and self.release.is_set():break
                if self.isInterruptionRequested(): raise ValueError('Dinleme iptal edildi.')
                data=bytes(mic.read(800)[0]);frames.append(data)
                rms=math.sqrt(sum(x*x for x in array.array('h',data))/800)
                self.level.emit(min(1,rms/1800))
                if i<5: noise.append(rms)
                if rms>max(65,min(850,min(noise)*2.4)):
                    started=True;quiet=0
                else: quiet+=1
                if not self.hold and started and quiet>=18: break
                if not self.hold and not started and i>=120:break
        if not frames or (not started and not self.hold) or len(frames)<4:raise ValueError('Ses algılanmadı. Tekrar dene.')
        self.state.emit('Mikrofon kapalı · Komut çözümleniyor…')
        r=sr.Recognizer();r.operation_timeout=9
        try:return channels.transcript(r.recognize_google(sr.AudioData(b''.join(frames),16000,2),language='tr-TR',show_all=True,endpoint='https://www.google.com/speech-api/v2/recognize'))
        except sr.UnknownValueError: raise ValueError('Söylediğini anlayamadım. Yeniden dene.')
        except sr.RequestError: raise ValueError('Google ses tanıma servisine ulaşılamadı.')
    def run(self):
        try:
            if hasattr(self,'delivery'):
                self.done.emit(actions.send(self.delivery));return
            if not self.text:self.text=self.listen()
            if self.isInterruptionRequested():raise ValueError('İptal edildi.')
            action,q=parse(self.text)
            if action=='chat':
                self.text=q['platform']+' · Mesaj'
                self.done.emit(q);return
            if action=='capture':
                self.done.emit({'capture':q});return
            self.state.emit('İşleniyor   ·   '+self.text[:60])
            if action in ('draft','mail'):self.done.emit(q)
            elif action in ('video','photo'):
                paths=videos(q,self.roots,action=="photo")
                if not paths:raise ValueError('Dosya bulunamadı. Klasör ekleyebilir veya adı kısaltabilirsin.')
                self.done.emit(paths)
            else:self.done.emit(launch(action,q))
        except ValueError as e:self.done.emit(str(e))
        except Exception as e:self.done.emit('İşlem tamamlanamadı. '+str(e)[:140])

examples=[
('01    Windows','Bluetooth’u aç'),('02    Ses düzeyi','Sesi yüzde 15 kıs'),
('03    YouTube',"Elrean’in son videosunu aç"),('04    Spotify',"Spotify’dan Domdom Kurşunu çal"),
('05    WhatsApp',"WhatsApp’ı aç"),('06    Ekran','Sol altın ekran görüntüsünü al')]

def into(handle):return ct.c_void_p(int(handle))

def vk_for(key):
    if len(key)>1:return 111+int(key[1:])
    if key in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789':return ord(key)
    v=ct.windll.user32.VkKeyScanW(ord(key.lower()[0]))
    return v&255 if v&255!=255 else 0

class Capture(QLineEdit):
    def keyPressEvent(self,event):
        if event.key() in (Qt.Key_Return,Qt.Key_Enter,Qt.Key_Escape,Qt.Key_Tab):return super().keyPressEvent(event)
        if Qt.Key_F1<=event.key()<=Qt.Key_F11:self.setText('F'+str(event.key()-Qt.Key_F1+1))
        elif event.key() in (Qt.Key_Backspace,Qt.Key_Delete):self.clear()
        elif event.text() and event.text().isalnum() and len(event.text())==1:
            self.setText(event.text().upper())

class Window(QWidget):
    def __init__(self):
        super().__init__();self.closing=False;self.setWindowTitle('Yankı 5.2   /   Sesli Kontrol');self.resize(1020,770)
        data=Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation));data.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(data/'profiles.sqlite')
        self.db.execute("create table if not exists users(id text primary key,name text,salt blob,digest blob,folder text)")
        self.stack=QStackedLayout(self);self.stack.setContentsMargins(0,0,0,0)
        self.db.execute("create table if not exists contacts(owner text, name text, phone text, primary key(owner,name))")
        self.hold=False;self.source=None
        self.poll=QTimer(self);self.poll.setInterval(25);self.poll.timeout.connect(self.watch_key)
        self.db.execute('create table if not exists modes(owner text primary key, hold integer)')
        self.job=None;self.mini=None;self.bound=False;self.active=False;self.loop=False
        self.db.execute('create table if not exists keys(owner text primary key, shortcut text)')
        QApplication.instance().focusChanged.connect(self.focus_key)
        self.login()
    def showpage(self,page):
        old=self.stack.currentWidget();self.stack.addWidget(page);self.stack.setCurrentWidget(page)
        if old:self.stack.removeWidget(old);old.deleteLater()
    def unbind(self):
        if self.bound:
            ct.windll.user32.UnregisterHotKey(into(self.winId()),727)
            self.bound=False
    def focus_key(self,*args):
        if not self.active:return
        w=QApplication.focusWidget()
        if QApplication.activeModalWidget() or (len(self.shortcut)==1 and self.isActiveWindow() and isinstance(w,(QLineEdit,QPlainTextEdit))):
            self.unbind();return
        if not self.bound:
            vk=vk_for(self.shortcut)
            self.bound=bool(ct.windll.user32.RegisterHotKey(into(self.winId()),727,0x4000,vk))
            if not self.bound:self.notify('Tuş kullanımda. Başka bir tuş seç.')
    def nativeEvent(self,kind,message):
        msg=wt.MSG.from_address(int(message))
        if msg.message==0x312 and msg.wParam==727 and self.active:
            QTimer.singleShot(0,lambda:self.press("keyboard"))
            return True,0
        return super().nativeEvent(kind,message)
    def keys(self):
        self.unbind()
        d=QDialog(self);d.setWindowTitle('Mikrofon ayarları');d.setFixedWidth(460)
        l=box(d,pad=24,gap=14)
        l.addWidget(label('Dinleme tuşu','brand'))
        l.addWidget(label('Kutuyu seçip istediğin harfe, rakama veya F1–F11 tuşuna bas.','sub'))
        field=Capture(self.shortcut);field.setAlignment(Qt.AlignCenter);field.setMaxLength(3)
        field.setStyleSheet('font:bold 24pt "Segoe UI";color:#baaaff')
        l.addWidget(field);field.selectAll()
        once=QRadioButton('Bir kez bas  ·  Tek komut')
        held=QRadioButton('Basılı tut  ·  Bırakınca işle')
        for radio,desc in [(once,'Konuşman bitince mikrofon otomatik kapanır.'),(held,'Sadece basılıyken dinler. En fazla 20 saniye.')]:
            l.addWidget(radio);l.addWidget(label(desc,'sub'))
        (held if self.hold else once).setChecked(True)
        tip=label('Tek harfler diğer uygulamalarda yazmayı etkileyebilir. F8 önerilir.','tag');l.addWidget(tip)
        def save():
            key=field.text().upper()
            if not re.fullmatch(r'[A-ZÇĞİÖŞÜ0-9]|F(?:[1-9]|10|11)',key) or not vk_for(key):
                tip.setText('Geçerli bir tuşa bas.');return
            user=ct.windll.user32
            if not user.RegisterHotKey(into(self.winId()),728,0x4000,vk_for(key)):
                tip.setText('Bu tuş başka bir uygulamada kullanılıyor.');return
            user.UnregisterHotKey(into(self.winId()),728)
            d.accept()
        l.addWidget(btn('Kaydet',save,'main'));l.addWidget(btn('Vazgeç',d.reject,'link'))
        if d.exec_():
            self.unbind();self.shortcut=field.text().upper();self.hold=held.isChecked()
            with self.db:
                self.db.execute('insert or replace into keys values(?,?)',(self.key,self.shortcut))
                self.db.execute('insert or replace into modes values(?,?)',(self.key,int(self.hold)))
            self.keybtn.setText('Tuş · '+self.shortcut)
            self.busy(False);self.notify('Komutunuz bekleniyor')
        self.setFocus();self.focus_key()
    def watch_key(self):
        if not ct.windll.user32.GetAsyncKeyState(vk_for(self.shortcut))&0x8000:self.release_key('keyboard')
    def release_key(self,source):
        if self.source==source and self.hold:
            self.poll.stop();self.source=None
            if self.job:self.job.release.set()
    def press(self,source):
        if not self.active or QApplication.activeModalWidget():return
        if self.loop:
            if self.mic.isEnabled() and not self.hold:self.toggle_mic()
            return
        if not self.go.isEnabled():return
        self.source=source
        self.toggle_mic()
        if self.hold and source=='keyboard':self.poll.start()
    def wire_mic(self,button,source):
        button.clicked.disconnect()
        button.pressed.connect(lambda:self.press(source))
        button.released.connect(lambda:self.release_key(source))
    def idle_label(self):
        return 'Basılı tut' if self.hold else 'Dinle'
    def make_mini(self):
        self.mini=QWidget(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint)
        self.mini.setObjectName('mini');self.mini.setStyleSheet('#mini{background:#15192b;border:1px solid #7563bf;border-radius:13px}')
        self.mini.setFixedSize(390,174)
        l=box(self.mini,pad=14,gap=6);row=box(h=True,gap=6);l.addLayout(row)
        row.addWidget(label('YANKI','brand'));row.addStretch()
        self.smallkey=btn(self.shortcut+'  ·  '+self.idle_label(),self.toggle_mic,'main');self.wire_mic(self.smallkey,'mini');row.addWidget(self.smallkey)
        row.addWidget(btn('Büyüt',self.expand))
        self.smallstate=label('Komutunuz bekleniyor','tag');l.addWidget(self.smallstate)
        self.meter=QProgressBar();self.meter.setTextVisible(False);self.meter.setFixedHeight(6)
        self.meter.setStyleSheet('QProgressBar{background:#333955;border:0} QProgressBar::chunk{background:#60e4ce}')
        self.meter.setValue(0);l.addWidget(self.meter)
        self.last=label('Henüz komut yok','sub');l.addWidget(self.last)
    def compact(self):
        if not self.active:return
        r=self.screen().availableGeometry()
        self.mini.move(r.right()-self.mini.width()-14,r.bottom()-self.mini.height()-14)
        self.mini.show();self.hide();self.focus_key()
    def expand(self):
        self.showNormal();self.mini.hide();self.raise_();self.activateWindow();self.setFocus()
    def changeEvent(self,e):
        super().changeEvent(e)
        if e.type()==QEvent.WindowStateChange and self.isMinimized() and getattr(self,'active',False):
            QTimer.singleShot(0,self.compact)
    def notify(self,message):
        if message.startswith(('Mikrofon kapalı','İşleniyor')):
            self.poll.stop();self.sound(0);self.wave.timer.stop()
            self.mic.setText('İşleniyor…');self.mic.setEnabled(False)
        self.status.setText(message)
        self.smallstate.setText(message[:74])
        self.smallkey.setText(self.shortcut+'  ·  '+(('İşlem' if message.startswith(('Mikrofon kapalı','İşleniyor')) else ('Bırak' if self.hold else 'İptal')) if self.loop else self.idle_label()))
        if message.startswith('İşleniyor'):self.last.setText(message.split('·')[-1][:72])
    def sound(self,v):
        self.wave.power=v;self.meter.setValue(min(100,int(250*v)))
    def toggle_mic(self):
        if not self.active or QApplication.activeModalWidget():return
        if self.loop:
            self.loop=False
            if self.job and self.job.isRunning():self.job.requestInterruption()
            self.notify('Komutunuz bekleniyor');self.mic.setText('●   Dinle');self.sound(0)
        elif self.go.isEnabled():
            self.loop=True;self.next_voice()
    def next_voice(self):
        if self.loop and self.active and self.go.isEnabled():self.start('')
    def login(self):
        self.active=False;self.loop=False;self.unbind()
        if self.mini:self.mini.close();self.mini=None
        page=QWidget();row=box(page,True,36,32)
        art=panel();a=box(art,pad=30,gap=20)
        a.addWidget(label('◖)))   Y A N K I','brand'));a.addStretch()
        a.addWidget(label('Bilgisayarın\nsesini dinlesin.','title'))
        a.addWidget(label('Bir video aç, sesi ayarla ya da favori şarkını bul.','sub'))
        a.addWidget(Wave(),2);a.addStretch();a.addWidget(label('WINDOWS    /    TÜRKÇE','tag'))
        row.addWidget(art,11)
        f=box(pad=14);row.addLayout(f,9);f.addStretch()
        self.heading=label('','title');f.addWidget(self.heading)
        f.addWidget(label('Bu bilgisayardaki yerel hesabını kullan.','sub'));f.addSpacing(15)
        self.name=QLineEdit();self.name.setPlaceholderText('Kullanıcı adı');self.name.setMaxLength(32)
        self.pw=QLineEdit();self.pw.setEchoMode(QLineEdit.Password);self.pw.setPlaceholderText('Parola');self.pw.setMaxLength(128)
        self.repeat=QLineEdit();self.repeat.setEchoMode(QLineEdit.Password);self.repeat.setPlaceholderText('Parolayı tekrar yaz')
        for w in (self.name,self.pw,self.repeat):f.addWidget(w);w.returnPressed.connect(self.auth)
        self.msg=label('','tag');f.addWidget(self.msg)
        self.submit=btn('',self.auth,'main');self.switch=btn('',self.toggle,'link')
        f.addWidget(self.submit);f.addWidget(self.switch);f.addStretch()
        self.register=bool(self.db.execute('select 1 from users limit 1').fetchone())
        self.toggle();self.showpage(page);self.name.setFocus()
    def toggle(self):
        self.register=not self.register;reg=self.register
        self.heading.setText('Hesap oluştur' if reg else 'Tekrar hoş geldin')
        self.repeat.setVisible(reg);self.submit.setText('Hesap oluştur' if reg else 'Giriş yap')
        self.switch.setText('Hesabın var mı?   Giriş yap' if reg else 'Yeni misin?   Hesap oluştur')
        self.msg.setText('En az 8 karakterli bir parola seç.' if reg else '')
        self.pw.clear();self.repeat.clear()
    def auth(self):
        name=self.name.text().strip();key=name.casefold();pw=self.pw.text()
        rec=self.db.execute('select name,salt,digest,folder from users where id=?',(key,)).fetchone()
        def derive(salt):return hashlib.pbkdf2_hmac('sha256',pw.encode(),salt,600000)
        if self.register:
            if len(name)<2 or len(pw)<8 or pw!=self.repeat.text():return self.msg.setText('Ad en az 2, parola 8 karakter olmalı. Parolalar eşleşmeli.')
            if rec:return self.msg.setText('Bu kullanıcı adı alınmış.')
            salt=os.urandom(16)
            with self.db:self.db.execute('insert into users values(?,?,?,?,?)',(key,name,salt,derive(salt),''))
            self.toggle();self.msg.setText('Hesabın hazır. Parolanla giriş yap.');return
        if not rec or not hmac.compare_digest(derive(rec[1]),rec[2]):return self.msg.setText('Kullanıcı adı veya parola hatalı.')
        self.key=key;self.folder=rec[3];self.home(rec[0])
    def home(self,name):
        page=QWidget();l=box(page,pad=26,gap=13)
        top=box(h=True);l.addLayout(top);top.addWidget(label('◖)))   Y A N K I','brand'));top.addStretch()
        top.addWidget(btn('Komut rehberi',self.guide,'link'));top.addWidget(btn('Medya klasörü',self.choose))
        saved=self.db.execute('select shortcut from keys where owner=?',(self.key,)).fetchone()
        self.shortcut=saved[0] if saved else 'F8'
        mode=self.db.execute('select hold from modes where owner=?',(self.key,)).fetchone()
        self.hold=bool(mode and mode[0])
        self.keybtn=btn('Tuş · '+self.shortcut,self.keys);top.addWidget(self.keybtn)
        top.addWidget(btn('Mini panel',self.compact))
        self.logout=btn('Çıkış yap',self.login);top.addWidget(self.logout)
        l.addWidget(label('Merhaba, '+name[:22],'title'))
        self.wave=Wave();l.addWidget(self.wave,3)
        self.status=label('Komutunuz bekleniyor','tag');self.status.setAlignment(Qt.AlignCenter);l.addWidget(self.status)
        row=box(h=True);l.addLayout(row)
        self.edit=QLineEdit();self.edit.setPlaceholderText('Bir komut yaz veya mikrofonu kullan…')
        self.edit.setFocusPolicy(Qt.ClickFocus);self.edit.returnPressed.connect(self.send);row.addWidget(self.edit,1)
        self.go=btn('Gönder  ↗',self.send);row.addWidget(self.go)
        self.mic=btn('●   '+self.idle_label(),self.toggle_mic,'main');self.wire_mic(self.mic,'main');row.addWidget(self.mic)
        l.addWidget(label('Her basışta tek Türkçe komut alınır. Ses, yazıya çevrilmek üzere Google’a iletilir.','sub'))
        l.addWidget(label('ÖRNEK KOMUTLAR    /    Yazı alanına eklemek için seç','tag'))
        grid=QGridLayout();l.addLayout(grid)
        for i,(title,example) in enumerate(examples):
            grid.addWidget(btn(title+'\n'+example,lambda s=example:self.fill(s),'card'),i//3,i%3)
        bar=box(h=True);l.addLayout(bar);bar.addWidget(label('BU OTURUM','tag'));bar.addStretch()
        self.imagebtn=btn('Son görüntüyü aç',lambda:os.startfile(str(self.latest_image)),'link')
        bar.addWidget(self.imagebtn);self.imagebtn.hide()
        self.history=QListWidget();self.history.setMinimumHeight(65);self.history.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.history.setTextElideMode(Qt.ElideNone);l.addWidget(self.history,1)
        self.make_mini();self.showpage(page);self.active=True;self.setFocus();self.focus_key()
    def fill(self,s):self.edit.setText(s);self.edit.setFocus()
    def roots(self):
        S=QStandardPaths
        return list(dict.fromkeys([S.writableLocation(x) for x in [S.PicturesLocation,S.MoviesLocation,S.DesktopLocation,S.DownloadLocation,S.DocumentsLocation]]+([self.folder] if self.folder else [])))
    def guide(self):
        QMessageBox.information(self,'Komut rehberi',"Bluetooth’u kapat  •  Wi-Fi aç\nSol altın ekran görüntüsünü al  •  Ekran görüntüsü al\nOBS’den video kaydını başlat / durdur\nEkran Alıntısı Aracı kayıt başlat / durdur\nWhatsApp’tan Aile grubuna merhaba yaz\nDiscord’dan Deniz isimli kişiye selam gönder\n\n"+"Tuş ayarından tek basış veya basılı tutma modunu seç.\nBluetooth ayarlarını aç   •   Koyu modu aç\nDosya uzantılarını göster   •   İndirilenleri aç\nGörev yöneticisini aç   •   Ekran görüntüsü al\nNot al yarın sunum var   •   Google’da hava durumu ara\n\
Elrean’in ilk videosunu aç   •   Ayarları aç\
Eren Yuko isimli kişiye selam naber yaz\
Mail gönder   •   Parlaklığı yüzde 50 yap   •   Ekran çok karanlık\nFotoğrafları aç   •   Tatil fotoğrafını aç\nElrean’in attığı son videoyu aç\nWhatsApp’tan Ali’ye mesaj yaz, yarın görüşürüz\nİlk kullanımda numarayı gir. Mesajı WhatsApp’ta kendin gönder.\n\nSesi %40’a ayarla   •   Sesi 10 artır   •   Sesi kapat\nSonraki şarkı   •   Duraklat   •   Devam et\nNot defteri aç   •   Ayarlar aç   •   Tarayıcı aç\n\nYouTube’dan [konu] aç\nSpotify’dan [şarkı] çal\nWhatsApp’ı aç\n\n[Dosya adı] videosunu aç\nAranan klasörler\n"+'\n'.join(self.roots())+'\n\nBirden fazla eşleşme varsa listeden seç. Spotify otomatik çalma için masaüstü uygulamasında oturum aç.')
    def choose(self):
        path=QFileDialog.getExistingDirectory(self,'Ek medya klasörünü seç',self.folder)
        if path:
            self.folder=path
            with self.db:self.db.execute('update users set folder=? where id=?',(path,self.key))
            self.status.setText('Ek klasör   ·   '+path)
    def send(self):
        if self.edit.text().strip():self.start(self.edit.text().strip())
    def busy(self,b):
        for w in (self.go,self.logout,self.edit,self.keybtn):w.setEnabled(not b)
        self.mic.setEnabled(not b or self.loop)
        self.mic.setText(('Bırakınca işle' if self.hold else '■   İptal') if self.loop else '●   '+self.idle_label())
        if b:self.wave.timer.start(45)
        else:self.wave.timer.stop();self.wave.power=0;self.wave.phase=0;self.wave.update()
    def start(self,text):
        if not self.go.isEnabled():return
        self.busy(True);self.edit.clear();self.notify('Hazırlanıyor…')
        self.job=Task(text,self.roots());self.job.hold=self.hold and not text;self.job.state.connect(self.notify)
        self.job.level.connect(self.sound);self.job.done.connect(self.finish);self.job.start()
    def email(self,kind,address,body):
        d=QDialog(self);d.setWindowTitle('E-posta taslağı');d.resize(470,350)
        l=box(d,pad=18);a=QLineEdit(address);subject=QLineEdit();text=QPlainTextEdit(body)
        a.setPlaceholderText('Alıcı e-posta adresi');subject.setPlaceholderText('Konu')
        for w in (a,subject,text):l.addWidget(w)
        l.addWidget(label('Gönderimi e-posta uygulamasında tamamla.','sub'))
        l.addWidget(btn('Taslağı aç',d.accept,'main'))
        if not d.exec_():return 'İptal edildi.'
        if not re.fullmatch(r'[\w.+-]+@[\w.-]+\.\w+',a.text().strip()):return 'Adres geçersiz.'
        os.startfile('mailto:'+a.text().strip()+'?subject='+quote(subject.text(),safe='')+'&body='+quote(text.toPlainText(),safe=''))
        return 'E-posta taslağı açıldı.'
    def compose(self,who,msg):
        d=QDialog(self);d.setWindowTitle('WhatsApp taslağı');d.setMinimumWidth(440)
        l=box(d,pad=22)
        l.addWidget(label('Mesajı kontrol et','brand'))
        name=QLineEdit(who);phone=QLineEdit();body=QPlainTextEdit(msg)
        def lookup():
            row=self.db.execute('select phone from contacts where owner=? and name=?',(self.key,norm(name.text()))).fetchone()
            phone.setText(row[0] if row else '')
        contacts=[row[0] for row in self.db.execute('select name from contacts where owner=? order by name',(self.key,))]
        if contacts:
            completer=QCompleter(contacts,name);completer.setCaseSensitivity(Qt.CaseInsensitive);name.setCompleter(completer)
            choose=QComboBox();choose.addItem('Kayıtlı kişilerden seç');choose.addItems(contacts)
            choose.activated.connect(lambda i:name.setText(contacts[i-1]) if i else None)
            l.addWidget(choose)
        name.textChanged.connect(lookup);lookup()
        phone.setPlaceholderText('+90 5XX XXX XX XX')
        for title,w in [('Alıcı',name),('Ülke koduyla telefon',phone),('Mesaj',body)]:
            l.addWidget(label(title,'sub'));l.addWidget(w)
        remember=QCheckBox('Bu numarayı yerel profilimde hatırla');l.addWidget(remember)
        notice=label('Metin WhatsApp’a aktarılır. Gönder tuşuna sen basarsın.','tag');l.addWidget(notice)
        def accept():
            num=re.sub(r'[\s()+-]','',phone.text())
            if num.startswith('05') and len(num)==11:num='9'+num
            if not norm(name.text()) or not re.fullmatch('[1-9][0-9]{7,14}',num) or not body.toPlainText().strip():
                notice.setText('Adı, telefon numarasını ve mesajı kontrol et.');return
            d.num=num;d.accept()
        def forget():
            with self.db:self.db.execute('delete from contacts where owner=? and name=?',(self.key,norm(name.text())))
            phone.clear();remember.setChecked(False);notice.setText('Bu kişinin kayıtlı numarası silindi.')
        if contacts:l.addWidget(btn('Bu numarayı unut',forget,'link'))
        l.addWidget(btn('WhatsApp’ta taslak aç',accept,'main'));l.addWidget(btn('Vazgeç',d.reject,'link'))
        if not d.exec_():return 'Taslak iptal edildi.'
        if remember.isChecked():
            with self.db:self.db.execute('insert or replace into contacts values(?,?,?)',(self.key,norm(name.text()),d.num))
        args='phone='+d.num+'&text='+quote(body.toPlainText(),safe='')
        try:os.startfile('whatsapp://send?'+args)
        except OSError:os.startfile('https://web.whatsapp.com/send?'+args)
        return 'Taslak WhatsApp’a aktarıldı. Gönderilmedi.'
    def confirm_chat(self,data):
        d=QDialog(self);d.setMinimumWidth(465);d.setWindowTitle(data['platform']+' · Mesaj')
        l=box(d,pad=22)
        l.addWidget(label('Mesajı kontrol et','brand'))
        l.addWidget(label(data['platform']+'   /   '+('Grup adı' if data['group'] else 'Kişi adı'),'tag'))
        recipient=QLineEdit(data['who']);recipient.setPlaceholderText('Sohbette görünen tam ad')
        msg=QPlainTextEdit(data['body']);msg.setFixedHeight(115);msg.setPlaceholderText('Mesajını yaz')
        l.addWidget(recipient);l.addWidget(msg)
        hint=label('Onayından sonra tam isim aranır. İşlem bitene kadar klavyeyi ve fareyi kullanma. Aynı adlı kişiler veya gruplar varsa vazgeç.','sub')
        l.addWidget(hint)
        def approve():
            who,body=recipient.text().strip(),msg.toPlainText().strip()
            if not who or not body or len(body)>1500 or len(who)>100 or re.search(r'[\x00-\x1f]',who+body):
                hint.setText('Tam ad ve en fazla 1500 karakterlik tek satır mesaj gir.');return
            data.update(who=who,body=body);d.accept()
        cancel=btn('Vazgeç',d.reject,'link');cancel.setDefault(True)
        submit=btn('Sohbeti bul ve gönder',approve,'main');submit.setAutoDefault(False)
        l.addWidget(submit);l.addWidget(cancel)
        return d.exec_()==QDialog.Accepted
    def take_shot(self,part):
        screen=self.mini.screen() if self.isHidden() else self.screen()
        visible=self.mini if self.isHidden() else self
        visible.hide()
        def grab():
            try:
                path=actions.save_image(screen.grabWindow(0).toImage(),part)
                self.latest_image=path
                self.imagebtn.show()
                result='Kaydedildi · '+str(path)
            except Exception as e:result='Ekran görüntüsü alınamadı. '+str(e)
            finally:visible.show()
            self.finish(result)
        QTimer.singleShot(350,grab)
    def finish(self,result):
        self.job.wait();self.poll.stop();self.source=None;self.loop=False;self.sound(0)
        if self.closing:self.close();return
        if isinstance(result,dict):
            if 'capture' in result:
                self.take_shot(result['capture']);return
            if self.isHidden():self.expand()
            self.unbind()
            try:accepted=self.confirm_chat(result)
            finally:self.unbind()
            if accepted:
                self.notify('Sohbet doğrulanıyor…')
                self.job=Task(result['platform']+' · Mesaj',[])
                self.job.delivery=result
                self.job.done.connect(self.finish)
                self.job.start();return
            result='Gönderim iptal edildi.'
        if isinstance(result,tuple):
            self.loop=False
            if self.isHidden():self.expand()
            self.job.text='E-posta taslağı' if len(result)==3 else 'WhatsApp taslağı'
            try:result=self.email(*result) if len(result)==3 else self.compose(*result)
            except Exception:result='Taslak açılamadı.'
        if isinstance(result,list):
            if len(result)>1 and self.isHidden():self.expand()
            path=str(result[0])
            if len(result)>1:
                path,ok=QInputDialog.getItem(self,'Dosya seç','Eşleşen dosyalar',[str(x) for x in result],0,False)
                if not ok:path=''
            result='Seçim iptal edildi.'
            if path:
                try:os.startfile(path);result='Dosya açıldı   ·   '+Path(path).name
                except OSError:result='Dosya açılamadı. Varsayılan oynatıcıyı kontrol et.'
        self.sound(0)
        if result.startswith(('İşlem tamamlanamadı','Google ses')):self.loop=False
        if result not in ('Dinliyorum…','Dinleme iptal edildi.','İptal edildi.'):
            self.last.setText(((self.job.text or 'Mikrofon')+' · '+result)[:82])
            self.history.insertItem(0,time.strftime('%H:%M')+'    '+(self.job.text or 'Mikrofon')+'    /    '+result)
        self.notify('Komutunuz bekleniyor')
        if result.startswith(('İşlem tamamlanamadı','Google ses')):self.notify(result)
        self.busy(False);self.setFocus();self.focus_key()

    def closeEvent(self,event):
        if self.job and self.job.isRunning():
            self.closing=True;self.loop=False;self.job.requestInterruption();self.status.setText('İşlem bitince pencereyi kapatabilirsin.');event.ignore()
        else:
            self.loop=False;self.active=False;self.unbind()
            if self.mini:self.mini.close()
            event.accept()

if __name__=='__main__':
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    app=QApplication(sys.argv);app.setApplicationName('Yanki');app.setStyleSheet(STYLE)
    win=Window();win.show();sys.exit(app.exec_())


