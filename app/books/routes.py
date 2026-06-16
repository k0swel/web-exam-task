import os

from flask import abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.auth.decorators import roles_required
from app.books import bp
from app.constants import ROLE_ADMIN, ROLE_MODERATOR, STATUS_APPROVED
from app.db_helpers import get_genre_choices
from app.extensions import mysql
from app.forms import AddBookForm, BookForm
from app.utils import compute_md5, get_file_extension, sanitize_markdown_source


@bp.route('/<int:book_id>')
def view(book_id):
    cursor = mysql.connection.cursor()

    cursor.execute('SELECT * FROM books WHERE id = %s', (book_id,))
    book = cursor.fetchone()
    if book is None:
        cursor.close()
        abort(404)

    cursor.execute(
        '''
        SELECT g.id, g.name
        FROM genres g
        JOIN book_genres bg ON bg.genre_id = g.id
        WHERE bg.book_id = %s
        ORDER BY g.name
        ''',
        (book_id,),
    )
    genres = cursor.fetchall()

    cursor.execute('SELECT filename, mime_type FROM covers WHERE book_id = %s LIMIT 1', (book_id,))
    cover = cursor.fetchone()

    cursor.execute(
        '''
        SELECT rv.id, rv.rating, rv.text, rv.created_at,
               u.last_name, u.first_name, u.middle_name
        FROM reviews rv
        JOIN users u ON u.id = rv.user_id
        WHERE rv.book_id = %s
              AND rv.status_id = (SELECT id FROM review_statuses WHERE name = %s)
        ORDER BY rv.created_at DESC
        ''',
        (book_id, STATUS_APPROVED),
    )
    reviews = cursor.fetchall()

    user_review = None
    if current_user.is_authenticated:
        cursor.execute(
            '''
            SELECT rv.id, rv.rating, rv.text, rv.created_at, rs.name AS status_name
            FROM reviews rv
            JOIN review_statuses rs ON rs.id = rv.status_id
            WHERE rv.book_id = %s AND rv.user_id = %s
            ''',
            (book_id, current_user.id),
        )
        user_review = cursor.fetchone()

    cursor.close()

    can_review = current_user.is_authenticated and user_review is None

    return render_template(
        'books/view.html',
        book=book,
        genres=genres,
        cover=cover,
        reviews=reviews,
        user_review=user_review,
        can_review=can_review,
    )


@bp.route('/add', methods=['GET', 'POST'])
@login_required
@roles_required(ROLE_ADMIN)
def add():
    form = AddBookForm()
    form.genres.choices = get_genre_choices()

    if form.validate_on_submit():
        cover_file = form.cover.data
        description = sanitize_markdown_source(form.description.data)
        md5_hash = compute_md5(cover_file)
        mime_type = cover_file.mimetype
        ext = get_file_extension(cover_file.filename)

        cursor = mysql.connection.cursor()
        save_path = None
        try:
            cursor.execute(
                '''INSERT INTO books (title, description, year, publisher, author, pages)
                   VALUES (%s, %s, %s, %s, %s, %s)''',
                (
                    form.title.data,
                    description,
                    form.year.data,
                    form.publisher.data,
                    form.author.data,
                    form.pages.data,
                ),
            )
            book_id = cursor.lastrowid

            for genre_id in form.genres.data:
                cursor.execute(
                    'INSERT INTO book_genres (book_id, genre_id) VALUES (%s, %s)',
                    (book_id, genre_id),
                )

            # Проверяем, не была ли такая обложка уже загружена ранее
            cursor.execute('SELECT filename FROM covers WHERE md5_hash = %s LIMIT 1', (md5_hash,))
            existing_cover = cursor.fetchone()

            if existing_cover:
                filename = existing_cover['filename']
                cursor.execute(
                    'INSERT INTO covers (filename, mime_type, md5_hash, book_id) VALUES (%s, %s, %s, %s)',
                    (filename, mime_type, md5_hash, book_id),
                )
            else:
                cursor.execute(
                    'INSERT INTO covers (filename, mime_type, md5_hash, book_id) VALUES (%s, %s, %s, %s)',
                    ('', mime_type, md5_hash, book_id),
                )
                cover_id = cursor.lastrowid
                filename = f'{cover_id}.{ext}'
                cursor.execute('UPDATE covers SET filename = %s WHERE id = %s', (filename, cover_id))
                save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)

            mysql.connection.commit()
        except Exception as e:
            mysql.connection.rollback()
            cursor.close()
            current_app.logger.exception('Ошибка при добавлении книги: %s', e)
            flash('При сохранении данных возникла ошибка. Проверьте корректность введённых данных.', 'danger')
            return render_template('books/form.html', form=form, mode='add')

        cursor.close()

        if save_path:
            cover_file.stream.seek(0)
            cover_file.save(save_path)

        flash('Книга успешно добавлена.', 'success')
        return redirect(url_for('books.view', book_id=book_id))

    return render_template('books/form.html', form=form, mode='add')


