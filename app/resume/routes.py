from flask import Blueprint, render_template, request, redirect, url_for, current_app, jsonify, send_file
from flask_login import login_required, current_user
from app.extensions import db
from app.models import User
import requests
from io import BytesIO
from datetime import datetime

resume_bp = Blueprint('resume', __name__, url_prefix='/resume')


def _choose_provider():
    cfg = current_app.config
    provider = (cfg.get('AI_PROVIDER') or 'auto').lower()
    if provider == 'openrouter' or (provider == 'auto' and cfg.get('OPENROUTER_API_KEY')):
        return 'openrouter'
    if provider in ('ollama', 'auto'):
        return 'ollama'
    return 'ollama'


def _call_openrouter(messages: list[dict]) -> str:
    cfg = current_app.config
    url = 'https://openrouter.ai/api/v1/chat/completions'
    headers = {
        'Authorization': f"Bearer {cfg.get('OPENROUTER_API_KEY')}",
        'Content-Type': 'application/json',
        'HTTP-Referer': 'https://connectionpro.local',
        'X-Title': 'ConnectionPro',
    }
    payload = {
        'model': cfg.get('OPENROUTER_MODEL', 'meta-llama/llama-3.1-8b-instruct:free'),
        'messages': messages,
        'temperature': 0.4,
    }
    resp = requests.post(url, json=payload, headers=headers, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    return data['choices'][0]['message']['content']


def _call_ollama(messages: list[dict]) -> str:
    cfg = current_app.config
    url = f"{cfg.get('OLLAMA_BASE_URL', 'http://127.0.0.1:11434')}/api/chat"
    payload = {
        'model': cfg.get('OLLAMA_MODEL', 'llama3.2:3b'),
        'messages': messages,
        'options': {'temperature': 0.4},
        'stream': False,
    }
    resp = requests.post(url, json=payload, timeout=120)
    resp.raise_for_status()
    data = resp.json()
    message = data.get('message') or {}
    content = message.get('content') or data.get('content')
    return content or 'Desculpe, não foi possível obter a resposta da IA.'


def respond(messages: list[dict]) -> str:
    provider = _choose_provider()
    try:
        if provider == 'openrouter':
            return _call_openrouter(messages)
        return _call_ollama(messages)
    except Exception as e:
        current_app.logger.exception('Erro ao chamar provedor de IA (%s)', provider)
        return 'Não consegui acessar o provedor de IA agora. Tente novamente em instantes.'


@resume_bp.route('/', methods=['GET'])
@login_required
def index():
    return render_template('resume/index.html')


@resume_bp.route('/generate', methods=['GET', 'POST'])
@login_required
def generate():
    if request.method == 'POST':
        is_async = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        
        # Collect resume information from form
        name = request.form.get('name', '').strip()
        professional_title = request.form.get('professional_title', '').strip()
        summary = request.form.get('summary', '').strip()
        experience = request.form.get('experience', '').strip()
        education = request.form.get('education', '').strip()
        skills = request.form.get('skills', '').strip()
        
        if not all([name, professional_title, experience, education]):
            if is_async:
                return jsonify({'error': 'Preencha todos os campos obrigatórios'}), 400
            return redirect(url_for('resume.generate'))
        
        # Prepare prompt for IA to generate resume
        prompt = f"""Gere um currículo profissional bem estruturado em português com base nas informações fornecidas:

Nome: {name}
Título Profissional: {professional_title}
Resumo Profissional: {summary}

Experiência:
{experience}

Educação:
{education}

Habilidades:
{skills}

Por favor, formate o currículo de forma profissional, clara e bem organizada. Use markdown para melhor formatação."""

        messages = [
            {'role': 'system', 'content': 'Você é um especialista em redação de currículos. Gere currículos profissionais, bem estruturados e atrativos.'},
            {'role': 'user', 'content': prompt}
        ]
        
        generated_resume = respond(messages)
        
        if is_async:
            return jsonify({'resume': generated_resume})
        
        return render_template('resume/generate.html', 
                             name=name, 
                             professional_title=professional_title,
                             summary=summary,
                             experience=experience,
                             education=education,
                             skills=skills,
                             generated_resume=generated_resume)
    
    return render_template('resume/generate.html')


@resume_bp.route('/analyze', methods=['GET', 'POST'])
@login_required
def analyze():
    analysis_result = None
    uploaded_resume = None
    
    if request.method == 'POST':
        is_async = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        
        # Get resume text from form (textarea)
        resume_text = request.form.get('resume_text', '').strip()
        job_description = request.form.get('job_description', '').strip()
        
        if not resume_text:
            if is_async:
                return jsonify({'error': 'Insira o texto do currículo para análise'}), 400
            return redirect(url_for('resume.analyze'))
        
        # Prepare prompt for IA to analyze resume
        analysis_prompt = f"""Analise o currículo abaixo e forneça feedback estruturado em português:

CURRÍCULO:
{resume_text}

{"DESCRIÇÃO DA VAGA (para comparação):" + job_description if job_description else ""}

Por favor, forneça:

1. **Pontos Positivos:**
   - Liste os aspectos fortes do currículo (experiência, formação, habilidades bem apresentadas, etc.)

2. **Pontos Negativos/Áreas de Melhoria:**
   - Liste os aspectos que precisam ser melhorados (lacunas, formatação, falta de detalhes, etc.)

3. **Recomendações Práticas:**
   - Sugira ações específicas para melhorar o currículo

4. **Compatibilidade com a Vaga:** (se fornecida)
   - Análise de compatibilidade entre o currículo e a descrição da vaga

Seja construtivo, detalhado e profissional na análise."""

        messages = [
            {'role': 'system', 'content': 'Você é um especialista em análise de currículos e recrutamento. Forneça feedback construtivo e detalhado para melhorar currículos.'},
            {'role': 'user', 'content': analysis_prompt}
        ]
        
        analysis_result = respond(messages)
        uploaded_resume = resume_text
        
        if is_async:
            return jsonify({'analysis': analysis_result})
    
    return render_template('resume/analyze.html', 
                         analysis=analysis_result, 
                         uploaded_resume=uploaded_resume)


def _generate_pdf(text: str) -> BytesIO:
    """Gera um PDF a partir do texto do currículo"""
    from reportlab.lib.pagesizes import letter  # type: ignore
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle  # type: ignore
    from reportlab.lib.units import inch  # type: ignore
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Preformatted  # type: ignore
    from reportlab.lib.enums import TA_CENTER  # type: ignore
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
    styles = getSampleStyleSheet()
    story = []
    
    # Estilo customizado para corpo
    body_style = ParagraphStyle('CustomBody', parent=styles['Normal'], fontSize=10, leading=12)
    # Usar Preformatted para manter a estrutura do texto, incluindo espaços e quebras de linha
    # Isso é melhor para currículos que já vêm formatados em texto puro.
    # Substituímos caracteres de tabulação por espaços para evitar problemas de formatação.
    formatted_text = text.replace('\t', '    ')
    story.append(Preformatted(formatted_text, body_style))
    
    doc.build(story)
    buffer.seek(0)
    return buffer


def _generate_image(text: str, format_type: str = 'png') -> BytesIO:
    """Gera uma imagem (PNG ou JPEG) a partir do texto do currículo"""
    from PIL import Image, ImageDraw, ImageFont  # type: ignore
    
    # Configurações de imagem
    width, height = 800, 1100
    bg_color = (255, 255, 255)
    text_color = (31, 31, 31)
    title_color = (26, 115, 232)
    
    img = Image.new('RGB', (width, height), bg_color)
    draw = ImageDraw.Draw(img)
    
    # Tentar usar fonte; se não existir, usar padrão
    try:
        font_large = ImageFont.truetype("arial.ttf", 16)
        font_normal = ImageFont.truetype("arial.ttf", 10)
    except:
        font_large = ImageFont.load_default()
        font_normal = ImageFont.load_default()
    
    y_offset = 30
    line_height = 14
    margin = 30
    
    for line in text.split('\n'):
        if y_offset > height - 50:
            break
        
        if line.startswith('#'):
            # Título
            text = line.lstrip('#').strip()
            draw.text((margin, y_offset), text, fill=title_color, font=font_large)
            y_offset += line_height + 5
        else:
            # Texto normal com quebra de linha
            words = line.split()
            current_line = ""
            for word in words:
                test_line = (current_line + " " + word).strip()
                bbox = draw.textbbox((0, 0), test_line, font=font_normal)
                text_width = bbox[2] - bbox[0]
                
                if text_width > width - 2 * margin and current_line:
                    draw.text((margin, y_offset), current_line, fill=text_color, font=font_normal)
                    y_offset += line_height
                    current_line = word
                else:
                    current_line = test_line
            
            if current_line:
                draw.text((margin, y_offset), current_line, fill=text_color, font=font_normal)
                y_offset += line_height
    
    buffer = BytesIO()
    img.save(buffer, format=format_type.upper())
    buffer.seek(0)
    return buffer


@resume_bp.route('/export/<format_type>', methods=['POST'])
@login_required
def export_resume(format_type):
    """Exporta o currículo em PNG, JPEG ou PDF"""
    if format_type not in ['pdf', 'png', 'jpeg']:
        return jsonify({'error': 'Formato inválido'}), 400
    
    text_to_export = request.form.get('resume_text') or request.form.get('generated_resume') or ''
    if not text_to_export.strip():
        return jsonify({'error': 'Nenhum currículo para exportar'}), 400
    
    try:
        if format_type == 'pdf':
            buffer = _generate_pdf(text_to_export)
            filename = f"curriculo_{datetime.now().strftime('%d%m%Y_%H%M%S')}.pdf"
            mimetype = 'application/pdf'
        else:
            buffer = _generate_image(text_to_export, format_type)
            ext = 'png' if format_type == 'png' else 'jpg'
            filename = f"curriculo_{datetime.now().strftime('%d%m%Y_%H%M%S')}.{ext}"
            mimetype = f'image/{format_type}'
        
        return send_file(buffer, mimetype=mimetype, as_attachment=True, download_name=filename)
    except Exception as e:
        current_app.logger.exception('Erro ao exportar currículo')
        return jsonify({'error': 'Erro ao exportar currículo'}), 500
