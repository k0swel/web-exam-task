from math import ceil

from flask import abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.auth.decorators import roles_required
from app.constants import ROLE_MODERATOR, STATUS_APPROVED, STATUS_PENDING, STATUS_REJECTED
from app.db_helpers import get_status_id
from app.extensions import mysql
from app.forms import ReviewForm
from app.reviews import bp
from app.utils import sanitize_markdown_source


@bp.route('/books/<int:book_id>/reviews/add', methods=['GET', 'POST'])
@login_required
def add(book_id):
    cursor = mysql.connection.cursor()
    cursor.execute('SELECT id, title FROM books WHERE id = %s', (book_id,))
    book = cursor.fetchone()
    if book is None:
        cursor.close()
        abort(404)

    cursor.execute(
        'SELECT id FROM reviews WHERE book_id = %s AND user_id = %s',
        (book_id, current_user.id),
    )
    existing = cursor.fetchone()
    if existing:
        cursor.close()
        flash('Вы уже оставили рецензию на эту книгу.', 'warning')
        return redirect(url_for('books.view', book_id=book_id))

    form = ReviewForm()

    if form.validate_on_submit():
        text = sanitize_markdown_source(form.text.data)
        status_id = get_status_id(cursor, STATUS_PENDING)
        try:
            cursor.execute(
                '''INSERT INTO reviews (book_id, user_id, rating, text, status_id)
                   VALUES (%s, %s, %s, %s, %s)''',
                (book_id, current_user.id, form.rating.data, text, status_id),
            )
            mysql.connection.commit()
        except Exception:
            mysql.connection.rollback()
            cursor.close()
            flash('При сохранении данных возникла ошибка. Проверьте корректность введённых данных.', 'danger')
            return render_template('reviews/form.html', form=form, book=book)

        cursor.close()
        flash('Рецензия успешно добавлена и будет опубликована после проверки модератором.', 'success')
        return redirect(url_for('books.view', book_id=book_id))

    cursor.close()
    return render_template('reviews/form.html', form=form, book=book)


@bp.route('/reviews/my')
@login_required
def my_reviews():
    cursor = mysql.connection.cursor()
    cursor.execute(
        '''
        SELECT rv.id, rv.rating, rv.text, rv.created_at,
               b.id AS book_id, b.title AS book_title,
               rs.name AS status_name
        FROM reviews rv
        JOIN books b ON b.id = rv.book_id
        JOIN review_statuses rs ON rs.id = rv.status_id
        WHERE rv.user_id = %s
        ORDER BY rv.created_at DESC
        ''',
        (current_user.id,),
    )
    reviews = cursor.fetchall()
    cursor.close()
    return render_template('reviews/my_reviews.html', reviews=reviews)


@bp.route('/reviews/moderation')
@login_required
@roles_required(ROLE_MODERATOR)
def moderation_list():
    per_page = current_app.config['REVIEWS_PER_PAGE']
    page = request.args.get('page', 1, type=int)
    if page < 1:
        page = 1

    cursor = mysql.connection.cursor()
    status_id = get_status_id(cursor, STATUS_PENDING)

    cursor.execute('SELECT COUNT(*) AS total FROM reviews WHERE status_id = %s', (status_id,))
    total = cursor.fetchone()['total']
    total_pages = max(1, ceil(total / per_page))
    if page > total_pages:
        page = total_pages
    offset = (page - 1) * per_page

    cursor.execute(
        '''
        SELECT rv.id, rv.created_at,
               b.title AS book_title,
               u.last_name, u.first_name, u.middle_name
        FROM reviews rv
        JOIN books b ON b.id = rv.book_id
        JOIN users u ON u.id = rv.user_id
        WHERE rv.status_id = %s
        ORDER BY rv.created_at ASC
        LIMIT %s OFFSET %s
        ''',
        (status_id, per_page, offset),
    )
    reviews = cursor.fetchall()
    cursor.close()

    return render_template('reviews/moderation_list.html', reviews=reviews, page=page, total_pages=total_pages)


@bp.route('/reviews/moderation/<int:review_id>')
@login_required
@roles_required(ROLE_MODERATOR)
def moderation_detail(review_id):
    cursor = mysql.connection.cursor()
    cursor.execute(
        '''
        SELECT rv.id, rv.rating, rv.text, rv.created_at,
               b.id AS book_id, b.title AS book_title,
               u.last_name, u.first_name, u.middle_name,
               rs.name AS status_name
        FROM reviews rv
        JOIN books b ON b.id = rv.book_id
        JOIN users u ON u.id = rv.user_id
        JOIN review_statuses rs ON rs.id = rv.status_id
        WHERE rv.id = %s
        ''',
        (review_id,),
    )
    review = cursor.fetchone()
    cursor.close()

    if review is None:
        abort(404)

    return render_template('reviews/moderation_detail.html', review=review)


@bp.route('/reviews/moderation/<int:review_id>/approve', methods=['POST'])
@login_required
@roles_required(ROLE_MODERATOR)
def approve(review_id):
    _set_review_status(review_id, STATUS_APPROVED)
    flash('Рецензия одобрена.', 'success')
    return redirect(url_for('reviews.moderation_list'))


@bp.route('/reviews/moderation/<int:review_id>/reject', methods=['POST'])
@login_required
@roles_required(ROLE_MODERATOR)
def reject(review_id):
    _set_review_status(review_id, STATUS_REJECTED)
    flash('Рецензия отклонена.', 'success')
    return redirect(url_for('reviews.moderation_list'))


def _set_review_status(review_id, status_name):
    cursor = mysql.connection.cursor()
    cursor.execute('SELECT id FROM reviews WHERE id = %s', (review_id,))
    if cursor.fetchone() is None:
        cursor.close()
        abort(404)

    status_id = get_status_id(cursor, status_name)
    try:
        cursor.execute('UPDATE reviews SET status_id = %s WHERE id = %s', (status_id, review_id))
        mysql.connection.commit()
    except Exception:
        mysql.connection.rollback()
    finally:
        cursor.close()
