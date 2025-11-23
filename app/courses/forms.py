from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, DecimalField, SubmitField
from wtforms.validators import DataRequired, Length, Optional, NumberRange


class CourseForm(FlaskForm):
    title = StringField('Título', validators=[DataRequired(), Length(max=200)])
    provider = StringField('Fornecedor', validators=[Optional(), Length(max=200)])
    description = TextAreaField('Descrição', validators=[Optional()])
    price = DecimalField('Preço', places=2, rounding=None, validators=[Optional(), NumberRange(min=0)])
    submit = SubmitField('Salvar')
