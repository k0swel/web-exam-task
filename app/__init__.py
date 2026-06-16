import os

from flask import Flask

from app.extensions import csrf, login_manager, mysql
from app.utils import render_markdown
from config import Config


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    mysql.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Для выполнения данного действия необходимо пройти процедуру аутентификации.'
    login_manager.login_message_category = 'warning'

    from app.auth import bp as auth_bp
    from app.books import bp as books_bp
    from app.main import bp as main_bp
    from app.reviews import bp as reviews_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(books_bp)
    app.register_blueprint(reviews_bp)

    app.jinja_env.filters['markdown'] = render_markdown

    return app
