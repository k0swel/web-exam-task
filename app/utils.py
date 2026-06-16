import hashlib

import bleach
import markdown
from flask import current_app
from markupsafe import Markup

ALLOWED_TAGS = [
    'p', 'br', 'strong', 'em', 'u', 's', 'del', 'strike',
    'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'ul', 'ol', 'li', 'blockquote', 'code', 'pre',
    'a', 'img', 'hr',
    'table', 'thead', 'tbody', 'tr', 'th', 'td',
    'span',
]

ALLOWED_ATTRIBUTES = {
    'a': ['href', 'title', 'target', 'rel'],
    'img': ['src', 'alt', 'title'],
    'span': ['class'],
    'code': ['class'],
}

ALLOWED_PROTOCOLS = ['http', 'https', 'mailto']


def sanitize_markdown_source(text):
    """Убирает из исходного Markdown-текста любые HTML-теги (в т.ч. <script>),
    введённые пользователем, перед сохранением в базу данных."""
    if text is None:
        return ''
    return bleach.clean(text, tags=[], attributes={}, strip=True)


def render_markdown(text):
    """Преобразует Markdown в безопасный HTML для отображения на странице."""
    if not text:
        return ''
    html = markdown.markdown(text, extensions=['extra', 'nl2br', 'sane_lists'])
    clean_html = bleach.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        protocols=ALLOWED_PROTOCOLS,
        strip=True,
    )
    return Markup(clean_html)


def compute_md5(file_storage):
    """Вычисляет MD5-хэш содержимого загруженного файла."""
    file_storage.stream.seek(0)
    file_hash = hashlib.md5()
    for chunk in iter(lambda: file_storage.stream.read(8192), b''):
        file_hash.update(chunk)
    file_storage.stream.seek(0)
    return file_hash.hexdigest()


def get_file_extension(filename):
    return filename.rsplit('.', 1)[1].lower() if '.' in filename else ''


def allowed_cover_file(filename):
    ext = get_file_extension(filename)
    return bool(ext) and ext in current_app.config['ALLOWED_COVER_EXTENSIONS']
