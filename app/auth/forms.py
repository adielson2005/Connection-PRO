from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, EmailField
from wtforms.validators import DataRequired, Email, Length, EqualTo, ValidationError
from app.models import User


class RegisterForm(FlaskForm):
    name = StringField('Nome', validators=[Length(max=120)])
    email = EmailField('E-mail', validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField('Senha', validators=[DataRequired(), Length(min=6, max=128)])
    confirm_password = PasswordField('Confirmar Senha', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Criar conta')

    def validate_email(self, field):
        if User.query.filter_by(email=field.data.lower()).first():
            raise ValidationError('E-mail já registrado.')


class LoginForm(FlaskForm):
    email = EmailField('E-mail', validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField('Senha', validators=[DataRequired()])
    remember = BooleanField('Lembrar')
    submit = SubmitField('Entrar')


class RequestResetForm(FlaskForm):
    email = EmailField('E-mail', validators=[DataRequired(), Email(), Length(max=255)])
    submit = SubmitField('Enviar instruções')

    def validate_email(self, field):
        if not User.query.filter_by(email=field.data.lower()).first():
            raise ValidationError('Não encontramos uma conta com este e-mail.')


class ResetPasswordForm(FlaskForm):
    password = PasswordField('Nova Senha', validators=[DataRequired(), Length(min=6, max=128)])
    confirm_password = PasswordField('Confirmar Nova Senha', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Redefinir senha')


class ResendVerificationForm(FlaskForm):
    email = EmailField('E-mail', validators=[DataRequired(), Email(), Length(max=255)])
    submit = SubmitField('Reenviar verificação')
