from flask import redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash

from app.auth import bp
from app.auth.models import User
from app.extensions import mysql
from app.forms import LoginForm


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    form = LoginForm()
    if form.validate_on_submit():
        cursor = mysql.connection.cursor()
        cursor.execute(
            '''
            SELECT u.id, u.login, u.password_hash, u.last_name, u.first_name,
                   u.middle_name, u.role_id, r.name AS role_name
            FROM users u
            JOIN roles r ON r.id = u.role_id
            WHERE u.login = %s
            ''',
            (form.login.data,),
        )
        row = cursor.fetchone()
        cursor.close()

        if row and check_password_hash(row['password_hash'], form.password.data):
            login_user(User.from_row(row), remember=form.remember_me.data)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('main.index'))

        form.password.data = ''
        return render_template(
            'login.html',
            form=form,
            login_error='Невозможно аутентифицироваться с указанными логином и паролем.',
        )

    return render_template('login.html', form=form)


@bp.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.index'))
