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
QLineEdit{background:#111523;padding:13px;selection-background-color:#6657bf}
QLineEdit:focus{border-color:#b399ff}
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
        super().__init__();self.text=text;self.roots=roots
    def listen(self):
        import sounddevice as sd, speech_recognition as sr
        import array
        frames=[];quiet=0;started=False;noise=[]
        with sd.RawInputStream(samplerate=16000,channels=1,dtype='int16',blocksize=800) as mic:
            self.state.emit('Dinliyorum…')
            for i in range(220):
                if self.isInterruptionRequested(): raise ValueError('Dinleme iptal edildi.')
                data=bytes(mic.read(800)[0]);frames.append(data)
                rms=math.sqrt(sum(x*x for x in array.array('h',data))/800)
                self.level.emit(min(1,rms/1800))
                if i<5: noise.append(rms)
                if rms>max(65,min(850,min(noise)*2.4)):
                    started=True;quiet=0
                else: quiet+=1
                if started and quiet>=18: break
                if not started and i>=110: raise ValueError('Ses algılanmadı. Mikrofonu kontrol et.')
        self.state.emit('Konuşma çözümleniyor…')
        r=sr.Recognizer();r.operation_timeout=9
        try:return r.recognize_google(sr.AudioData(b''.join(frames),16000,2),language='tr-TR',endpoint='https://www.google.com/speech-api/v2/recognize')
        except sr.UnknownValueError: raise ValueError('Söylediğini anlayamadım. Yeniden dene.')
        except sr.RequestError: raise ValueError('Google ses tanıma servisine ulaşılamadı.')
    def run(self):
        try:
            if not self.text:self.text=self.listen()
            if self.isInterruptionRequested():raise ValueError('İptal edildi.')
            action,q=parse(self.text)
            self.state.emit('İşleniyor   ·   '+self.text[:60])
            if action=='draft':self.done.emit(q)
            elif action in ('video','photo'):
                paths=videos(q,self.roots,action=="photo")
                if not paths:raise ValueError('Dosya bulunamadı. Klasör ekleyebilir veya adı kısaltabilirsin.')
                self.done.emit(paths)
            else:self.done.emit(launch(action,q))
        except ValueError as e:self.done.emit(str(e))
        except Exception as e:self.done.emit('İşlem tamamlanamadı. '+str(e)[:140])

examples=[
('01    Bilgisayarım','Tatil videosunu aç'),('02    Ses düzeyi','Sesi yüzde 15 kıs'),
('03    YouTube',"YouTube’dan doğa belgeseli aç"),('04    Spotify',"Spotify’dan İzmir Marşı çal"),
('05    WhatsApp',"WhatsApp’ı aç"),('06    Uygulamalar','Hesap makinesini aç')]

class Window(QWidget):
    def __init__(self):
        super().__init__();self.setWindowTitle('Yankı 2   /   Sesli Kontrol');self.resize(1020,770)
        data=Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation));data.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(data/'profiles.sqlite')
        self.db.execute("create table if not exists users(id text primary key,name text,salt blob,digest blob,folder text)")
        self.stack=QStackedLayout(self);self.stack.setContentsMargins(0,0,0,0)
        self.db.execute("create table if not exists contacts(owner text, name text, phone text, primary key(owner,name))")
        self.job=None;self.login()
    def showpage(self,page):
        old=self.stack.currentWidget();self.stack.addWidget(page);self.stack.setCurrentWidget(page)
        if old:self.stack.removeWidget(old);old.deleteLater()
    def login(self):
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
        self.logout=btn('Çıkış yap',self.login);top.addWidget(self.logout)
        l.addWidget(label('Merhaba, '+name[:22],'title'))
        self.wave=Wave();l.addWidget(self.wave,3)
        self.status=label('Hazır   ·   Mikrofon kapalı','tag');self.status.setAlignment(Qt.AlignCenter);l.addWidget(self.status)
        row=box(h=True);l.addLayout(row)
        self.edit=QLineEdit();self.edit.setPlaceholderText('Bir komut yaz veya mikrofonu kullan…')
        self.edit.returnPressed.connect(self.send);row.addWidget(self.edit,1)
        self.go=btn('Gönder  ↗',self.send);row.addWidget(self.go)
        self.mic=btn('●   Dinle',lambda:self.start(''),'main');row.addWidget(self.mic)
        l.addWidget(label('Dinle’ye bastığında tek komut kaydedilir ve metne çevrilmek üzere Google’a gönderilir.','sub'))
        l.addWidget(label('ÖRNEK KOMUTLAR    /    Yazı alanına eklemek için seç','tag'))
        grid=QGridLayout();l.addLayout(grid)
        for i,(title,example) in enumerate(examples):
            grid.addWidget(btn(title+'\n'+example,lambda s=example:self.fill(s),'card'),i//3,i%3)
        l.addWidget(label('BU OTURUM','tag'))
        self.history=QListWidget();self.history.setMinimumHeight(65);self.history.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.history.setTextElideMode(Qt.ElideNone);l.addWidget(self.history,1)
        self.showpage(page);self.edit.setFocus()
    def fill(self,s):self.edit.setText(s);self.edit.setFocus()
    def roots(self):
        S=QStandardPaths
        return list(dict.fromkeys([S.writableLocation(x) for x in [S.PicturesLocation,S.MoviesLocation,S.DesktopLocation,S.DownloadLocation,S.DocumentsLocation]]+([self.folder] if self.folder else [])))
    def guide(self):
        QMessageBox.information(self,'Komut rehberi',"Parlaklığı yüzde 50 yap   •   Ekran çok karanlık\nFotoğrafları aç   •   Tatil fotoğrafını aç\nElrean’in attığı son videoyu aç\nWhatsApp’tan Ali’ye mesaj yaz, yarın görüşürüz\nİlk kullanımda numarayı gir. Mesajı WhatsApp’ta kendin gönder.\n\nSesi %40’a ayarla   •   Sesi 10 artır   •   Sesi kapat\nSonraki şarkı   •   Duraklat   •   Devam et\nNot defteri aç   •   Ayarlar aç   •   Tarayıcı aç\n\nYouTube’dan [konu] aç\nSpotify’dan [şarkı] çal\nWhatsApp’ı aç\n\n[Dosya adı] videosunu aç\nAranan klasörler\n"+'\n'.join(self.roots())+'\n\nBirden fazla eşleşme varsa listeden seç. Spotify otomatik çalma için masaüstü uygulamasında oturum aç.')
    def choose(self):
        path=QFileDialog.getExistingDirectory(self,'Ek medya klasörünü seç',self.folder)
        if path:
            self.folder=path
            with self.db:self.db.execute('update users set folder=? where id=?',(path,self.key))
            self.status.setText('Ek klasör   ·   '+path)
    def send(self):
        if self.edit.text().strip():self.start(self.edit.text().strip())
    def busy(self,b):
        for w in (self.go,self.logout,self.mic,self.edit):w.setEnabled(not b)
        if b:self.wave.timer.start(45)
        else:self.wave.timer.stop();self.wave.power=0;self.wave.phase=0;self.wave.update()
    def start(self,text):
        if not self.go.isEnabled():return
        self.busy(True);self.edit.clear();self.status.setText('Hazırlanıyor…')
        self.job=Task(text,self.roots());self.job.state.connect(self.status.setText)
        self.job.level.connect(lambda v:setattr(self.wave,'power',v));self.job.done.connect(self.finish);self.job.start()
    def compose(self,who,msg):
        d=QDialog(self);d.setWindowTitle('WhatsApp taslağı');d.setMinimumWidth(440)
        l=box(d,pad=22)
        l.addWidget(label('Mesajı kontrol et','brand'))
        name=QLineEdit(who);phone=QLineEdit();body=QPlainTextEdit(msg)
        def lookup():
            row=self.db.execute('select phone from contacts where owner=? and name=?',(self.key,norm(name.text()))).fetchone()
            phone.setText(row[0] if row else '')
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
        l.addWidget(btn('WhatsApp’ta taslak aç',accept,'main'));l.addWidget(btn('Vazgeç',d.reject,'link'))
        if not d.exec_():return 'Taslak iptal edildi.'
        if remember.isChecked():
            with self.db:self.db.execute('insert or replace into contacts values(?,?,?)',(self.key,norm(name.text()),d.num))
        args='phone='+d.num+'&text='+quote(body.toPlainText(),safe='')
        try:os.startfile('whatsapp://send?'+args)
        except OSError:os.startfile('https://web.whatsapp.com/send?'+args)
        return 'Taslak WhatsApp’a aktarıldı. Gönderilmedi.'
    def finish(self,result):
        self.job.wait()
        if isinstance(result,tuple):
            self.job.text='WhatsApp taslağı'
            try:result=self.compose(*result)
            except Exception:result='Taslak açılamadı.'
        if isinstance(result,list):
            path=str(result[0])
            if len(result)>1:
                path,ok=QInputDialog.getItem(self,'Dosya seç','Eşleşen dosyalar',[str(x) for x in result],0,False)
                if not ok:path=''
            result='Seçim iptal edildi.'
            if path:
                try:os.startfile(path);result='Dosya açıldı   ·   '+Path(path).name
                except OSError:result='Dosya açılamadı. Varsayılan oynatıcıyı kontrol et.'
        self.status.setText(result);self.history.insertItem(0,time.strftime('%H:%M')+'    '+(self.job.text or 'Mikrofon')+'    /    '+result)
        self.busy(False);self.edit.setFocus()
    def closeEvent(self,event):
        if self.job and self.job.isRunning():
            self.job.requestInterruption();self.status.setText('İşlem bitince pencereyi kapatabilirsin.');event.ignore()
        else:event.accept()

if __name__=='__main__':
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    app=QApplication(sys.argv);app.setApplicationName('Yanki');app.setStyleSheet(STYLE)
    win=Window();win.show();sys.exit(app.exec_())

