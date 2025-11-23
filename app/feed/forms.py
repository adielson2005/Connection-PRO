from flask_wtf import FlaskForm
from wtforms import TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length
from flask_wtf.file import FileField, FileAllowed


class PostForm(FlaskForm):
    content = TextAreaField('No que você está pensando?', validators=[DataRequired(), Length(max=3000)])
    image = FileField('Imagem', validators=[FileAllowed(['png', 'jpg', 'jpeg', 'gif', 'webp'])])
    submit = SubmitField('Publicar')


class CommentForm(FlaskForm):
    content = TextAreaField('Comentar', validators=[DataRequired(), Length(max=1000)])
    submit = SubmitField('Enviar')
