from bson import ObjectId

from app import db


def kulup_istatistik(kulup_id):
    kid = ObjectId(kulup_id) if isinstance(kulup_id, str) else kulup_id
    return {
        "uye_sayisi": db.club_memberships.count_documents({"kulup_id": kid, "durum": "aktif"}),
        "etkinlik_sayisi": db.events.count_documents({"kulup_id": kid}),
    }


def kulup_kart_verisi(kulup):
    stats = kulup_istatistik(kulup["_id"])
    kulup["uye_sayisi"] = stats["uye_sayisi"]
    kulup["etkinlik_sayisi"] = stats["etkinlik_sayisi"]
    return kulup


def yonetim_kadrosu(kulup_id):
    kid = ObjectId(kulup_id) if isinstance(kulup_id, str) else kulup_id
    uyeler = list(
        db.club_memberships.find(
            {"kulup_id": kid, "durum": "aktif", "rol": {"$in": ["baskan", "yonetici", "moderator"]}}
        )
    )
    for u in uyeler:
        u["kullanici"] = db.users.find_one({"_id": u["kullanici_id"]})
    return uyeler
