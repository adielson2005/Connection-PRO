from flask_wtf import FlaskForm
from wtforms import SubmitField
from wtforms.validators import DataRequired, Email
from wtforms.fields import EmailField

class InviteForm(FlaskForm):
    email = EmailField('E-mail do profissional', validators=[DataRequired(), Email()])
    submit = SubmitField('Enviar convite')
