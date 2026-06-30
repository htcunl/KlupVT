import io
import secrets
from datetime import datetime

import qrcode
from bson import ObjectId
from flask import Blueprint, abort, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required

from app import db
from app.permissions import club_rol, is_super_admin, kulup_yonetimi
from app.services.gamification import PUAN_ETKINLIK, puan_ekle
from app.services.notifications import bildirim_gonder
from app.utils import oid

events_bp = Blueprint("events", __name__)

ETKINLIK_TURLERI = ("seminer", "workshop", "gezi", "yarisma", "toplanti")


@events_bp.route("/")
def liste():
    filtre = {}
    kulup_id = request.args.get("kulup")
    tur = request.args.get("tur")
    if kulup_id:
        filtre["kulup_id"] = oid(kulup_id)
    if tur in ETKINLIK_TURLERI:
        filtre["tur"] = tur
    etkinlikler = list(db.events.find(filtre).sort("tarih", 1))
    for e in etkinlikler:
        if e.get("kulup_id"):
            e["kulup"] = db.clubs.find_one({"_id": e["kulup_id"]})
    katilimlar = set()
    if current_user.is_authenticated:
        for k in db.event_participations.find({"kullanici_id": ObjectId(current_user.id)}):
            katilimlar.add(str(k["etkinlik_id"]))
    kulupler = list(db.clubs.find({"aktif": True}, {"ad": 1}))
    return render_template(
        "events/liste.html",
        etkinlikler=etkinlikler,
        katilimlar=katilimlar,
        kulupler=kulupler,
        turler=ETKINLIK_TURLERI,
    )


@events_bp.route("/<event_id>")
def detay(event_id):
    etkinlik = db.events.find_one({"_id": oid(event_id)})
    if not etkinlik:
        flash("Etkinlik bulunamadı.", "danger")
        return redirect(url_for("events.liste"))
    kulup = db.clubs.find_one({"_id": etkinlik.get("kulup_id")}) if etkinlik.get("kulup_id") else None
    katilim = None
    if current_user.is_authenticated:
        katilim = db.event_participations.find_one(
            {"etkinlik_id": etkinlik["_id"], "kullanici_id": ObjectId(current_user.id)}
        )
    yorumlar = list(db.comments.find({"etkinlik_id": etkinlik["_id"]}).sort("olusturma", -1))
    for y in yorumlar:
        y["kullanici"] = db.users.find_one({"_id": y["kullanici_id"]})
    ort_puan = 0
    if yorumlar:
        ort_puan = round(sum(y.get("puan", 0) for y in yorumlar) / len(yorumlar), 1)
    katilimci_say = db.event_participations.count_documents({"etkinlik_id": etkinlik["_id"]})
    yonetici = False
    if current_user.is_authenticated and etkinlik.get("kulup_id"):
        yonetici = kulup_yonetimi(current_user, etkinlik["kulup_id"]) or is_super_admin()
    return render_template(
        "events/detay.html",
        etkinlik=etkinlik,
        kulup=kulup,
        katilim=katilim,
        yorumlar=yorumlar,
        ort_puan=ort_puan,
        katilimci_say=katilimci_say,
        yonetici=yonetici,
    )


@events_bp.route("/olustur", methods=["GET", "POST"])
@login_required
def olustur():
    kulupler = list(db.clubs.find({"aktif": True}))
    if request.method == "POST":
        kulup_id = oid(request.form["kulup_id"])
        if not kulup_yonetimi(current_user, kulup_id) and not is_super_admin():
            flash("Bu kulüpte etkinlik oluşturamazsınız.", "danger")
            return redirect(url_for("events.olustur"))
        tarih = datetime.fromisoformat(request.form["tarih"])
        doc = {
            "baslik": request.form["baslik"],
            "aciklama": request.form["aciklama"],
            "tur": request.form.get("tur", "toplanti"),
            "tarih": tarih,
            "saat": request.form.get("saat", tarih.strftime("%H:%M")),
            "konum": request.form["konum"],
            "kapasite": int(request.form.get("kapasite") or 0),
            "katilimci_sayisi": 0,
            "durum": "planlandi",
            "kulup_id": kulup_id,
            "olusturan_id": ObjectId(current_user.id),
            "qr_token": secrets.token_urlsafe(16),
            "olusturma": datetime.utcnow(),
        }
        res = db.events.insert_one(doc)
        uyeler = db.club_memberships.find({"kulup_id": kulup_id, "durum": "aktif"})
        kulup = db.clubs.find_one({"_id": kulup_id})
        for u in uyeler:
            bildirim_gonder(
                str(u["kullanici_id"]),
                "Yeni etkinlik",
                f"{kulup['ad']}: {doc['baslik']}",
                "etkinlik",
                url_for("events.detay", event_id=res.inserted_id),
            )
        flash("Etkinlik oluşturuldu.", "success")
        return redirect(url_for("events.liste"))
    return render_template("events/form.html", kulupler=kulupler, turler=ETKINLIK_TURLERI)


