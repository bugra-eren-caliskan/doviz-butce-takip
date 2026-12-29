import os
import sys
import PyQt5
import pandas as pd
import matplotlib.pyplot as plt

from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from PyQt5.QtWidgets import QApplication, QWidget,QMainWindow,QMessageBox,QLineEdit,QTableWidgetItem,QHeaderView,QVBoxLayout
from ana_ekran import Ui_MainWindow as Ana_Ekran
from giris_ekran import Ui_MainWindow as Giris_Ekran
from datetime import datetime, timedelta

from database import DataBase
from api import API

os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = os.path.join(
    os.path.dirname(PyQt5.__file__), "Qt5", "plugins", "platforms"
)

class Pencere(QMainWindow,Giris_Ekran):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.db = DataBase()
        self.setWindowTitle("Döviz & Bütçe - Giriş")
        

        self.pushButton.clicked.connect(self.giris_yap)   
        self.pushButton_2.clicked.connect(self.kayit_ol)
        self.checkBox.toggled.connect(self.sifre_goster)
        self.checkBox_2.toggled.connect(self.sifre_goster)
        

    def giris_yap(self):
        eposta = self.lineEdit.text()
        sifre = self.lineEdit_2.text()

        kullanici = self.db.kisi_getir(eposta,sifre)
        if (kullanici):
            self.ana_ekran = AnaEkran(self.db)
            self.ana_ekran.show()
            self.close()
        else:
            QMessageBox.warning(self, "Hata", "E-posta veya şifre hatalı!")
                    
    def kayit_ol(self):
        ad = self.lineEdit_3.text()
        soyad = self.lineEdit_4.text()
        eposta = self.lineEdit_5.text()
        sifre = self.lineEdit_6.text()

        if not ad or not soyad or not eposta or not sifre:
            QMessageBox.warning(self,"Hata","Tüm Alanları Lütfen Doldurun")
        elif "@" not in eposta:
            QMessageBox.warning(self,"Hata","Geçerli Bir eposta giriniz")
        else:
            self.db.kayit_olustur(ad,soyad,eposta,sifre)
            QMessageBox.information(self,"Başarılı","Kayıt Oluşturuldu")

    def sifre_goster(self):
        if self.checkBox.isChecked():
            self.lineEdit_2.setEchoMode(QLineEdit.Normal)
        else:
            self.lineEdit_2.setEchoMode(QLineEdit.Password)

        if self.checkBox_2.isChecked():
            self.lineEdit_6.setEchoMode(QLineEdit.Normal)
        else:
            self.lineEdit_6.setEchoMode(QLineEdit.Password)

            
