import requests
import os

from google import genai
from evds import evdsAPI
from datetime import datetime, timedelta

import yfinance as yf

def env_yukle():
    env_yolu = os.path.join(os.path.dirname(__file__), ".env")
    if not os.path.exists(env_yolu):
        return
    with open(env_yolu, "r", encoding="utf-8") as dosya:
        for satir in dosya:
            satir = satir.strip()
            if not satir or satir.startswith("#") or "=" not in satir:
                continue
            anahtar, deger = satir.split("=", 1)
            os.environ.setdefault(anahtar.strip(), deger.strip())

env_yukle()

EVDS_API_KEY = os.getenv("EVDS_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

class API():
    def __init__(self):
        self.evds = None
        self.gemini_client = None
        self.truncgil_url = "https://finans.truncgil.com/today.json"
        self.headers = {"User-Agent": "Mozilla/5.0"}

    def guncel_kur_getir(self):
        try:
            cevap = requests.get(self.truncgil_url,headers = self.headers,timeout=5)
            cevap.raise_for_status()
            return cevap.json()
        except Exception as e:
            print("Trunçgil Kur Hatası:", e)
            return None

    def kur_guncelleme(self):
        return self.güncel_kur_getir()

    def gecmis_kur_getirme(self,birim,gün):
        if birim == "Gram Altın":
            return self.gram_altin_gecmis_getir(gün)

        bugun = datetime.now()
        önce = bugun - timedelta(days=int(gün))
        temiz_birim = birim.split("/")[0].strip().upper()

        try:
            if self.evds is None:
                self.evds = evdsAPI(EVDS_API_KEY)

            veriler = self.evds.get_data(
                [f"TP.DK.{temiz_birim}.A.YTL", f"TP.DK.{temiz_birim}.S.YTL"],
                startdate=önce.strftime("%d-%m-%Y"),
                enddate=bugun.strftime("%d-%m-%Y"),
                raw=True
            )
        except requests.exceptions.Timeout:
            print("EVDS bağlantısı zaman aşımına uğradı.")
            return None
        except Exception as e:
            print("EVDS Geçmiş Kur Hatası:", e)
            return None

        belge = {
            "Birim": temiz_birim,
            "Update_Date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        for v in veriler:
            tarih = v["Tarih"]
            alis = v.get(f"TP_DK_{temiz_birim}_A_YTL")
            satis = v.get(f"TP_DK_{temiz_birim}_S_YTL")

            if alis is None and satis is None:
                continue

            belge[tarih] = {
                "Alış": alis,
                "Satış": satis
            }
        return belge

    def gram_altin_gecmis_getir(self, gün):
        bugun = datetime.now()
        önce = bugun - timedelta(days=int(gün))
        baslangic = önce.strftime("%Y-%m-%d")
        bitis = (bugun + timedelta(days=1)).strftime("%Y-%m-%d")

        try:
            ons = yf.Ticker("GC=F").history(start=baslangic, end=bitis)["Close"]
            dolar = yf.Ticker("TRY=X").history(start=baslangic, end=bitis)["Close"]
        except Exception as e:
            print("Gram Altın Verisi Hatası:", e)
            return None

        ons.index = ons.index.strftime("%d-%m-%Y")
        dolar.index = dolar.index.strftime("%d-%m-%Y")

        belge = {
            "Birim": "Gram Altın",
            "Update_Date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        for tarih in ons.index:
            if tarih in dolar.index:
                gram = (ons[tarih] * dolar[tarih]) / 31.1035
                fiyat = round(float(gram), 2)
                belge[tarih] = {
                    "Alış": fiyat,
                    "Satış": fiyat
                }

        return belge

    def ai_yorum_getir(self, birim, tarihler, alislar):
        try:
            if self.gemini_client is None:
                self.gemini_client = genai.Client(api_key=GEMINI_API_KEY)

            # Tarih ve fiyatları Gemini'nin okuyabileceği düz metne çevir
            veri_metni = ""
            for t, f in zip(tarihler, alislar):
                veri_metni += f"{t}: {f} TL\n"

            soru = (
                f"Sen bir finans analiz asistanısın. Aşağıda {birim} varlığının "
                f"geçmiş alış fiyatları var:\n{veri_metni}\n"
                "Bu verilere göre ve internetteki daha uzun süreli verilere göre kısa ve sade bir Türkçe yorum yap: "
                "genel eğilim nedir (yükseliş/düşüş/yatay) ve kısa vadede "
                "vereceğin bilgileri daha basit anlat kullanıcı anlasın"
                "kullanıcıya tahminine göre almak mantıklı mı yada değil mi diye bir yorum da ekle"
                "nelere dikkat edilmeli? En fazla 4-5 cümle yaz. "
                "Sonuna yatırım tavsiyesi olmadığını ekle."
            )

            cevap = self.gemini_client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=soru
            )
            return cevap.text
        except Exception as e:
            print("Gemini Hatası:", e)
            return None
                        


if __name__ == "__main__":
    api = API()

    print("--- 1. TRUNÇGİL CANLI KUR TESTİ ---")
    canli = api.guncel_kur_getir()
    if canli:
        print("Güncelleme Zamanı:", canli.get("Update_Date"))
        print("USD Alış / Satış:", canli["USD"]["Alış"], "/", canli["USD"]["Satış"])
        print("EUR Alış / Satış:", canli["EUR"]["Alış"], "/", canli["EUR"]["Satış"])
        print("Gram Altın:", canli["gram-altin"]["Alış"], "/", canli["gram-altin"]["Satış"])
        print("Gümüş:", canli["gumus"]["Alış"], "/", canli["gumus"]["Satış"])

        # Tüm mevcut birim kodlarını görmek için:
        print("\nMevcut tüm birimler:", list(canli.keys()))
    else:
        print("Canlı kurlar alınamadı!")

 

        

