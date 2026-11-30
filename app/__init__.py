# Factory (crea la app)

from flask import Flask, request
from flask_login import LoginManager
from .extensions import db, migrate, babel
from .admin import setup_admin
import os
from config import config_by_name
from app.models import User
from .middleware.access_logger import start_timer, log_request
from sqlalchemy import select
from app.models import Page, Post
# Rutas
from .routes.main import main
from .routes.blog import blog_bp
from .routes.auth import auth_bp
from .routes.page import career_bp
from .routes.projects import projects_bp
from .routes.tools import tools_bp
from .routes.seo import seo_bp
from .routes.legacy import legacy_bp

# Tools
from .tools.subnet.routes import subnet_bp
from .tools.cron.routes import cron_bp
from .tools.vlan.routes import vlan_bp
from .tools.permissions.routes import permissions_bp
from .tools.bases.routes import bases_bp
from .tools.config_converter.routes import config_converter_bp
from .tools.regex.routes import regex_bp
from .tools.acl.routes import acl_bp
from .tools.cidr.routes import cidr_bp
from .tools.sql.routes import sql_bp
from .tools.config_diff.routes import config_diff_bp
from .tools.fortigate_audit.routes import fortigate_audit_bp
from .tools.ssh_analyzer.routes import ssh_analyzer_bp
from .tools.compose_validator import compose_validator_bp
from .tools.log_analyzer import log_analyzer_bp


def create_app():
    # Inicializamos la app
    app = Flask(__name__)
    # Cargamos la config
    environment = os.getenv("APP_ENV", "development")
    app.config.from_object(config_by_name[environment])

    #Verificamos quien entra en la app
    app.before_request(start_timer)
    app.after_request(log_request)
    # Configuración de Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Conectamos e inicializamos las Extenciones
    db.init_app(app)
    migrate.init_app(app, db)
    babel.init_app(app)
    setup_admin(app)

    # Registramos los BluePrint
    app.register_blueprint(main)
    app.register_blueprint(blog_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(career_bp)
    app.register_blueprint(projects_bp)
    app.register_blueprint(tools_bp)
    app.register_blueprint(subnet_bp)
    app.register_blueprint(seo_bp)
    app.register_blueprint(legacy_bp)
    app.register_blueprint(cron_bp)
    app.register_blueprint(vlan_bp)
    app.register_blueprint(permissions_bp)
    app.register_blueprint(bases_bp)
    app.register_blueprint(config_converter_bp)
    app.register_blueprint(regex_bp)
    app.register_blueprint(acl_bp)
    app.register_blueprint(cidr_bp)
    app.register_blueprint(sql_bp)
    app.register_blueprint(config_diff_bp)
    app.register_blueprint(fortigate_audit_bp)
    app.register_blueprint(ssh_analyzer_bp)
    app.register_blueprint(compose_validator_bp)
    app.register_blueprint(log_analyzer_bp)


    @app.context_processor
    def inject_career_menu():
        stmt = (
            select(Page)
            .where(
                Page.section == "career",
                Page.is_published.is_(True)
            )
            .order_by(Page.sort_order, Page.title)
        )

        career_menu = db.session.scalars(stmt).all()

        return {
            "career_menu": career_menu
        }

    @app.context_processor
    def inject_published_blog_slugs():
        # La consulta se ejecuta únicamente si la plantilla solicita los slugs.
        def published_blog_slugs(slugs):
            slugs = [slug for slug in slugs if slug]
            if not slugs:
                return set()

            stmt = select(Post.slug).where(
                Post.slug.in_(slugs),
                Post.is_published.is_(True)
            )
            return set(db.session.scalars(stmt).all())

        return {"published_blog_slugs": published_blog_slugs}

    return app

# @babel.localeselector
def get_locale():
    return request.accept_languages.best_match(["es", "en"])
