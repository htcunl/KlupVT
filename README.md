# KlupVT — Öğrenci Kulübü Yönetim Sistemi

**Python Flask** ile geliştirilmiş, **MongoDB (NoSQL)** kullanan görsel web tabanlı veritabanı uygulaması.

## Teknolojiler

| Katman | Teknoloji |
|--------|-----------|
| Dil | **Python 3.10+** |
| Web framework | **Flask** |
| Veritabanı | **MongoDB** (PyMongo) |
| Kimlik doğrulama | Flask-Login (oturum) + **JWT** (REST API) |
| Arayüz | **Bootstrap 5** (responsive, görsel arayüz) |

## Veritabanı Koleksiyonları (8 adet)

| # | Koleksiyon | Açıklama |
|---|------------|----------|
| 1 | `users` | Kulüp üyeleri ve roller (admin, yönetici, üye) |
| 2 | `events` | Etkinlikler |
| 3 | `event_participations` | Etkinlik katılım kayıtları |
| 4 | `announcements` | Duyurular |
| 5 | `tasks` | Görev dağılımı |
| 6 | `media` | Fotoğraf / video galerisi |
| 7 | `feedback` | İletişim ve geri bildirim |
| 8 | `applications` | Üyelik başvuruları |

## Özellikler

- Üye kayıt ve giriş
- Yetkili yönetim paneli
- Etkinlik oluşturma ve katılım
- Duyuru paylaşımı
- Kulüp içi görev atama
- Medya galerisi (onaylı yükleme)
- İletişim / geri bildirim formu
- Başvuru değerlendirme
- Etkinlik katılım takibi (katıldı / katılmadı)
- Kullanıcı rolleri: `admin`, `yonetici`, `uye`

## Kurulum

### 1. MongoDB

MongoDB'nin çalıştığından emin olun (yerel veya Atlas).

### 2. Python ortamı

```bash
cd KlupVT
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Ortam değişkenleri

```bash
copy .env.example .env
```

`.env` dosyasını düzenleyin.

### 4. Admin kullanıcısı

```bash
python seed_admin.py
```

Varsayılan: `admin@klupvt.edu.tr` / `admin123`

### 5. Uygulamayı çalıştırma

```bash
python run.py
```

Tarayıcı: **http://localhost:5000**

## REST API (JWT)

| Endpoint | Açıklama |
|----------|----------|
| `GET /api/health` | Sağlık kontrolü |
| `POST /api/auth/giris` | JWT token al |
| `GET /api/etkinlikler` | Etkinlik listesi |
| `GET /api/duyurular` | Duyuru listesi |
| `GET /api/benim-etkinliklerim` | JWT gerekli |

## Proje Yapısı

```
KlupVT/
├── app/
│   ├── models/       # Kullanıcı modeli
│   ├── routes/       # Sayfa ve API route'ları
│   ├── templates/    # Jinja2 HTML şablonları
│   └── static/       # CSS, yüklenen medya
├── config.py
├── run.py
├── requirements.txt
└── seed_admin.py
```

## Lisans

Eğitim / bitirme projesi amaçlıdır.