@events_bp.route("/<event_id>/katil", methods=["POST"])
@login_required
def katil(event_id):
    etkinlik = db.events.find_one({"_id": oid(event_id)})
    if not etkinlik:
        flash("Etkinlik bulunamadı.", "danger")
        return redirect(url_for("events.liste"))
    kapasite = etkinlik.get("kapasite", 0)
    if kapasite and etkinlik.get("katilimci_sayisi", 0) >= kapasite:
        flash("Kontenjan dolu.", "warning")
        return redirect(url_for("events.detay", event_id=event_id))
    mevcut = db.event_participations.find_one(
        {"etkinlik_id": etkinlik["_id"], "kullanici_id": ObjectId(current_user.id)}
    )
    if mevcut:
        flash("Zaten kayıtlısınız.", "info")
    else:
        db.event_participations.insert_one(
            {
                "etkinlik_id": etkinlik["_id"],
                "kulup_id": etkinlik.get("kulup_id"),
                "kullanici_id": ObjectId(current_user.id),
                "durum": "kayitli",
                "qr_giris": False,
                "olusturma": datetime.utcnow(),
            }
        )
        db.events.update_one({"_id": etkinlik["_id"]}, {"$inc": {"katilimci_sayisi": 1}})
        if etkinlik.get("kulup_id"):
            puan_ekle(current_user.id, str(etkinlik["kulup_id"]), PUAN_ETKINLIK)
        flash("Etkinliğe kaydoldunuz.", "success")
    return redirect(url_for("events.detay", event_id=event_id))


@events_bp.route("/<event_id>/katilim-iptal", methods=["POST"])
@login_required
def katilim_iptal(event_id):
    etkinlik_id = oid(event_id)
    result = db.event_participations.delete_one(
        {"etkinlik_id": etkinlik_id, "kullanici_id": ObjectId(current_user.id)}
    )
    if result.deleted_count:
        db.events.update_one({"_id": etkinlik_id}, {"$inc": {"katilimci_sayisi": -1}})
        flash("Kayıt iptal edildi.", "info")
    return redirect(url_for("events.detay", event_id=event_id))


@events_bp.route("/<event_id>/qr")
def qr_gorsel(event_id):
    etkinlik = db.events.find_one({"_id": oid(event_id)})
    if not etkinlik:
        return "Yok", 404
    token = etkinlik.get("qr_token", "")
    url = request.url_root.rstrip("/") + url_for("events.qr_checkin", event_id=event_id, token=token)
    img = qrcode.make(url)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return send_file(buf, mimetype="image/png")


@events_bp.route("/<event_id>/checkin/<token>", methods=["GET", "POST"])
@login_required
def qr_checkin(event_id, token):
    etkinlik = db.events.find_one({"_id": oid(event_id), "qr_token": token})
    if not etkinlik:
        flash("Geçersiz QR.", "danger")
        return redirect(url_for("events.liste"))
    if not kulup_yonetimi(current_user, etkinlik.get("kulup_id")) and not is_super_admin():
        flash("QR giriş yetkisi yok.", "danger")
        return redirect(url_for("events.detay", event_id=event_id))
    if request.method == "POST":
        uid = oid(request.form.get("kullanici_id"))
        db.event_participations.update_one(
            {"etkinlik_id": etkinlik["_id"], "kullanici_id": uid},
            {"$set": {"durum": "katildi", "qr_giris": True, "katilim_tarihi": datetime.utcnow()}},
        )
        if etkinlik.get("kulup_id"):
            puan_ekle(str(uid), str(etkinlik["kulup_id"]), PUAN_ETKINLIK)
        flash("Giriş kaydedildi.", "success")
    katilimcilar = list(db.event_participations.find({"etkinlik_id": etkinlik["_id"]}))
    for k in katilimcilar:
        k["kullanici"] = db.users.find_one({"_id": k["kullanici_id"]})
    return render_template("events/qr_checkin.html", etkinlik=etkinlik, katilimcilar=katilimcilar)


@events_bp.route("/<event_id>/katilimcilar")
@login_required
def katilimcilar(event_id):
    etkinlik = db.events.find_one({"_id": oid(event_id)})
    if not etkinlik:
        return redirect(url_for("events.liste"))
    if not kulup_yonetimi(current_user, etkinlik.get("kulup_id")) and not is_super_admin():
        abort(403)
    katilimlar = list(db.event_participations.find({"etkinlik_id": etkinlik["_id"]}))
    for k in katilimlar:
        k["kullanici"] = db.users.find_one({"_id": k["kullanici_id"]})
    return render_template("events/katilimcilar.html", etkinlik=etkinlik, katilimlar=katilimlar)


@events_bp.route("/<event_id>/katilim/<part_id>/durum", methods=["POST"])
@login_required
def katilim_durum(event_id, part_id):
    etkinlik = db.events.find_one({"_id": oid(event_id)})
    if not kulup_yonetimi(current_user, etkinlik.get("kulup_id")) and not is_super_admin():
        abort(403)
    durum = request.form.get("durum")
    guncelleme = {"durum": durum}
    if durum == "katildi":
        guncelleme["katilim_tarihi"] = datetime.utcnow()
    db.event_participations.update_one({"_id": oid(part_id)}, {"$set": guncelleme})
    flash("Katılım güncellendi.", "success")
    return redirect(url_for("events.katilimcilar", event_id=event_id))
