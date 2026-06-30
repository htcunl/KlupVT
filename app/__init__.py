import os
from flask import Flask
from flask_login import LoginManager
from flask_jwt_extended import JWTManager
from pymongo import MongoClient

from config import Config

db = None
login_manager = LoginManager()
jwt = JWTManager()


def create_app():
    global db
    app = Flask(__name__)
    app.config.from_object(Config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    client = MongoClient(app.config["MONGODB_URI"])
    db = client[app.config["MONGODB_DB"]]

    login_manager.init_app(app)
    login_manager.login_view = "auth.giris"
    login_manager.login_message = "Bu sayfaya erişmek için giriş yapmalısınız."

    jwt.init_app(app)

    from app.models.user import User
    from app.routes.main import main_bp
    from app.routes.auth import auth_bp
    from app.routes.clubs import clubs_bp
    from app.routes.events import events_bp
    from app.routes.announcements import announcements_bp
    from app.routes.tasks import tasks_bp
    from app.routes.media import media_bp
    from app.routes.feedback import feedback_bp
    from app.routes.applications import applications_bp
    from app.routes.admin import admin_bp
    from app.routes.api import api_bp
    from app.routes.notifications import notifications_bp
    from app.routes.comments import comments_bp

    @login_manager.user_loader
    def load_user(user_id):
        return User.get_by_id(user_id)

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(clubs_bp)
    app.register_blueprint(events_bp, url_prefix="/etkinlikler")
    app.register_blueprint(announcements_bp, url_prefix="/duyurular")
    app.register_blueprint(tasks_bp, url_prefix="/gorevler")
    app.register_blueprint(media_bp, url_prefix="/galeri")
    app.register_blueprint(feedback_bp, url_prefix="/iletisim")
    app.register_blueprint(applications_bp, url_prefix="/basvuru")
    app.register_blueprint(admin_bp, url_prefix="/panel")
    app.register_blueprint(api_bp, url_prefix="/api")
    app.register_blueprint(notifications_bp)
    app.register_blueprint(comments_bp)

    return app
