from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length, Optional
from flask_wtf.file import FileField, FileAllowed

class ProfileForm(FlaskForm):
    name = StringField('Nome', validators=[Optional(), Length(max=120)])
    title = StringField('Cargo', validators=[Optional(), Length(max=120)])
    industry = StringField('Setor', validators=[Optional(), Length(max=120)])
    skills = StringField('Habilidades (separe por vírgula)', validators=[Optional(), Length(max=500)])
    bio = TextAreaField('Biografia', validators=[Optional(), Length(max=4000)])
    avatar = FileField('Avatar', validators=[FileAllowed(['png', 'jpg', 'jpeg', 'gif', 'webp'])])
    submit = SubmitField('Salvar')


from wtforms import BooleanField, SelectField


class SettingsForm(FlaskForm):
    notif_email = BooleanField('Receber notificações por e-mail')
    profile_visibility = SelectField('Visibilidade do perfil', choices=[('public', 'Público'), ('connections', 'Apenas conexões')])
    submit = SubmitField('Salvar configurações')
