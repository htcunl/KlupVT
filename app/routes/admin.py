from calendar import monthrange
from datetime import datetime, timedelta

from bson import ObjectId
from flask import Blueprint, jsonify, render_template
from flask_login import login_required

from app import db
from app.permissions import is_super_admin, rol_gerekli_global
from app.utils import oid

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/")
@login_required
def panel():
    if not is_super_admin() and not _yonetici_mi():
        from flask import abort
        abort(403)
    simdi = datetime.utcnow()
    aylar = []
    etkinlik_aylik = []
    for i in range(5, -1, -1):
        ay_bas = simdi.replace(day=1) - timedelta(days=i * 28)
        ay_bas = ay_bas.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        son_gun = monthrange(ay_bas.year, ay_bas.month)[1]
        ay_bit = ay_bas.replace(day=son_gun, hour=23, minute=59, second=59)
        aylar.append(ay_bas.strftime("%b %Y"))
        say = db.events.count_documents({"tarih": {"$gte": ay_bas, "$lte": ay_bit}})
        etkinlik_aylik.append(say)
    kulup_aktivite = []
    for k in db.clubs.find({"aktif": True}):
        uye = db.club_memberships.count_documents({"kulup_id": k["_id"], "durum": "aktif"})
        etk = db.events.count_documents({"kulup_id": k["_id"]})
        kulup_aktivite.append({"ad": k["ad"], "uye": uye, "etkinlik": etk, "skor": uye + etk * 2})
    kulup_aktivite.sort(key=lambda x: x["skor"], reverse=True)
    istatistik = {
        "kulup": db.clubs.count_documents({"aktif": True}),
        "uye": db.club_memberships.count_documents({"durum": "aktif"}),
        "kullanici": db.users.count_documents({"aktif": True}),
        "etkinlik": db.events.count_documents({}),
        "bekleyen_basvuru": db.applications.count_documents({"durum": "beklemede"}),
        "okunmamis": db.feedback.count_documents({"okundu": False}),
    }
    return render_template(
        "admin/panel.html",
        istatistik=istatistik,
        aylar=aylar,
        etkinlik_aylik=etkinlik_aylik,
        en_aktif=kulup_aktivite[:5],
    )


def _yonetici_mi():
    from flask_login import current_user
    return bool(
        db.club_memberships.find_one(
            {
                "kullanici_id": ObjectId(current_user.id),
                "rol": {"$in": ["baskan", "yonetici"]},
                "durum": "aktif",
            }
        )
    )


@admin_bp.route("/uyeler")
@login_required
@rol_gerekli_global("super_admin")
def uyeler():
    kullanicilar = list(db.users.find().sort("olusturma", -1))
    return render_template("admin/uyeler.html", kullanicilar=kullanicilar)


@admin_bp.route("/uyeler/<user_id>/rol", methods=["POST"])
@login_required
@rol_gerekli_global("super_admin")
def rol_guncelle(user_id):
    from flask import flash, redirect, request, url_for

    rol = request.form.get("rol")
    if rol in ("super_admin", "uye"):
        db.users.update_one({"_id": oid(user_id)}, {"$set": {"rol": rol}})
        flash("Global rol güncellendi.", "success")
    return redirect(url_for("admin.uyeler"))
