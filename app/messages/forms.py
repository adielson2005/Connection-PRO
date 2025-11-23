from flask_wtf import FlaskForm
from wtforms import TextAreaField, SubmitField, StringField
from wtforms.validators import DataRequired, Length, Email
from wtforms.fields import EmailField

class MessageForm(FlaskForm):
    content = TextAreaField('Mensagem', validators=[DataRequired(), Length(max=4000)])
    submit = SubmitField('Enviar')

class NewThreadForm(FlaskForm):
    email = EmailField('E-mail do contato', validators=[DataRequired(), Email()])
    first_message = TextAreaField('Primeira mensagem', validators=[DataRequired(), Length(max=4000)])
    submit = SubmitField('Iniciar conversa')
