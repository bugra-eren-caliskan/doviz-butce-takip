from datetime import datetime
from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError,DuplicateKeyError

import PyQt5

from PyQt5.QtWidgets import QApplication, QWidget,QMainWindow,QMessageBox,QLineEdit,QTableWidgetItem


class DataBase():
    def __init__(self):
        URL = "mongodb://localhost:27017"
        self.client = MongoClient(URL,serverSelectionTimeoutMS=4000)
        
        try:
            self.client.admin.command("ping")
            print("Başarılı bağlantı")
        except ServerSelectionTimeoutError as hata:
            print("Bağlanamadı")
            print(hata)
            raise
        
        self.giris_db = self.client["Giris_db"]
        self.collection = self.giris_db["Kullanici"]
        self.collection3 = self.giris_db["Bütçe"]

        self.kurlar_db = self.client["Kurlar"]
        self.collection1 = self.kurlar_db["Güncel_Kurlar"]
        self.collection2 = self.kurlar_db["Geçmiş_Veriler"]

        self.collection_olustur()
        #self.collection2.insert_one({"mesaj": "deneme"})
        
    def collection_olustur(self):
        if "Kullanici" not in self.giris_db.list_collection_names():
            self.giris_db.create_collection("Kullanici")
        if "Güncel_Kurlar" not in self.kurlar_db.list_collection_names():
            self.kurlar_db.create_collection("Güncel_Kurlar")
        if "Geçmiş_Veriler" not in self.kurlar_db.list_collection_names():
            self.kurlar_db.create_collection("Geçmiş_Veriler")
        if "Bütçe" not in self.giris_db.list_collection_names():
            self.giris_db.create_collection("Bütçe")

    def kisi_getir(self,eposta,sifre):
        user = self.collection.find_one({"E-posta":eposta,"Şifre":sifre})
        return user
         
    def kayit_olustur(self,ad,soyad,eposta,sifre):
            self.collection.insert_one({"İsim":ad,"Soy_İsim":soyad,"E-posta":eposta,"Şifre":sifre})

    def kur_kaydet(self,canli_kur):
        if not canli_kur:
            return False
        
        veri_zamani = canli_kur.get("Update_Date")
        if self.collection1.find_one({"Update_Date":veri_zamani}):
            return False

        self.collection1.delete_many({})

        kayit = canli_kur.copy()
        kayit["kayit_zamani"] = datetime.now()

        sonuc = self.collection1.insert_one(kayit)
        return True

    def kur_deger_getirme(self,kod,alan):
        deger = self.collection1.find_one({}, {f"{kod}.{alan}": 1, "_id": 0})
        if deger and kod in deger:
            alis = deger[kod].get(alan)
            return alis

    def butce(self,tür,kategori,acıklama,tutar,birim,tarih):
        self.collection3.insert_one({
            "Tür": tür,
            "Kategori": kategori,
            "Açıklama": acıklama,
            "Tutar": tutar,
            "Birim": birim,
            "Tarih": tarih
        })

    def butce_getir(self):
        kayitlar = list(self.collection3.find())
        return kayitlar

    def gecmis_veriler_kayıt(self,veriler):
        if not veriler:
            return
        self.collection2.delete_many({})
        self.collection2.insert_one(veriler)

    def gecmis_veriler_getir(self):
        return self.collection2.find_one()

    def butce_sil(self, kayit_id):
        self.collection3.delete_one({"_id": kayit_id})
    
