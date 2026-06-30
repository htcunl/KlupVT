from datetime import datetime

import bcrypt
from bson import ObjectId
from flask_login import UserMixin

from app import db


class User(UserMixin):
    collection = "users"

    def __init__(self, doc):
        self.doc = doc
        self.id = str(doc["_id"])
        self.ad = doc.get("ad", "")
        self.soyad = doc.get("soyad", "")
        self.email = doc.get("email", "")
        self.rol = doc.get("rol", "uye")
        self.aktif = doc.get("aktif", True)
        self.ogrenci_no = doc.get("ogrenci_no", "")
        self.bolum = doc.get("bolum", "")

    @staticmethod
    def get_by_id(user_id):
        doc = db[User.collection].find_one({"_id": ObjectId(user_id), "aktif": True})
        return User(doc) if doc else None

    @staticmethod
    def get_by_email(email):
        doc = db[User.collection].find_one({"email": email.lower()})
        return User(doc) if doc else None

    @staticmethod
    def hash_password(password):
        return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    @staticmethod
    def check_password(password, hashed):
        return bcrypt.checkpw(password.encode(), hashed.encode())

    @staticmethod
    def create(data):
        data["email"] = data["email"].lower()
        data["sifre"] = User.hash_password(data["sifre"])
        data["rol"] = data.get("rol", "uye")
        data["aktif"] = True
        data["olusturma"] = datetime.utcnow()
        result = db[User.collection].insert_one(data)
        return User.get_by_id(str(result.inserted_id))

    def tam_ad(self):
        return f"{self.ad} {self.soyad}"
