from datetime import datetime

from bson import ObjectId

from app import db

ROZET_TANIMLARI = [
    {"kod": "ilk_etkinlik", "ad": "İlk Adım", "aciklama": "İlk etkinliğe katılım", "esik": 1},
    {"kod": "5_etkinlik", "ad": "5 Etkinlik Katılım Rozeti", "aciklama": "5 etkinliğe katıldı", "esik": 5},
    {"kod": "aktif_uye", "ad": "Aktif Üye", "aciklama": "10 etkinliğe katıldı", "esik": 10},
    {"kod": "organizator", "ad": "Organizatör", "aciklama": "3 görev tamamladı", "esik": 3, "tur": "gorev"},
]

PUAN_ETKINLIK = 10
PUAN_GOREV = 15


def uyelik_getir(kullanici_id, kulup_id):
    return db.club_memberships.find_one(
        {"kullanici_id": ObjectId(kullanici_id), "kulup_id": ObjectId(kulup_id), "durum": "aktif"}
    )


def puan_ekle(kullanici_id, kulup_id, miktar, sebep="etkinlik"):
    db.club_memberships.update_one(
        {"kullanici_id": ObjectId(kullanici_id), "kulup_id": ObjectId(kulup_id), "durum": "aktif"},
        {"$inc": {"puan": miktar}, "$set": {"son_puan": datetime.utcnow(), "son_sebep": sebep}},
    )
    rozet_kontrol(kullanici_id, kulup_id)


def rozet_kontrol(kullanici_id, kulup_id):
    m = uyelik_getir(kullanici_id, kulup_id)
    if not m:
        return
    kid, cid = ObjectId(kullanici_id), ObjectId(kulup_id)
    etkinlik_say = db.event_participations.count_documents(
        {"kullanici_id": kid, "durum": "katildi", "kulup_id": cid}
    )
    gorev_say = db.tasks.count_documents(
        {"atanan_id": kid, "kulup_id": cid, "durum": "tamamlandi"}
    )
    rozetler = set(m.get("rozetler", []))
    for r in ROZET_TANIMLARI:
        if r["kod"] in rozetler:
            continue
        if r.get("tur") == "gorev":
            if gorev_say >= r["esik"]:
                rozetler.add(r["kod"])
        elif etkinlik_say >= r["esik"]:
            rozetler.add(r["kod"])
    db.club_memberships.update_one({"_id": m["_id"]}, {"$set": {"rozetler": list(rozetler)}})


def rozet_adlari(kodlar):
    return [r for r in ROZET_TANIMLARI if r["kod"] in (kodlar or [])]
