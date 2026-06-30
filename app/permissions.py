"""Rol ve yetki kontrolü."""

from functools import wraps

from bson import ObjectId
from flask import abort
from flask_login import current_user

from app import db

GLOBAL_SUPER = "super_admin"
CLUB_ROLES = ("baskan", "yonetici", "moderator", "uye")
YONETIM = ("baskan", "yonetici")
DUyURU_SIL = ("baskan",)
YORUM_MOD = ("baskan", "yonetici", "moderator")


def global_rol(user):
    r = user.rol if user else ""
    return "super_admin" if r == "admin" else r


def is_super_admin(user=None):
    user = user or current_user
    return user.is_authenticated and global_rol(user) == GLOBAL_SUPER


def get_membership(user_id, club_id):
    return db.club_memberships.find_one(
        {
            "kulup_id": ObjectId(club_id) if isinstance(club_id, str) else club_id,
            "kullanici_id": ObjectId(user_id) if isinstance(user_id, str) else user_id,
            "durum": "aktif",
        }
    )


def club_rol(user, club_id, *roller):
    if not user or not user.is_authenticated:
        return False
    if is_super_admin(user):
        return True
    m = get_membership(user.id, club_id)
    return bool(m and m.get("rol") in roller)


def kulup_yonetimi(user, club_id):
    return club_rol(user, club_id, *YONETIM)


def rol_gerekli_global(*roller):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            if global_rol(current_user) not in roller and not (
                "super_admin" in roller and is_super_admin()
            ):
                abort(403)
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def kulup_yetki(*roller):
    def decorator(fn):
        @wraps(fn)
        def wrapper(club_id, *args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            if not club_rol(current_user, club_id, *roller) and not is_super_admin():
                abort(403)
            return fn(club_id, *args, **kwargs)

        return wrapper

    return decorator
