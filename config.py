import os

from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '.env'))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'gjdghfdgh')

    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_PORT = int(os.environ.get('MYSQL_PORT', 3306))
    MYSQL_USER = os.environ.get('MYSQL_USER', 'library_user')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', 'library_password')
    MYSQL_DB = os.environ.get('MYSQL_DB', 'library_db')
    MYSQL_CURSORCLASS = 'DictCursor'

    UPLOAD_FOLDER = os.path.join(basedir, 'app', 'static', 'uploads', 'covers')
    ALLOWED_COVER_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB

    BOOKS_PER_PAGE = 10
    REVIEWS_PER_PAGE = 10
