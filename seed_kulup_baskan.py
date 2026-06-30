"""
Kullanıcıyı kulüp başkanı (baskan) yapar.

Örnek:
  python seed_kulup_baskan.py
  python seed_kulup_baskan.py admin@klupvt.edu.tr yapay-zeka
"""

import os
import sys
from datetime import datetime

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

client = MongoClient(os.getenv("MONGODB_URI", "mongodb://localhost:27017/"))
db = client[os.getenv("MONGODB_DB", "klupvt")]

email = sys.argv[1] if len(sys.argv) > 1 else os.getenv("ADMIN_EMAIL", "admin@klupvt.edu.tr")
slug = sys.argv[2] if len(sys.argv) > 2 else None

user = db.users.find_one({"email": email.lower()})
if not user:
    print(f"Kullanıcı bulunamadı: {email}")
    print("Önce: python seed_admin.py")
    sys.exit(1)

if slug:
    kulupler = [db.clubs.find_one({"slug": slug})]
    if not kulupler[0]:
        print(f"Kulüp bulunamadı: {slug}")
        sys.exit(1)
else:
    kulupler = list(db.clubs.find({"aktif": True}))

for kulup in kulupler:
    db.club_memberships.update_one(
        {"kulup_id": kulup["_id"], "kullanici_id": user["_id"]},
        {
            "$set": {
                "rol": "baskan",
                "durum": "aktif",
                "puan": 0,
                "rozetler": [],
                "guncelleme": datetime.utcnow(),
            },
            "$setOnInsert": {"olusturma": datetime.utcnow()},
        },
        upsert=True,
    )
    print(f"✓ {user['email']} → {kulup['ad']} kulüp başkanı (baskan)")

print("\nGiriş: http://127.0.0.1:5000/auth/giris")
