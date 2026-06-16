from functools import wraps

from flask import flash, redirect, url_for
from flask_login import current_user


def roles_required(*roles):
    """Доступ только для аутентифицированных пользователей с одной из перечисленных ролей.

    Должен применяться совместно с @login_required (он отвечает за
    переадресацию неаутентифицированных пользователей на страницу входа).
    Если пользователь аутентифицирован, но его роль не входит в список
    разрешённых, происходит переадресация на главную страницу с
    соответствующим flash-сообщением.
    """

    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(*args, **kwargs):
            if current_user.role_name not in roles:
                flash('У вас недостаточно прав для выполнения данного действия.', 'danger')
                return redirect(url_for('main.index'))
            return view_func(*args, **kwargs)

        return wrapped_view

    return decorator
