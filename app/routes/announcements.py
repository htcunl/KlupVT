import os
from datetime import datetime

from bson import ObjectId
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from app import db
from app.permissions import club_rol, is_super_admin
from app.services.notifications import bildirim_gonder
from app.utils import oid

announcements_bp = Blueprint("announcements", __name__)


@announcements_bp.route("/")
def liste():
    filtre = {"aktif": True}
    kulup_id = request.args.get("kulup")
    if kulup_id:
        filtre["kulup_id"] = oid(kulup_id)
    duyurular = list(db.announcements.find(filtre).sort("olusturma", -1))
    for d in duyurular:
        d["yayinlayan"] = db.users.find_one({"_id": d.get("yayinlayan_id")})
        if d.get("kulup_id"):
            d["kulup"] = db.clubs.find_one({"_id": d["kulup_id"]})
    return render_template("announcements/liste.html", duyurular=duyurular)


@announcements_bp.route("/olustur", methods=["GET", "POST"])
@login_required
def olustur():
    kulupler = list(db.clubs.find({"aktif": True}))
    if request.method == "POST":
        kulup_id = oid(request.form["kulup_id"])
        if not club_rol(current_user, kulup_id, "baskan", "yonetici") and not is_super_admin():
            flash("Duyuru yayınlama yetkiniz yok.", "danger")
            return redirect(url_for("announcements.olustur"))
        doc = {
            "baslik": request.form["baslik"],
            "icerik": request.form["icerik"],
            "onem": request.form.get("onem", "normal"),
            "kulup_id": kulup_id,
            "yayinlayan_id": ObjectId(current_user.id),
            "aktif": True,
            "olusturma": datetime.utcnow(),
        }
        gorsel = request.files.get("gorsel")
        if gorsel and gorsel.filename:
            ad = secure_filename(f"duyuru_{datetime.utcnow().timestamp()}_{gorsel.filename}")
            gorsel.save(os.path.join(current_app.config["UPLOAD_FOLDER"], ad))
            doc["gorsel"] = ad
        pdf = request.files.get("pdf")
        if pdf and pdf.filename:
            ad = secure_filename(f"duyuru_{datetime.utcnow().timestamp()}.pdf")
            pdf.save(os.path.join(current_app.config["UPLOAD_FOLDER"], ad))
            doc["pdf"] = ad
        db.announcements.insert_one(doc)
        kulup = db.clubs.find_one({"_id": kulup_id})
        for u in db.club_memberships.find({"kulup_id": kulup_id, "durum": "aktif"}):
            bildirim_gonder(
                str(u["kullanici_id"]),
                "Yeni duyuru",
                f"{kulup['ad']}: {doc['baslik']}",
                "duyuru",
                url_for("announcements.liste"),
            )
        flash("Duyuru yayınlandı.", "success")
        return redirect(url_for("announcements.liste"))
    return render_template("announcements/form.html", kulupler=kulupler)


@announcements_bp.route("/<duyuru_id>/sil", methods=["POST"])
@login_required
def sil(duyuru_id):
    duyuru = db.announcements.find_one({"_id": oid(duyuru_id)})
    if not duyuru:
        return redirect(url_for("announcements.liste"))
    if not club_rol(current_user, duyuru.get("kulup_id"), "baskan") and not is_super_admin():
        flash("Sadece kulüp başkanı duyuru silebilir.", "danger")
        return redirect(url_for("announcements.liste"))
    db.announcements.delete_one({"_id": duyuru["_id"]})
    flash("Duyuru silindi.", "info")
    return redirect(url_for("announcements.liste"))
