from app.extensions import mysql


def get_genre_choices(cursor=None):
    """Возвращает список (id, name) всех жанров для заполнения select-поля формы."""
    own_cursor = cursor is None
    if own_cursor:
        cursor = mysql.connection.cursor()
    cursor.execute('SELECT id, name FROM genres ORDER BY name')
    choices = [(row['id'], row['name']) for row in cursor.fetchall()]
    if own_cursor:
        cursor.close()
    return choices


def get_status_id(cursor, name):
    """Возвращает идентификатор статуса рецензии по его названию."""
    cursor.execute('SELECT id FROM review_statuses WHERE name = %s', (name,))
    row = cursor.fetchone()
    return row['id'] if row else None
