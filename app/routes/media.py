import os
from datetime import datetime

from bson import ObjectId
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from app import db
from app.utils import oid, rol_gerekli

media_bp = Blueprint("media", __name__)

IZINLI = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".mp4", ".webm", ".mov"}


@media_bp.route("/")
def liste():
    tur = request.args.get("tur")
    filtre = {"onayli": True}
    if tur in ("foto", "video"):
        filtre["tur"] = tur
    medya_listesi = list(db.media.find(filtre).sort("olusturma", -1))
    return render_template("media/liste.html", medya_listesi=medya_listesi, tur=tur)


@media_bp.route("/yukle", methods=["GET", "POST"])
@login_required
def yukle():
    if request.method == "POST":
        dosya = request.files.get("dosya")
        if not dosya or not dosya.filename:
            flash("Dosya seçin.", "danger")
            return redirect(url_for("media.yukle"))
        ext = os.path.splitext(dosya.filename)[1].lower()
        if ext not in IZINLI:
            flash("Desteklenmeyen dosya türü.", "danger")
            return redirect(url_for("media.yukle"))
        ad = secure_filename(f"{datetime.utcnow().timestamp()}{ext}")
        yol = os.path.join(current_app.config["UPLOAD_FOLDER"], ad)
        dosya.save(yol)
        tur = "video" if ext in (".mp4", ".webm", ".mov") else "foto"
        onayli = current_user.rol in ("admin", "yonetici")
        db.media.insert_one(
            {
                "baslik": request.form.get("baslik") or dosya.filename,
                "aciklama": request.form.get("aciklama", ""),
                "tur": tur,
                "dosya": ad,
                "yukleyen_id": ObjectId(current_user.id),
                "onayli": onayli,
                "olusturma": datetime.utcnow(),
            }
        )
        flash("Dosya yüklendi." + ("" if onayli else " Yönetici onayı bekleniyor."), "success")
        return redirect(url_for("media.liste"))
    return render_template("media/yukle.html")


@media_bp.route("/bekleyen")
@login_required
@rol_gerekli("admin", "yonetici")
def bekleyen():
    medya_listesi = list(db.media.find({"onayli": False}).sort("olusturma", -1))
    for m in medya_listesi:
        m["yukleyen"] = db.users.find_one({"_id": m.get("yukleyen_id")})
    return render_template("media/bekleyen.html", medya_listesi=medya_listesi)


@media_bp.route("/<media_id>/onay", methods=["POST"])
@login_required
@rol_gerekli("admin", "yonetici")
def onay(media_id):
    db.media.update_one({"_id": oid(media_id)}, {"$set": {"onayli": True}})
    flash("Medya onaylandı.", "success")
    return redirect(url_for("media.bekleyen"))
