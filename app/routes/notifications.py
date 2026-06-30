from bson import ObjectId
from flask import Blueprint, jsonify, redirect, render_template, url_for
from flask_login import current_user, login_required

from app import db
from app.services.notifications import okunmamis_sayisi
from app.utils import oid

notifications_bp = Blueprint("notifications", __name__, url_prefix="/bildirimler")


@notifications_bp.route("/")
@login_required
def liste():
    bildirimler = list(
        db.notifications.find({"kullanici_id": ObjectId(current_user.id)})
        .sort("olusturma", -1)
        .limit(50)
    )
    return render_template("notifications/liste.html", bildirimler=bildirimler)


@notifications_bp.route("/<notif_id>/okundu", methods=["POST"])
@login_required
def okundu(notif_id):
    db.notifications.update_one(
        {"_id": oid(notif_id), "kullanici_id": ObjectId(current_user.id)},
        {"$set": {"okundu": True}},
    )
    n = db.notifications.find_one({"_id": oid(notif_id)})
    if n and n.get("link"):
        return redirect(n["link"])
    return redirect(url_for("notifications.liste"))


@notifications_bp.route("/api/sayi")
@login_required
def api_sayi():
    return jsonify({"sayi": okunmamis_sayisi(current_user.id)})


@notifications_bp.route("/tumunu-okundu", methods=["POST"])
@login_required
def tumunu_okundu():
    db.notifications.update_many(
        {"kullanici_id": ObjectId(current_user.id)}, {"$set": {"okundu": True}}
    )
    return redirect(url_for("notifications.liste"))
