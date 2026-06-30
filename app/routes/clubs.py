from datetime import datetime

from bson import ObjectId
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.permissions import club_rol, is_super_admin, kulup_yonetimi
from app.services.clubs import kulup_kart_verisi, yonetim_kadrosu
from app.services.gamification import rozet_adlari
from app.services.notifications import bildirim_gonder
from app.utils import oid

clubs_bp = Blueprint("clubs", __name__, url_prefix="/kulupler")


@clubs_bp.route("/")
def kesfet():
    kulupler = [kulup_kart_verisi(k) for k in db.clubs.find({"aktif": True}).sort("ad", 1)]
    kategori = request.args.get("kategori")
    if kategori:
        kulupler = [k for k in kulupler if k.get("kategori") == kategori]
    kategoriler = db.clubs.distinct("kategori", {"aktif": True})
    return render_template(
        "clubs/kesfet.html", kulupler=kulupler, kategoriler=kategoriler, secili=kategori
    )


@clubs_bp.route("/<slug>")
def profil(slug):
    kulup = db.clubs.find_one({"slug": slug, "aktif": True})
    if not kulup:
        flash("Kulüp bulunamadı.", "danger")
        return redirect(url_for("main.anasayfa"))
    kid = kulup["_id"]
    stats = kulup_kart_verisi(kulup)
    simdi = datetime.utcnow()
    yaklasan = list(
        db.events.find({"kulup_id": kid, "tarih": {"$gte": simdi}}).sort("tarih", 1).limit(6)
    )
    gecmis = list(
        db.events.find({"kulup_id": kid, "tarih": {"$lt": simdi}}).sort("tarih", -1).limit(6)
    )
    duyurular = list(db.announcements.find({"kulup_id": kid, "aktif": True}).sort("olusturma", -1).limit(5))
    galeri = list(db.media.find({"kulup_id": kid, "onayli": True}).sort("olusturma", -1).limit(8))
    uyelik = None
    if current_user.is_authenticated:
        uyelik = db.club_memberships.find_one(
            {"kulup_id": kid, "kullanici_id": ObjectId(current_user.id)}
        )
    return render_template(
        "clubs/profil.html",
        kulup=stats,
        yonetim=yonetim_kadrosu(kid),
        yaklasan=yaklasan,
        gecmis=gecmis,
        duyurular=duyurular,
        galeri=galeri,
        uyelik=uyelik,
        rozetler=rozet_adlari(uyelik.get("rozetler") if uyelik else []),
    )


@clubs_bp.route("/<slug>/katil", methods=["POST"])
@login_required
def katil(slug):
    kulup = db.clubs.find_one({"slug": slug})
    if not kulup:
        flash("Kulüp bulunamadı.", "danger")
        return redirect(url_for("main.anasayfa"))
    mevcut = db.club_memberships.find_one(
        {"kulup_id": kulup["_id"], "kullanici_id": ObjectId(current_user.id)}
    )
    if mevcut and mevcut.get("durum") == "aktif":
        flash("Zaten bu kulübün üyesisiniz.", "info")
        return redirect(url_for("clubs.profil", slug=slug))
    if mevcut and mevcut.get("durum") == "beklemede":
        flash("Başvurunuz değerlendiriliyor.", "warning")
        return redirect(url_for("clubs.profil", slug=slug))
    db.applications.insert_one(
        {
            "kulup_id": kulup["_id"],
            "kullanici_id": ObjectId(current_user.id),
            "ad": current_user.ad,
            "soyad": current_user.soyad,
            "email": current_user.email,
            "bolum": current_user.bolum or request.form.get("bolum", ""),
            "sinif": request.form.get("sinif", ""),
            "motivasyon": request.form.get("motivasyon", "Hızlı katılım başvurusu"),
            "yetenekler": request.form.get("yetenekler", ""),
            "durum": "beklemede",
            "olusturma": datetime.utcnow(),
        }
    )
    flash("Kulübe katılım başvurunuz alındı.", "success")
    return redirect(url_for("clubs.profil", slug=slug))


@clubs_bp.route("/<slug>/basvuru", methods=["GET", "POST"])
def basvuru(slug):
    kulup = db.clubs.find_one({"slug": slug})
    if not kulup:
        return redirect(url_for("main.anasayfa"))
    if request.method == "POST":
        doc = {
            "kulup_id": kulup["_id"],
            "ad": request.form["ad"],
            "soyad": request.form["soyad"],
            "email": request.form["email"].lower(),
            "bolum": request.form["bolum"],
            "sinif": request.form["sinif"],
            "motivasyon": request.form["motivasyon"],
            "yetenekler": request.form.get("yetenekler", ""),
            "durum": "beklemede",
            "olusturma": datetime.utcnow(),
        }
        if current_user.is_authenticated:
            doc["kullanici_id"] = ObjectId(current_user.id)
        db.applications.insert_one(doc)
        if current_user.is_authenticated:
            bildirim_gonder(
                current_user.id,
                "Başvuru alındı",
                f"{kulup['ad']} kulübüne başvurunuz kaydedildi.",
                "basvuru",
                url_for("clubs.profil", slug=slug),
            )
        flash("Başvurunuz alındı.", "success")
        return redirect(url_for("clubs.profil", slug=slug))
    return render_template("clubs/basvuru.html", kulup=kulup)
