from datetime import datetime

from bson import ObjectId
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.permissions import is_super_admin, kulup_yonetimi
from app.services.gamification import PUAN_GOREV, puan_ekle, rozet_kontrol
from app.utils import oid

tasks_bp = Blueprint("tasks", __name__)


@tasks_bp.route("/")
@login_required
def liste():
    if is_super_admin():
        gorevler = list(db.tasks.find().sort("son_tarih", 1))
    else:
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
        gorevler = list(
            db.tasks.find(
                {
                    "$or": [
                        {"atanan_id": ObjectId(current_user.id)},
                        {"kulup_id": {"$in": yonetilen}},
                    ]
                }
            ).sort("son_tarih", 1)
        )
    for g in gorevler:
        g["atanan"] = db.users.find_one({"_id": g.get("atanan_id")})
        g["kulup"] = db.clubs.find_one({"_id": g.get("kulup_id")})
    kulupler = list(db.clubs.find({"aktif": True}))
    uyeler = list(db.club_memberships.find({"durum": "aktif"}))
    for u in uyeler:
        u["kullanici"] = db.users.find_one({"_id": u["kullanici_id"]})
    yonetici = is_super_admin() or bool(
        db.club_memberships.find_one(
            {
                "kullanici_id": ObjectId(current_user.id),
                "rol": {"$in": ["baskan", "yonetici"]},
                "durum": "aktif",
            }
        )
    )
    return render_template(
        "tasks/liste.html", gorevler=gorevler, uyeler=uyeler, kulupler=kulupler, yonetici=yonetici
    )


@tasks_bp.route("/olustur", methods=["POST"])
@login_required
def olustur():
    kulup_id = oid(request.form["kulup_id"])
    if not kulup_yonetimi(current_user, kulup_id) and not is_super_admin():
        flash("Yetkisiz.", "danger")
        return redirect(url_for("tasks.liste"))
    son_tarih = request.form.get("son_tarih")
    db.tasks.insert_one(
        {
            "baslik": request.form["baslik"],
            "aciklama": request.form.get("aciklama", ""),
            "atanan_id": oid(request.form["atanan_id"]),
            "kulup_id": kulup_id,
            "atayan_id": ObjectId(current_user.id),
            "oncelik": request.form.get("oncelik", "orta"),
            "durum": "beklemede",
            "son_tarih": datetime.fromisoformat(son_tarih) if son_tarih else None,
            "olusturma": datetime.utcnow(),
        }
    )
    flash("Görev atandı.", "success")
    return redirect(url_for("tasks.liste"))


@tasks_bp.route("/<task_id>/durum", methods=["POST"])
@login_required
def durum_guncelle(task_id):
    gorev = db.tasks.find_one({"_id": oid(task_id)})
    if not gorev:
        flash("Görev bulunamadı.", "danger")
        return redirect(url_for("tasks.liste"))
    yonetici = kulup_yonetimi(current_user, gorev.get("kulup_id")) or is_super_admin()
    atanan = str(gorev.get("atanan_id")) == current_user.id
    if not yonetici and not atanan:
        flash("Yetkisiz.", "danger")
        return redirect(url_for("tasks.liste"))
    durum = request.form["durum"]
    db.tasks.update_one({"_id": gorev["_id"]}, {"$set": {"durum": durum}})
    if durum == "tamamlandi" and gorev.get("kulup_id"):
        puan_ekle(str(gorev["atanan_id"]), str(gorev["kulup_id"]), PUAN_GOREV, "gorev")
        rozet_kontrol(str(gorev["atanan_id"]), str(gorev["kulup_id"]))
    flash("Görev güncellendi.", "success")
    return redirect(url_for("tasks.liste"))
