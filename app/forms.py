from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField, FileRequired
from wtforms import (
    BooleanField,
    IntegerField,
    PasswordField,
    SelectField,
    SelectMultipleField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, Length, NumberRange


class LoginForm(FlaskForm):
    login = StringField('Логин', validators=[DataRequired(message='Введите логин.')])
    password = PasswordField('Пароль', validators=[DataRequired(message='Введите пароль.')])
    remember_me = BooleanField('Запомнить меня')
    submit = SubmitField('Войти')


class BookForm(FlaskForm):
    title = StringField(
        'Название книги',
        validators=[DataRequired(message='Укажите название книги.'), Length(max=255)],
    )
    description = TextAreaField(
        'Краткое описание',
        validators=[DataRequired(message='Укажите описание книги.')],
    )
    year = IntegerField(
        'Год издания',
        validators=[
            DataRequired(message='Укажите год издания.'),
            NumberRange(min=1901, max=2155, message='Введите корректный год издания (1901–2155).'),
        ],
    )
    publisher = StringField(
        'Издательство',
        validators=[DataRequired(message='Укажите издательство.'), Length(max=255)],
    )
    author = StringField(
        'Автор',
        validators=[DataRequired(message='Укажите автора.'), Length(max=255)],
    )
    pages = IntegerField(
        'Объём, страниц',
        validators=[
            DataRequired(message='Укажите количество страниц.'),
            NumberRange(min=1, message='Количество страниц должно быть положительным.'),
        ],
    )
    genres = SelectMultipleField(
        'Жанр(ы)',
        coerce=int,
        validators=[DataRequired(message='Выберите хотя бы один жанр.')],
    )
    submit = SubmitField('Сохранить')


class AddBookForm(BookForm):
    cover = FileField(
        'Обложка',
        validators=[
            FileRequired(message='Необходимо выбрать файл обложки.'),
            FileAllowed(['jpg', 'jpeg', 'png', 'gif', 'webp'], 'Разрешены только файлы изображений.'),
        ],
    )


RATING_CHOICES = [
    (5, '5 - отлично'),
    (4, '4 - хорошо'),
    (3, '3 - удовлетворительно'),
    (2, '2 - неудовлетворительно'),
    (1, '1 - плохо'),
    (0, '0 - ужасно'),
]


class ReviewForm(FlaskForm):
    rating = SelectField(
        'Оценка',
        choices=RATING_CHOICES,
        coerce=int,
        default=5,
        validators=[DataRequired()],
    )
    text = TextAreaField(
        'Текст рецензии',
        validators=[DataRequired(message='Введите текст рецензии.')],
    )
    submit = SubmitField('Сохранить')
