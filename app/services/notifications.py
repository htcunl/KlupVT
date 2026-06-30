from datetime import datetime

from bson import ObjectId

from app import db


def bildirim_gonder(kullanici_id, baslik, mesaj, tur="genel", link=None):
    db.notifications.insert_one(
        {
            "kullanici_id": ObjectId(kullanici_id),
            "baslik": baslik,
            "mesaj": mesaj,
            "tur": tur,
            "link": link or "",
            "okundu": False,
            "olusturma": datetime.utcnow(),
        }
    )


def okunmamis_sayisi(kullanici_id):
    return db.notifications.count_documents(
        {"kullanici_id": ObjectId(kullanici_id), "okundu": False}
    )
