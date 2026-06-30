from datetime import datetime

from bson import ObjectId
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.permissions import is_super_admin, kulup_yonetimi
from app.services.notifications import bildirim_gonder
from app.utils import oid

applications_bp = Blueprint("applications", __name__)


@applications_bp.route("/")
def basvuru_redirect():
    return redirect(url_for("clubs.kesfet"))


@applications_bp.route("/liste")
@login_required
def liste():
    filtre = {}
    durum = request.args.get("durum")
    kulup_id = request.args.get("kulup")
    if durum:
        filtre["durum"] = durum
    if kulup_id:
        filtre["kulup_id"] = oid(kulup_id)
    elif not is_super_admin():
        yonetilen = [
            m["kulup_id"]
            for m in db.club_memberships.find(
                {
                    "kullanici_id": ObjectId(current_user.id),
                    "rol": {"$in": ["baskan", "yonetici"]},
                    "durum": "aktif",
                }
            )
        ]
        filtre["kulup_id"] = {"$in": yonetilen}
    basvurular = list(db.applications.find(filtre).sort("olusturma", -1))
    for b in basvurular:
        b["kulup"] = db.clubs.find_one({"_id": b.get("kulup_id")})
    return render_template("applications/liste.html", basvurular=basvurular, durum=durum)


@applications_bp.route("/<app_id>/degerlendir", methods=["POST"])
@login_required
def degerlendir(app_id):
    basvuru = db.applications.find_one({"_id": oid(app_id)})
    if not basvuru:
        flash("Başvuru bulunamadı.", "danger")
        return redirect(url_for("applications.liste"))
    kulup_id = basvuru.get("kulup_id")
    if not kulup_yonetimi(current_user, kulup_id) and not is_super_admin():
        flash("Yetkisiz.", "danger")
        return redirect(url_for("applications.liste"))
    durum = request.form["durum"]
    db.applications.update_one(
        {"_id": basvuru["_id"]},
        {
            "$set": {
                "durum": durum,
                "degerlendirme_notu": request.form.get("not", ""),
                "degerlendiren_id": ObjectId(current_user.id),
            }
        },
    )
    kulup = db.clubs.find_one({"_id": kulup_id})
    kullanici_id = basvuru.get("kullanici_id")
    if durum == "onaylandi" and kullanici_id:
        mevcut = db.club_memberships.find_one(
            {"kulup_id": kulup_id, "kullanici_id": kullanici_id}
        )
        if mevcut:
            db.club_memberships.update_one(
                {"_id": mevcut["_id"]},
                {"$set": {"durum": "aktif", "rol": "uye", "puan": 0, "rozetler": []}},
            )
        else:
            db.club_memberships.insert_one(
                {
                    "kulup_id": kulup_id,
                    "kullanici_id": kullanici_id,
                    "rol": "uye",
                    "durum": "aktif",
                    "puan": 0,
                    "rozetler": [],
                    "olusturma": datetime.utcnow(),
                }
            )
        bildirim_gonder(
            str(kullanici_id),
            "Başvuru kabul edildi",
            f"{kulup['ad']} kulübüne kabul edildiniz!",
            "basvuru",
            url_for("clubs.profil", slug=kulup["slug"]),
        )
    elif kullanici_id:
        bildirim_gonder(
            str(kullanici_id),
            "Başvuru reddedildi",
            f"{kulup['ad']} başvurunuz reddedildi.",
            "basvuru",
        )
    flash(f"Başvuru {durum}.", "success")
    return redirect(url_for("applications.liste"))
