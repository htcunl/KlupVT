"""İlk admin: python seed_admin.py"""

import os
from datetime import datetime

import bcrypt
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

client = MongoClient(os.getenv("MONGODB_URI", "mongodb://localhost:27017/"))
db = client[os.getenv("MONGODB_DB", "klupvt")]

email = os.getenv("ADMIN_EMAIL", "admin@klupvt.edu.tr")
sifre = os.getenv("ADMIN_SIFRE", "admin123")

if db.users.find_one({"email": email}):
    print(f"Admin zaten var: {email}")
else:
    hashed = bcrypt.hashpw(sifre.encode(), bcrypt.gensalt()).decode()
    db.users.insert_one(
        {
            "ad": "Sistem",
            "soyad": "Yöneticisi",
            "email": email,
            "sifre": hashed,
            "rol": "super_admin",
            "aktif": True,
            "olusturma": datetime.utcnow(),
        }
    )
    print(f"Admin oluşturuldu: {email} / şifre: {sifre}")
