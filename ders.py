import json
import os
import tkinter as tk
from tkinter import messagebox, ttk
from openai import OpenAI

VERI_DOSYASI = "butce_verileri.json"

YATIRIM_FIYATLARI = {
    "Altın": {"2024": 2500.0, "2025": 3200.0, "2026": 4100.0},
    "Dolar": {"2024": 32.0, "2025": 36.0, "2026": 45.0},
    "Euro": {"2024": 35.0, "2025": 40.0, "2026": 49.0},
    "Borsa (Hisse)": {"2024": 100.0, "2025": 150.0, "2026": 220.0}
}


class JarvisOpenRouter:
    def __init__(self, api_key):
        self.history = [{
            "role": "system", 
            "content": "Sen finans uzmanı bir yapay zekasın. Kullanıcının verdiği yatırım portföyüne ve hedef yıla bakarak, piyasa koşullarını simüle eden mantıklı, gerçekçi bir gelecek fiyat ve toplam değer tahmini yapmalısın. Yanıtın kısa, net ve doğrudan tahmin rakamlarını içersin."
        }]
        self.client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)

    def soru_sor(self, komut):
        self.history.append({"role": "user", "content": komut})
        response = self.client.chat.completions.create(
            model="google/gemini-2.0-flash-001", 
            messages=self.history
        )
        cevap = response.choices[0].message.content
        self.history.append({"role": "assistant", "content": cevap})
        return cevap


beyin = JarvisOpenRouter("API KEY GİRİN")


def verileri_yukle():
    if os.path.exists(VERI_DOSYASI):
        with open(VERI_DOSYASI, "r", encoding="utf-8") as dosya:
            try:
                data = json.load(dosya)
                if isinstance(data, list):
                    return {"islemler": data, "yatirimlar": []}
                if "yatirimlar" not in data:
                    data["yatirimlar"] = []
                return data
            except json.JSONDecodeError:
                return {"islemler": [], "yatirimlar": []}
    return {"islemler": [], "yatirimlar": []}


def verileri_kaydet(veriler):
    with open(VERI_DOSYASI, "w", encoding="utf-8") as dosya:
        json.dump(veriler, dosya, ensure_ascii=False, indent=4)


def islem_ekle_gui(tur):
    try:
        miktar = float(entry_miktar.get())
        kategori = entry_kategori.get().strip()
        aciklama = entry_aciklama.get().strip()
        tarih = entry_tarih.get().strip() or "24-05-2026"

        if not kategori:
            messagebox.showwarning("Eksik Bilgi", "Lütfen bir kategori girin!")
            return

        veriler = verileri_yukle()
        yeni_islem = {
            "id": len(veriler["islemler"]) + 1,
            "tur": tur,
            "miktar": miktar,
            "kategori": kategori,
            "tarih": tarih,
            "aciklama": aciklama
        }
        veriler["islemler"].append(yeni_islem)
        verileri_kaydet(veriler)

        entry_miktar.delete(0, tk.END)
        entry_kategori.delete(0, tk.END)
        entry_aciklama.delete(0, tk.END)
        
        messagebox.showinfo("Başarılı", f"{tur.capitalize()} başarıyla eklendi!")
        arayuzu_guncelle()
    except ValueError:
        messagebox.showerror("Hata", " Lütfen miktar kısmına sadece sayı girin!")


def yatirim_ekle():
    try:
        tur = combo_yatirim_tur.get()
        adet = float(entry_yatirim_adet.get())
        tarih_str = entry_yatirim_tarih.get().strip() or "24-05-2026"
        
        yil = tarih_str.split("-")[-1]
        
        fiyat_sozlugu = YATIRIM_FIYATLARI.get(tur, {"2024": 1.0, "2025": 1.0, "2026": 1.0})
        o_zamanki_fiyat = fiyat_sozlugu.get(yil, fiyat_sozlugu["2026"])
        maliyet = adet * o_zamanki_fiyat

        veriler = verileri_yukle()
        yeni_yatirim = {
            "id": len(veriler["yatirimlar"]) + 1,
            "tur": tur,
            "adet": adet,
            "tarih": tarih_str,
            "alis_fiyati": o_zamanki_fiyat,
            "maliyet": maliyet
        }
        veriler["yatirimlar"].append(yeni_yatirim)
        verileri_kaydet(veriler)

        entry_yatirim_adet.delete(0, tk.END)
        messagebox.showinfo("Başarılı", f" {tur} alımı sisteme kaydedildi!")
        arayuzu_guncelle()
    except ValueError:
        messagebox.showerror("Hata", " Lütfen miktar kısmına sadece sayı girin!")


