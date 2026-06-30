"""REST API — JWT tabanlı (mobil/entegrasyon için)."""

from datetime import datetime

from bson import ObjectId
from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity

from app import db
from app.models.user import User
from app.utils import serialize_doc

api_bp = Blueprint("api", __name__)


@api_bp.route("/health")
def health():
    return jsonify({"basarili": True, "mesaj": "KlupVT Python API çalışıyor"})


@api_bp.route("/auth/giris", methods=["POST"])
def api_giris():
    data = request.get_json() or {}
    user = User.get_by_email(data.get("email", ""))
    if not user or not User.check_password(data.get("sifre", ""), user.doc["sifre"]):
        return jsonify({"basarili": False, "mesaj": "Geçersiz kimlik bilgileri"}), 401
    token = create_access_token(identity=user.id)
    return jsonify(
        {
            "basarili": True,
            "token": token,
            "kullanici": {
                "id": user.id,
                "ad": user.ad,
                "soyad": user.soyad,
                "email": user.email,
                "rol": user.rol,
            },
        }
    )


@api_bp.route("/etkinlikler")
def api_etkinlikler():
    etkinlikler = [serialize_doc(e) for e in db.events.find().sort("tarih", 1)]
    return jsonify({"basarili": True, "veri": etkinlikler})


@api_bp.route("/duyurular")
def api_duyurular():
    duyurular = [serialize_doc(d) for d in db.announcements.find({"aktif": True}).sort("olusturma", -1)]
    return jsonify({"basarili": True, "veri": duyurular})


@api_bp.route("/benim-etkinliklerim")
@jwt_required()
def api_benim_etkinliklerim():
    uid = ObjectId(get_jwt_identity())
    katilimlar = []
    for k in db.event_participations.find({"kullanici_id": uid}):
        k["etkinlik"] = db.events.find_one({"_id": k["etkinlik_id"]})
        katilimlar.append(serialize_doc(k))
    return jsonify({"basarili": True, "veri": katilimlar})
