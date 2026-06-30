"""Örnek kulüpleri oluşturur: python seed_kulupler.py"""

import os
from datetime import datetime, timedelta

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()
client = MongoClient(os.getenv("MONGODB_URI", "mongodb://localhost:27017/"))
db = client[os.getenv("MONGODB_DB", "klupvt")]

KULUPLER = [
    {
        "ad": "Yazılım Kulübü",
        "slug": "yazilim-kulubu",
        "kategori": "Yazılım",
        "logo": "code-slash",
        "renk": "#3b82f6",
        "aciklama": "Yazılım geliştirme, hackathon ve açık kaynak projeler.",
        "hakkinda": "Üniversitemizin en aktif teknoloji topluluğu. Haftalık kodlama buluşmaları düzenleriz.",
    },
    {
        "ad": "Girişimcilik Kulübü",
        "slug": "girisimcilik-kulubu",
        "kategori": "Girişim",
        "logo": "rocket-takeoff",
        "renk": "#10b981",
        "aciklama": "Startup kültürü, pitch yarışmaları ve mentorluk.",
        "hakkinda": "Fikirden ürüne yolculukta öğrencilere rehberlik ediyoruz.",
    },
    {
        "ad": "IEEE Öğrenci Kolu",
        "slug": "ieee",
        "kategori": "Mühendislik",
        "logo": "cpu",
        "renk": "#6366f1",
        "aciklama": "Mühendislik etkinlikleri ve teknik seminerler.",
        "hakkinda": "IEEE standartlarında mühendislik ve teknoloji etkinlikleri.",
    },
    {
        "ad": "Tiyatro Kulübü",
        "slug": "tiyatro-kulubu",
        "kategori": "Sanat",
        "logo": "masks-theater",
        "renk": "#ec4899",
        "aciklama": "Sahne sanatları, oyunlar ve drama atölyeleri.",
        "hakkinda": "Her dönem gösteriler ve improvizasyon workshopları.",
    },
    {
        "ad": "Siber Güvenlik Kulübü",
        "slug": "siber-guvenlik",
        "kategori": "Güvenlik",
        "logo": "shield-lock",
        "renk": "#ef4444",
        "aciklama": "CTF, etik hacking ve güvenlik seminerleri.",
        "hakkinda": "Siber güvenlik farkındalığı ve pratik CTF takımları.",
    },
    {
        "ad": "Yapay Zeka Kulübü",
        "slug": "yapay-zeka",
        "kategori": "AI / Yazılım",
        "logo": "robot",
        "renk": "#8b5cf6",
        "aciklama": "Makine öğrenmesi, derin öğrenme ve AI projeleri.",
        "hakkinda": "240+ üye hedefiyle kampüsün AI merkezi. Model eğitimi ve proje günleri.",
    },
]

for k in KULUPLER:
    k.setdefault("sosyal", {"instagram": "", "linkedin": "", "twitter": ""})
    k["aktif"] = True
    k["olusturma"] = datetime.utcnow()
    if not db.clubs.find_one({"slug": k["slug"]}):
        db.clubs.insert_one(k)
        print("Kulüp eklendi:", k["ad"])

# Örnek etkinlikler
for kulup in db.clubs.find():
    if db.events.count_documents({"kulup_id": kulup["_id"]}) > 0:
        continue
    simdi = datetime.utcnow()
    ornekler = [
        ("Hackathon Başvuruları Açıldı", "yarisma", 7),
        ("Python Workshop", "workshop", 14),
        ("Kulüp Tanıtım Semineri", "seminer", 3),
    ]
    for baslik, tur, gun in ornekler:
        db.events.insert_one(
            {
                "baslik": baslik,
                "aciklama": f"{kulup['ad']} tarafından düzenlenen {tur} etkinliği.",
                "tur": tur,
                "tarih": simdi + timedelta(days=gun),
                "saat": "14:00",
                "konum": "Kampüs Konferans Salonu",
                "kapasite": 50,
                "katilimci_sayisi": 0,
                "durum": "planlandi",
                "kulup_id": kulup["_id"],
                "qr_token": f"qr-{kulup['slug']}-{gun}",
                "olusturma": simdi,
            }
        )
    print("Etkinlikler eklendi:", kulup["ad"])

print("Seed tamamlandı.")
