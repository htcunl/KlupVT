from datetime import datetime
from functools import wraps

from bson import ObjectId
from flask import abort
from flask_login import current_user

from app.permissions import global_rol, is_super_admin


def oid(value):
    try:
        return ObjectId(value)
    except Exception:
        return None


def serialize_doc(doc):
    if doc is None:
        return None
    doc = dict(doc)
    if "_id" in doc:
        doc["id"] = str(doc["_id"])
        del doc["_id"]
    for key, val in doc.items():
        if isinstance(val, ObjectId):
            doc[key] = str(val)
        elif isinstance(val, datetime):
            doc[key] = val.isoformat()
    return doc


def rol_gerekli(*roller):
    """Geriye uyumluluk: admin -> super_admin."""
    expanded = set(roller)
    if "admin" in expanded:
        expanded.add("super_admin")
    if "yonetici" in expanded:
        expanded.update(["baskan", "yonetici"])

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            gr = global_rol(current_user)
            if gr not in expanded and not (is_super_admin() and "super_admin" in expanded):
                if not db_membership_yonetici():
                    abort(403)
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def db_membership_yonetici():
    from app import db

    return bool(
        db.club_memberships.find_one(
            {
                "kullanici_id": ObjectId(current_user.id),
                "rol": {"$in": ["baskan", "yonetici"]},
                "durum": "aktif",
            }
        )
    )
