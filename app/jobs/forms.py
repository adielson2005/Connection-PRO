from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length, Optional
from flask_wtf.file import FileField, FileAllowed


class JobForm(FlaskForm):
    title = StringField('Título', validators=[DataRequired(), Length(max=200)])
    company = StringField('Empresa', validators=[DataRequired(), Length(max=200)])
    location = StringField('Localização', validators=[Optional(), Length(max=200)])
    employment_type = StringField('Tipo de contratação', validators=[Optional(), Length(max=100)])
    work_mode = StringField('Modalidade', validators=[Optional(), Length(max=100)])
    salary_range = StringField('Faixa salarial', validators=[Optional(), Length(max=100)])
    description = TextAreaField('Descrição', validators=[Optional()])
    submit = SubmitField('Salvar')


class ApplicationForm(FlaskForm):
    cover_letter = TextAreaField('Carta de apresentação', validators=[Optional(), Length(max=3000)])
    resume = FileField('Currículo (PDF)', validators=[FileAllowed(['pdf'], 'Apenas PDF')])
    submit = SubmitField('Candidatar-se')
