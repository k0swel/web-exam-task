from math import ceil

from flask import current_app, render_template, request

from app.constants import STATUS_APPROVED
from app.extensions import mysql
from app.main import bp


@bp.route('/')
def index():
    per_page = current_app.config['BOOKS_PER_PAGE']
    page = request.args.get('page', 1, type=int)
    if page < 1:
        page = 1

    cursor = mysql.connection.cursor()

    cursor.execute('SELECT COUNT(*) AS total FROM books')
    total = cursor.fetchone()['total']
    total_pages = max(1, ceil(total / per_page))
    if page > total_pages:
        page = total_pages
    offset = (page - 1) * per_page

    cursor.execute(
        '''
        SELECT
            b.id,
            b.title,
            b.year,
            b.author,
            GROUP_CONCAT(DISTINCT g.name ORDER BY g.name SEPARATOR ', ') AS genres,
            ROUND(AVG(r.rating), 1) AS avg_rating,
            COUNT(DISTINCT r.id) AS review_count,
            (SELECT filename FROM covers WHERE book_id = b.id LIMIT 1) AS cover_filename
        FROM books b
        LEFT JOIN book_genres bg ON bg.book_id = b.id
        LEFT JOIN genres g ON g.id = bg.genre_id
        LEFT JOIN reviews r ON r.book_id = b.id
            AND r.status_id = (SELECT id FROM review_statuses WHERE name = %s)
        GROUP BY b.id
        ORDER BY b.year DESC, b.id DESC
        LIMIT %s OFFSET %s
        ''',
        (STATUS_APPROVED, per_page, offset),
    )
    books = cursor.fetchall()
    cursor.close()

    return render_template('index.html', books=books, page=page, total_pages=total_pages)