def tahmin_hesapla():
    try:
        hedef_yil = int(entry_tahmin_yil.get().strip())
        su_anki_yil = 2026
        secilen_tur = combo_tahmin_tur.get()
        
        if hedef_yil <= su_anki_yil:
            messagebox.showwarning("Geçersiz Yıl", "Lütfen gelecek bir yıl girin!")
            return
        
        veriler = verileri_yukle()
        toplam_adet = sum(y["adet"] for y in veriler["yatirimlar"] if y["tur"] == secilen_tur)
        
        if toplam_adet == 0:
            messagebox.showwarning("Varlık Yok", f"Henüz hiç {secilen_tur} birikiminiz yok!")
            return
            
        guncel_fiyat = YATIRIM_FIYATLARI[secilen_tur]["2026"]
        
        lbl_tahmin_sonuc.config(text="hesaplıyor...", fg="blue")
        root.update()

        yapay_zeka_komutu = (
            f"Şu anki yıl 2026. Elimde şu an {toplam_adet} adet/gram {secilen_tur} var. "
            f"Bu varlığın şu anki (2026) birim fiyatı {guncel_fiyat} TL. "
            f"Senden {hedef_yil} yılı için bir gelecek tahmini istiyorum. "
            f"O yıldaki tahmini birim fiyat ne olur ve benim toplam varlığımın değeri kaç TL'ye ulaşır?"
        )
        
        yapay_zeka_cevabi = beyin.soru_sor(yapay_zeka_komutu)
        
        lbl_tahmin_sonuc.config(text=yapay_zeka_cevabi, fg="#9C27B0")
        
    except ValueError:
        messagebox.showerror("Hata", "Lütfen geçerli bir yıl girin!")


def arayuzu_guncelle():
    veriler = verileri_yukle()

    islemler = veriler["islemler"]
    toplam_gelir = sum(i["miktar"] for i in islemler if i["tur"] == "gelir")
    toplam_gider = sum(i["miktar"] for i in islemler if i["tur"] == "gider")
    net_bakiye = toplam_gelir - toplam_gider

    lbl_gelir.config(text=f"Toplam Gelir: {toplam_gelir:.2f} TL")
    lbl_gider.config(text=f"Toplam Gider: {toplam_gider:.2f} TL")
    lbl_bakiye.config(text=f"Net Bakiye: {net_bakiye:.2f} TL", fg="green" if net_bakiye >= 0 else "red")

    for row in tablo.get_children():
        tablo.delete(row)
    for i in reversed(islemler):
        isaret = "+ Gelir" if i["tur"] == "gelir" else "- Gider"
        tablo.insert("", tk.END, values=(i["tarih"], isaret, i["kategori"], f"{i['miktar']:.2f} TL", i["aciklama"]))

    yatirimlar = veriler["yatirimlar"]
    
    toplam_maliyet = sum(y["maliyet"] for y in yatirimlar)
    guncel_deger = 0
    for y in yatirimlar:
        fiyat_guncel = YATIRIM_FIYATLARI.get(y["tur"], {"2026": 0.0})["2026"]
        guncel_deger += y["adet"] * fiyat_guncel
        
    kar_zarar = guncel_deger - toplam_maliyet

    lbl_yatirim_maliyet.config(text=f" Toplam Maliyet: {toplam_maliyet:.2f} TL")
    lbl_yatirim_guncel.config(text=f" Güncel Değer (2026): {guncel_deger:.2f} TL")
    lbl_yatirim_karzarar.config(text=f" Toplam Kâr/Zarar: {kar_zarar:.2f} TL", fg="green" if kar_zarar >= 0 else "red")

    for row in tablo_yatirim.get_children():
        tablo_yatirim.delete(row)
    for y in reversed(yatirimlar):
        tablo_yatirim.insert("", tk.END, values=(y["tarih"], y["tur"], f"{y['adet']:.2f}", f"{y['alis_fiyati']:.2f} TL", f"{y['maliyet']:.2f} TL"))


