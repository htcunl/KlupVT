from datetime import datetime

from bson import ObjectId
from flask import Blueprint, flash, redirect, request, url_for
from flask_login import current_user, login_required

from app import db
from app.permissions import club_rol, is_super_admin
from app.utils import oid

comments_bp = Blueprint("comments", __name__)


@comments_bp.route("/etkinlikler/<event_id>/yorum", methods=["POST"])
@login_required
def ekle(event_id):
    etkinlik = db.events.find_one({"_id": oid(event_id)})
    if not etkinlik:
        flash("Etkinlik bulunamadı.", "danger")
        return redirect(url_for("events.liste"))
    puan = int(request.form.get("puan", 5))
    puan = max(1, min(5, puan))
    db.comments.insert_one(
        {
            "etkinlik_id": etkinlik["_id"],
            "kulup_id": etkinlik.get("kulup_id"),
            "kullanici_id": ObjectId(current_user.id),
            "yorum": request.form.get("yorum", "").strip(),
            "puan": puan,
            "olusturma": datetime.utcnow(),
        }
    )
    flash("Yorumunuz eklendi.", "success")
    return redirect(url_for("events.detay", event_id=event_id))


@comments_bp.route("/yorumlar/<comment_id>/sil", methods=["POST"])
@login_required
def sil(comment_id):
    yorum = db.comments.find_one({"_id": oid(comment_id)})
    if not yorum:
        flash("Yorum bulunamadı.", "danger")
        return redirect(url_for("events.liste"))
    kulup_id = yorum.get("kulup_id")
    yetkili = (
        is_super_admin()
        or str(yorum.get("kullanici_id")) == current_user.id
        or club_rol(current_user, kulup_id, "baskan", "yonetici", "moderator")
    )
    if not yetkili:
        flash("Yetkisiz.", "danger")
        return redirect(url_for("events.detay", event_id=yorum["etkinlik_id"]))
    db.comments.delete_one({"_id": yorum["_id"]})
    flash("Yorum silindi.", "info")
    return redirect(url_for("events.detay", event_id=yorum["etkinlik_id"]))