@bp.route('/<int:book_id>/edit', methods=['GET', 'POST'])
@login_required
@roles_required(ROLE_ADMIN, ROLE_MODERATOR)
def edit(book_id):
    cursor = mysql.connection.cursor()
    cursor.execute('SELECT * FROM books WHERE id = %s', (book_id,))
    book = cursor.fetchone()
    if book is None:
        cursor.close()
        abort(404)

    form = BookForm()
    form.genres.choices = get_genre_choices(cursor)

    if form.validate_on_submit():
        description = sanitize_markdown_source(form.description.data)
        try:
            cursor.execute(
                '''UPDATE books
                   SET title=%s, description=%s, year=%s, publisher=%s, author=%s, pages=%s
                   WHERE id=%s''',
                (
                    form.title.data,
                    description,
                    form.year.data,
                    form.publisher.data,
                    form.author.data,
                    form.pages.data,
                    book_id,
                ),
            )
            cursor.execute('DELETE FROM book_genres WHERE book_id = %s', (book_id,))
            for genre_id in form.genres.data:
                cursor.execute(
                    'INSERT INTO book_genres (book_id, genre_id) VALUES (%s, %s)',
                    (book_id, genre_id),
                )
            mysql.connection.commit()
        except Exception:
            mysql.connection.rollback()
            cursor.close()
            flash('При сохранении данных возникла ошибка. Проверьте корректность введённых данных.', 'danger')
            return render_template('books/form.html', form=form, mode='edit', book=book)

        cursor.close()
        flash('Книга успешно обновлена.', 'success')
        return redirect(url_for('books.view', book_id=book_id))

    if request.method == 'GET':
        form.title.data = book['title']
        form.description.data = book['description']
        form.year.data = book['year']
        form.publisher.data = book['publisher']
        form.author.data = book['author']
        form.pages.data = book['pages']

        cursor.execute('SELECT genre_id FROM book_genres WHERE book_id = %s', (book_id,))
        form.genres.data = [row['genre_id'] for row in cursor.fetchall()]

    cursor.close()
    return render_template('books/form.html', form=form, mode='edit', book=book)


@bp.route('/<int:book_id>/delete', methods=['POST'])
@login_required
@roles_required(ROLE_ADMIN)
def delete(book_id):
    cursor = mysql.connection.cursor()
    cursor.execute('SELECT title FROM books WHERE id = %s', (book_id,))
    book = cursor.fetchone()
    if book is None:
        cursor.close()
        abort(404)

    cursor.execute('SELECT filename FROM covers WHERE book_id = %s', (book_id,))
    cover = cursor.fetchone()

    try:
        cursor.execute('DELETE FROM books WHERE id = %s', (book_id,))
        mysql.connection.commit()
    except Exception:
        mysql.connection.rollback()
        cursor.close()
        flash('При удалении книги возникла ошибка.', 'danger')
        return redirect(url_for('main.index'))

    if cover:
        cursor.execute('SELECT COUNT(*) AS cnt FROM covers WHERE filename = %s', (cover['filename'],))
        remaining = cursor.fetchone()['cnt']
        if remaining == 0:
            file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], cover['filename'])
            if os.path.exists(file_path):
                os.remove(file_path)

    cursor.close()
    flash(f'Книга «{book["title"]}» успешно удалена.', 'success')
    return redirect(url_for('main.index'))