root = tk.Tk()
root.title("Gelişmiş Finans & Portföy Takip Sistemi")
root.geometry("800x700")

notebook = ttk.Notebook(root)
notebook.pack(fill="both", expand=True)

tab1 = tk.Frame(notebook, bg="#f0f0f0")
tab2 = tk.Frame(notebook, bg="#f0f0f0")

notebook.add(tab1, text=" Bütçe Takibi ")
notebook.add(tab2, text=" Yatırım Portföyü & Tahmin ")

frame_giris = tk.LabelFrame(tab1, text=" Yeni İşlem Ekle ", bg="#f0f0f0", font=("Arial", 10, "bold"))
frame_giris.pack(padx=15, pady=10, fill="x")

tk.Label(frame_giris, text="Miktar (TL):", bg="#f0f0f0").grid(row=0, column=0, padx=5, pady=5, sticky="e")
entry_miktar = tk.Entry(frame_giris)
entry_miktar.grid(row=0, column=1, padx=5, pady=5)

tk.Label(frame_giris, text="Kategori:", bg="#f0f0f0").grid(row=0, column=2, padx=5, pady=5, sticky="e")
entry_kategori = tk.Entry(frame_giris)
entry_kategori.grid(row=0, column=3, padx=5, pady=5)

tk.Label(frame_giris, text="Açıklama:", bg="#f0f0f0").grid(row=1, column=0, padx=5, pady=5, sticky="e")
entry_aciklama = tk.Entry(frame_giris)
entry_aciklama.grid(row=1, column=1, padx=5, pady=5)

tk.Label(frame_giris, text="Tarih:", bg="#f0f0f0").grid(row=1, column=2, padx=5, pady=5, sticky="e")
entry_tarih = tk.Entry(frame_giris)
entry_tarih.grid(row=1, column=3, padx=5, pady=5)
entry_tarih.insert(0, "24-05-2026")

btn_gelir = tk.Button(frame_giris, text="+ Gelir Ekle", bg="#4CAF50", fg="white", command=lambda: islem_ekle_gui("gelir"))
btn_gelir.grid(row=2, column=1, padx=5, pady=10, sticky="we")
btn_gider = tk.Button(frame_giris, text="- Gider Ekle", bg="#f44336", fg="white", command=lambda: islem_ekle_gui("gider"))
btn_gider.grid(row=2, column=3, padx=5, pady=10, sticky="we")

frame_ozet = tk.LabelFrame(tab1, text=" Durum Özeti ", bg="#f0f0f0", font=("Arial", 10, "bold"))
frame_ozet.pack(padx=15, pady=5, fill="x")
lbl_gelir = tk.Label(frame_ozet, text="", fg="green", font=("Arial", 10))
lbl_gelir.pack(side="left", expand=True)
lbl_gider = tk.Label(frame_ozet, text="", fg="red", font=("Arial", 10))
lbl_gider.pack(side="left", expand=True)
lbl_bakiye = tk.Label(frame_ozet, text="", font=("Arial", 10, "bold"))
lbl_bakiye.pack(side="left", expand=True)

frame_liste = tk.LabelFrame(tab1, text=" İşlem Geçmişi ", bg="#f0f0f0", font=("Arial", 10, "bold"))
frame_liste.pack(padx=15, pady=10, fill="both", expand=True)
sutunlar = ("tarih", "tur", "kategori", "miktar", "aciklama")
tablo = ttk.Treeview(frame_liste, columns=sutunlar, show="headings")
for s in sutunlar: tablo.heading(s, text=s.capitalize())
tablo.pack(side="left", fill="both", expand=True)

frame_yatirim_giris = tk.LabelFrame(tab2, text=" Yatırım Alım Kaydı ", bg="#f0f0f0", font=("Arial", 10, "bold"))
frame_yatirim_giris.pack(padx=15, pady=10, fill="x")

tk.Label(frame_yatirim_giris, text="Varlık Türü:", bg="#f0f0f0").grid(row=0, column=0, padx=5, pady=5)
combo_yatirim_tur = ttk.Combobox(frame_yatirim_giris, values=["Altın", "Dolar", "Euro", "Borsa (Hisse)"], state="readonly")
combo_yatirim_tur.grid(row=0, column=1, padx=5, pady=5)
combo_yatirim_tur.current(0)

