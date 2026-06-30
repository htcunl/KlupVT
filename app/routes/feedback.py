from datetime import datetime

from bson import ObjectId
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.utils import oid, rol_gerekli

feedback_bp = Blueprint("feedback", __name__)


@feedback_bp.route("/", methods=["GET", "POST"])
def form():
    if request.method == "POST":
        doc = {
            "ad": request.form["ad"],
            "email": request.form["email"].lower(),
            "konu": request.form["konu"],
            "mesaj": request.form["mesaj"],
            "tur": request.form.get("tur", "iletisim"),
            "okundu": False,
            "olusturma": datetime.utcnow(),
        }
        if current_user.is_authenticated:
            doc["kullanici_id"] = ObjectId(current_user.id)
        db.feedback.insert_one(doc)
        flash("Mesajınız alındı. Teşekkürler!", "success")
        return redirect(url_for("feedback.form"))
    return render_template("feedback/form.html")


@feedback_bp.route("/liste")
@login_required
@rol_gerekli("admin", "yonetici")
def liste():
    mesajlar = list(db.feedback.find().sort("olusturma", -1))
    return render_template("feedback/liste.html", mesajlar=mesajlar)


@feedback_bp.route("/<msg_id>/yanit", methods=["POST"])
@login_required
@rol_gerekli("admin", "yonetici")
def yanit(msg_id):
    db.feedback.update_one(
        {"_id": oid(msg_id)},
        {
            "$set": {
                "okundu": True,
                "yanit": request.form.get("yanit", ""),
                "yanitlayan_id": ObjectId(current_user.id),
            }
        },
    )
    flash("Yanıt kaydedildi.", "success")
    return redirect(url_for("feedback.liste"))
