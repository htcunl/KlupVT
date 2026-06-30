from datetime import datetime

from flask import Blueprint, render_template, request
from flask_login import current_user

from app import db
from app.services.clubs import kulup_kart_verisi
from app.services.notifications import okunmamis_sayisi

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def anasayfa():
    kulupler = [kulup_kart_verisi(k) for k in db.clubs.find({"aktif": True}).sort("ad", 1)]
    kategori = request.args.get("kategori")
    if kategori:
        kulupler = [k for k in kulupler if k.get("kategori") == kategori]
    kategoriler = sorted(db.clubs.distinct("kategori", {"aktif": True}))
    bildirim_sayi = 0
    if current_user.is_authenticated:
        bildirim_sayi = okunmamis_sayisi(current_user.id)
    return render_template(
        "main/anasayfa.html",
        kulupler=kulupler,
        kategoriler=kategoriler,
        secili_kategori=kategori,
        bildirim_sayi=bildirim_sayi,
        toplam_kulup=db.clubs.count_documents({"aktif": True}),
        toplam_uye=db.club_memberships.count_documents({"durum": "aktif"}),
    )


@main_bp.context_processor
def inject_globals():
    from flask_login import current_user as cu

    sayi = 0
    if cu.is_authenticated:
        sayi = okunmamis_sayisi(cu.id)
    return {"bildirim_sayi": sayi}
