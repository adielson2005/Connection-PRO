from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, DecimalField, SelectField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange
from flask_wtf.file import FileField

class ProductForm(FlaskForm):
    title = StringField('Título', validators=[DataRequired(), Length(max=200)])
    description = TextAreaField('Descrição', validators=[Length(max=5000)])
    price = DecimalField('Preço', places=2, rounding=None, validators=[DataRequired(), NumberRange(min=0)])
    image = FileField('Imagem')
    location = StringField('Localização', validators=[Length(max=200)])
    condition = SelectField('Condição', choices=[('new','Novo'),('used','Usado')], default='used')
    category = StringField('Categoria', validators=[Length(max=100)])
    submit = SubmitField('Salvar')