class AnaEkran(QMainWindow, Ana_Ekran):
    def __init__(self, db):
        super().__init__()
        self.setupUi(self)
        self.db = db
        self.api= API()
        self.setWindowTitle("Döviz & Bütçe")

        self.tableWidget.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tableWidget_3.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tableWidget_4.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tableWidget.verticalHeader().setVisible(False)
        self.tableWidget_3.verticalHeader().setVisible(False)
        self.tableWidget_4.verticalHeader().setVisible(False)

        self.pushButton.clicked.connect(self.ana_ekran_gecis)
        self.pushButton_4.clicked.connect(self.canli_kur_gecis)
        self.pushButton_3.clicked.connect(self.butce_islemleri_gecis)
        self.pushButton_2.clicked.connect(self.ai_tahmin_gecis)
        self.pushButton_5.clicked.connect(self.cikis_yap)
        self.pushButton_7.clicked.connect(self.butce_islemleri_gecis)
        self.pushButton_6.clicked.connect(lambda: self.kur_guncelle(uyari_goster=True))
        self.pushButton_10.clicked.connect(lambda: self.kur_guncelle(uyari_goster=True))
        self.kur_guncelle(uyari_goster=False)
        self.pushButton_8.clicked.connect(self.donustur)
        self.lineEdit.textChanged.connect(self.kur_ara)
        self.lineEdit_3.textChanged.connect(self.kur_ara)
        self.comboBox_3.currentTextChanged.connect(self.ture_gore_filtrele)
        self.pushButton_9.clicked.connect(self.donustur)
        self.btn_ekle.clicked.connect(self.butce_islem)
        self.btn_sil.clicked.connect(self.butce_sil)
        self.btn_tahmin_calistir_2.clicked.connect(self.grafik)
        self.butce_tablosu_guncelle()

        self.txt_ara_2.textChanged.connect(self.butce_filtrele)
        self.cmb_filtre_tur_2.currentTextChanged.connect(self.butce_filtrele)
        self.cmb_filtre_birim_2.currentTextChanged.connect(self.butce_filtrele)
        self.tableWidget_2.verticalHeader().setVisible(False)

        self.fig = Figure(figsize=(8, 4), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvas(self.fig)

        layout = QVBoxLayout(self.frame_2)
        layout.addWidget(self.canvas)

    def ana_ekran_gecis(self):       
        self.stackedWidget.setCurrentIndex(0)
    def canli_kur_gecis(self):
        self.stackedWidget.setCurrentIndex(1)
    def butce_islemleri_gecis(self):
        self.stackedWidget.setCurrentIndex(2)
    def ai_tahmin_gecis(self):
        self.stackedWidget.setCurrentIndex(3)
    def cikis_yap(self):
        QApplication.quit()

    def kur_guncelle(self,uyari_goster=False):
        canli = self.api.guncel_kur_getir()

        if not canli:
            QMessageBox.warning(self, "Bağlantı Hatası", "Canlı kurlar alınamadı!")
            return

        if self.db.kur_kaydet(canli)== False and uyari_goster==True:
            QMessageBox.warning(self, "Bilgi", "Kurlar zaten güncel, lütfen biraz bekleyiniz.")

        satir_verileri = []
        canli.pop("Update_Date", None)

        for kod in canli:
            bilgi = canli[kod]
            satir_verileri.append([
                kod,
                bilgi.get("Alış", "-"),
                bilgi.get("Satış", "-"),
                bilgi.get("Değişim", "-")
            ])

        self.df = pd.DataFrame(satir_verileri, columns=["Birim", "Alış", "Satış", "Değişim"])

        satir, sutun = self.df.shape
        basliklar = self.df.columns.tolist()

        for tablo in (self.tableWidget, self.tableWidget_3):
            tablo.setRowCount(satir)
            tablo.setColumnCount(sutun)
            tablo.setHorizontalHeaderLabels(basliklar)
            for i in range(satir):
                for j in range(sutun):
                    veri = self.df.iloc[i, j]
                    item = QTableWidgetItem(str(veri))
                    tablo.setItem(i, j, item)
            tablo.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        usd = self.db.kur_deger_getirme("USD","Alış")
        self.lbl_usd_val.setText(usd)

        eur = self.db.kur_deger_getirme("EUR","Alış")
        self.lbl_eur_val.setText(eur)

        gram = self.db.kur_deger_getirme("gram-altin","Alış")
        self.lbl_altin_val.setText(gram)

        gbp = self.db.kur_deger_getirme("GBP","Alış")
        self.lbl_gbp_val.setText(gbp)

        son_tarih = list(self.db.collection1.find_one().values())[1]
        self.label_14.setText(str(son_tarih))

    def donustur(self):
        miktar_str = self.lineEdit_2.text().strip()
        if miktar_str:
            miktar = float(miktar_str)
            satilan_birim = self.comboBox.currentText()
            deger_str = self.db.kur_deger_getirme(satilan_birim, "Alış")
            deger = float(deger_str.replace(".", "").replace(",", "."))
            sonuc = deger * miktar
            self.label_10.setText(str(sonuc))

        miktar1_str = self.lineEdit_5.text().strip()
        if miktar1_str:
            miktar1 = float(miktar1_str)
            satilan_birim1 = self.comboBox_7.currentText()
            deger_str1 = self.db.kur_deger_getirme(satilan_birim1, "Alış")
            deger1 = float(deger_str1.replace(".", "").replace(",", "."))
            sonuc = deger1 * miktar1
            self.label_23.setText(str(sonuc))

        if not miktar_str and not miktar1_str:
            QMessageBox.warning(self, "Uyarı", "Lütfen bir miktar giriniz!")
        
    def kur_ara(self, aranan):
        aranan = aranan.strip().lower()

        for tablo in (self.tableWidget, self.tableWidget_3):
            for satir in range(tablo.rowCount()):
                item = tablo.item(satir, 0)
                if item is not None:
                    metin = item.text().lower()
                    tablo.setRowHidden(satir, aranan not in metin)

    def ture_gore_filtrele(self, secili_tur):
        kayit = self.db.collection1.find_one({}, {"_id": 0})
        if not kayit:
            return

        for satir in range(self.tableWidget_3.rowCount()):
            item = self.tableWidget_3.item(satir, 0)
            if item is not None:
                birim = item.text()
                tur = kayit.get(birim, {}).get("Tür", "")

                goster = (secili_tur == "Tümü" or tur == secili_tur)
                self.tableWidget_3.setRowHidden(satir, not goster)

    def butce_islem(self):
        tür = self.cmb_tur.currentText()
        kategori = self.cmb_kategori.currentText()
        acıklama = self.txt_aciklama.text()
        tutar = self.txt_tutar.text()
        birim = self.cmb_birim.currentText()
        tarih = self.date_islem.date().toString("dd-MM-yyyy")
        if not tutar:
            QMessageBox.warning(self, "Uyarı", "Lütfen bir miktar giriniz!")
            return False
        else:
            self.db.butce(tür,kategori,acıklama,tutar,birim,tarih)
            QMessageBox.information(self, "Başarılı", "Kayıt Eklendi")
            self.butce_tablosu_guncelle()

    def grafik(self):
        birim = self.cmb_varlik_2.currentText()
        zaman_dilimi = int(self.cmb_zaman_2.currentText().split()[0])
        veriler = self.api.gecmis_kur_getirme(birim,zaman_dilimi)
        self.db.gecmis_veriler_kayıt(veriler)

        kayit = self.db.gecmis_veriler_getir()
        if not kayit:
            return

        tarihler = []
        alislar = []
        satislar = []

        for tarih, deger in kayit.items():
            if isinstance(deger, dict) and deger.get("Alış") and deger.get("Satış"):
                tarihler.append(tarih)
                alislar.append(float(deger["Alış"]))
                satislar.append(float(deger["Satış"]))

        if len(tarihler) == 0:
            return
        self.ax.clear()

        self.ax.plot(tarihler, alislar, marker="o", label="Alış", color="#1f77b4")
        self.ax.plot(tarihler, satislar, marker="s", label="Satış", color="#d62728")

        adim = 3
        indexler = []
        etiketler = []
        for i in range(0, len(tarihler), adim):
            indexler.append(i)
            etiketler.append(tarihler[i])

        self.ax.set_xticks(indexler)
        self.ax.set_xticklabels(etiketler, rotation=45, ha="right", fontsize=8)

        birim_adi = kayit.get("Birim", birim)
        self.ax.set_title(f"{birim_adi} - Alış / Satış Grafiği")
        self.ax.set_xlabel("Tarih")
        self.ax.set_ylabel("Kur (TL)")
        self.ax.grid(True, linestyle="--", alpha=0.6)
        self.ax.legend()

        self.fig.tight_layout()
        self.canvas.draw()

        self.lbl_insight1_desc_2.setText("AI analizi hazırlanıyor...")
        QApplication.processEvents() 

        yorum = self.api.ai_yorum_getir(birim_adi, tarihler, alislar)
        if yorum:
            self.lbl_insight1_desc_2.setText(yorum)
        else:
            self.lbl_insight1_desc_2.setText("AI yorumu şu an alınamadı, lütfen tekrar deneyin.")
        
    def butce_tablosu_guncelle(self):
        kayitlar = self.db.butce_getir()
        basliklar = ["Tarih", "Tür", "Kategori", "Açıklama", "Tutar", "Birim"]
        self.butce_df = pd.DataFrame(kayitlar, columns=basliklar)
        satir, sutun = self.butce_df.shape

        for tablo in (self.tableWidget_2, self.tableWidget_4):
            tablo.setRowCount(satir)
            tablo.setColumnCount(sutun)
            tablo.setHorizontalHeaderLabels(basliklar)

            for i in range(satir):
                for j in range(sutun):
                    veri = self.butce_df.iloc[i, j]
                    item = QTableWidgetItem(str(veri))
                    tablo.setItem(i, j, item)

            tablo.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        self.butce_filtrele()
        self.butce_ozet_guncelle()

    def butce_filtrele(self):
        aranan = self.txt_ara_2.text().strip().lower()
        secili_tur = self.cmb_filtre_tur_2.currentText()
        secili_birim = self.cmb_filtre_birim_2.currentText()

        for satir in range(self.tableWidget_4.rowCount()):
            tur = self.tableWidget_4.item(satir, 1).text()
            kategori = self.tableWidget_4.item(satir, 2).text().lower()
            aciklama = self.tableWidget_4.item(satir, 3).text().lower()
            birim = self.tableWidget_4.item(satir, 5).text()

            arama_uygun = (aranan in kategori or aranan in aciklama)
            tur_uygun = (secili_tur == "Tüm Türler" or tur == secili_tur)
            birim_uygun = (secili_birim == "Tüm Birimler" or secili_birim in birim)

            
            goster = arama_uygun and tur_uygun and birim_uygun
            self.tableWidget_4.setRowHidden(satir, not goster)

    def butce_sil(self):
        kayitlar = self.db.butce_getir()
        self.butce_kayitlar = kayitlar 

        secili_satir = self.tableWidget_4.currentRow()
        if secili_satir == -1:
            QMessageBox.warning(self, "Uyarı", "Lütfen silmek istediğiniz kaydı seçin!")
            return

        kayit_id = self.butce_kayitlar[secili_satir]["_id"]
        self.db.butce_sil(kayit_id)
        self.butce_tablosu_guncelle()
        QMessageBox.information(self, "Başarılı", "Kayıt silindi.")

    def butce_ozet_guncelle(self):
        kayitlar = self.db.butce_getir()
        toplam_gelir = 0.0
        toplam_gider = 0.0
        toplam_yatirim = 0.0

        for kayit in kayitlar:
            tur = kayit.get("Tür", "")
            birim = kayit.get("Birim", "TRY")
            tutar_str = str(kayit.get("Tutar", "0")).replace(",", ".")

            try:
                tutar = float(tutar_str)
            except ValueError:
                continue

            if birim == "TRY":
                tl_tutar = tutar
            else:
                if birim == "Altın (gr)":
                    kur_kodu = "gram-altin"
                else:
                    kur_kodu = birim

                deger_str = self.db.kur_deger_getirme(kur_kodu, "Alış")
                if not deger_str:
                    continue
                kur = float(deger_str.replace(".", "").replace(",", "."))
                tl_tutar = tutar * kur

            if tur == "Gelir":
                toplam_gelir += tl_tutar
            elif tur == "Gider":
                toplam_gider += tl_tutar
            elif tur == "Yatırım":
                toplam_yatirim += tl_tutar

        net = toplam_gelir - toplam_gider
        toplam_varlik = net + toplam_yatirim

        self.lbl_toplam_gelir.setText(f"+{toplam_gelir:,.2f} ₺")
        self.lbl_toplam_gider.setText(f"-{toplam_gider:,.2f} ₺")
        self.lbl_net_butce.setText(f"{net:+,.2f} ₺")
        self.label_12.setText(f"{toplam_varlik:,.2f} ₺")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    pencere = Pencere()
    pencere.show()
    sys.exit(app.exec_())