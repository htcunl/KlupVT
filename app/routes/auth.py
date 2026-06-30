from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_user, logout_user

from app.models.user import User

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/giris", methods=["GET", "POST"])
def giris():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        sifre = request.form.get("sifre", "")
        user = User.get_by_email(email)
        if user and User.check_password(sifre, user.doc["sifre"]):
            login_user(user)
            flash("Başarıyla giriş yaptınız.", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("main.anasayfa"))
        flash("E-posta veya şifre hatalı.", "danger")
    return render_template("auth/giris.html")


@auth_bp.route("/kayit", methods=["GET", "POST"])
def kayit():
    if request.method == "POST":
        data = {
            "ad": request.form.get("ad", "").strip(),
            "soyad": request.form.get("soyad", "").strip(),
            "email": request.form.get("email", "").strip(),
            "sifre": request.form.get("sifre", ""),
            "ogrenci_no": request.form.get("ogrenci_no", "").strip(),
            "bolum": request.form.get("bolum", "").strip(),
            "telefon": request.form.get("telefon", "").strip(),
        }
        if User.get_by_email(data["email"]):
            flash("Bu e-posta zaten kayıtlı.", "danger")
        elif len(data["sifre"]) < 6:
            flash("Şifre en az 6 karakter olmalı.", "danger")
        else:
            User.create(data)
            flash("Kayıt başarılı. Giriş yapabilirsiniz.", "success")
            return redirect(url_for("auth.giris"))
    return render_template("auth/kayit.html")


@auth_bp.route("/cikis")
def cikis():
    logout_user()
    flash("Çıkış yapıldı.", "info")
    return redirect(url_for("main.anasayfa"))
