from flask_login import UserMixin

from app.extensions import login_manager, mysql


class User(UserMixin):
    def __init__(self, id, login, last_name, first_name, middle_name, role_id, role_name):
        self.id = id
        self.login = login
        self.last_name = last_name
        self.first_name = first_name
        self.middle_name = middle_name
        self.role_id = role_id
        self.role_name = role_name

    @property
    def full_name(self):
        return f'{self.last_name} {self.first_name} {self.middle_name}'

    @staticmethod
    def from_row(row):
        if row is None:
            return None
        return User(
            id=row['id'],
            login=row['login'],
            last_name=row['last_name'],
            first_name=row['first_name'],
            middle_name=row['middle_name'],
            role_id=row['role_id'],
            role_name=row['role_name'],
        )


@login_manager.user_loader
def load_user(user_id):
    cursor = mysql.connection.cursor()
    cursor.execute(
        '''
        SELECT u.id, u.login, u.last_name, u.first_name, u.middle_name,
               u.role_id, r.name AS role_name
        FROM users u
        JOIN roles r ON r.id = u.role_id
        WHERE u.id = %s
        ''',
        (user_id,),
    )
    row = cursor.fetchone()
    cursor.close()
    return User.from_row(row)