tk.Label(frame_yatirim_giris, text="Miktar/Adet:", bg="#f0f0f0").grid(row=0, column=2, padx=5, pady=5)
entry_yatirim_adet = tk.Entry(frame_yatirim_giris)
entry_yatirim_adet.grid(row=0, column=3, padx=5, pady=5)

tk.Label(frame_yatirim_giris, text="Alış Tarihi:", bg="#f0f0f0").grid(row=1, column=0, padx=5, pady=5)
entry_yatirim_tarih = tk.Entry(frame_yatirim_giris)
entry_yatirim_tarih.grid(row=1, column=1, padx=5, pady=5)
entry_yatirim_tarih.insert(0, "24-05-2026")

btn_yatirim_ekle = tk.Button(frame_yatirim_giris, text="Varlığı Portföye Ekle", bg="#FF9800", fg="white", command=yatirim_ekle)
btn_yatirim_ekle.grid(row=1, column=2, columnspan=2, padx=5, pady=5, sticky="we")

frame_yatirim_durum = tk.LabelFrame(tab2, text=" Toplam Portföy Durumu (Anlık) ", bg="#f0f0f0", font=("Arial", 10, "bold"))
frame_yatirim_durum.pack(padx=15, pady=5, fill="x")

lbl_yatirim_maliyet = tk.Label(frame_yatirim_durum, text="", font=("Arial", 10))
lbl_yatirim_maliyet.pack(side="left", expand=True, pady=5)
lbl_yatirim_guncel = tk.Label(frame_yatirim_durum, text="", font=("Arial", 10, "bold"))
lbl_yatirim_guncel.pack(side="left", expand=True, pady=5)
lbl_yatirim_karzarar = tk.Label(frame_yatirim_durum, text="", font=("Arial", 10, "bold"))
lbl_yatirim_karzarar.pack(side="left", expand=True, pady=5)

frame_tahmin = tk.LabelFrame(tab2, text=" Yapay Zeka Tahmin Motoru ", bg="#eef2f7", font=("Arial", 10, "bold"))
frame_tahmin.pack(padx=15, pady=10, fill="x")

tk.Label(frame_tahmin, text="Tür:", bg="#eef2f7").pack(side="left", padx=5, pady=5)
combo_tahmin_tur = ttk.Combobox(frame_tahmin, values=["Altın", "Dolar", "Euro", "Borsa (Hisse)"], state="readonly", width=12)
combo_tahmin_tur.pack(side="left", padx=5, pady=5)
combo_tahmin_tur.current(0)

tk.Label(frame_tahmin, text="Yıl:", bg="#eef2f7").pack(side="left", padx=5, pady=5)
entry_tahmin_yil = tk.Entry(frame_tahmin, width=8)
entry_tahmin_yil.pack(side="left", padx=5, pady=5)

btn_tahmin_yap = tk.Button(frame_tahmin, text=" Sor", bg="#9C27B0", fg="white", command=tahmin_hesapla)
btn_tahmin_yap.pack(side="left", padx=5, pady=5)

lbl_tahmin_sonuc = tk.Label(frame_tahmin, text="Varlık seçip Jarvis'e Sor butonuna basın.", bg="#eef2f7", font=("Arial", 10, "italic"), wraplength=450, justify="left")
lbl_tahmin_sonuc.pack(side="right", padx=10, pady=5, fill="both", expand=True)

frame_yatirim_tablo = tk.LabelFrame(tab2, text=" Portföydeki Varlıkların Listesi ", bg="#f0f0f0", font=("Arial", 10, "bold"))
frame_yatirim_tablo.pack(padx=15, pady=10, fill="both", expand=True)

sutunlar_yatirim = ("tarih", "tur", "adet", "alis_fiyati", "toplam_maliyet")
tablo_yatirim = ttk.Treeview(frame_yatirim_tablo, columns=sutunlar_yatirim, show="headings", height=5)
tablo_yatirim.heading("tarih", text="Alış Tarihi")
tablo_yatirim.heading("tur", text="Varlık Türü")
tablo_yatirim.heading("adet", text="Miktar / Adet")
tablo_yatirim.heading("alis_fiyati", text="O Günkü Birim Fiyatı")
tablo_yatirim.heading("toplam_maliyet", text="Maliyet (TL)")
tablo_yatirim.pack(fill="both", expand=True)

arayuzu_guncelle()
root.mainloop()