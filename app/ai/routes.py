import requests
from flask import Blueprint, render_template, request, redirect, url_for, current_app, jsonify
from flask_login import login_required, current_user
from app.extensions import db
from app.models import AIChatMessage

ai_bp = Blueprint('ai', __name__, url_prefix='/ai')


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
    # messages in OpenAI-style: [{'role':'system'|'user'|'assistant','content':str}, ...]
    provider = _choose_provider()
    try:
        if provider == 'openrouter':
            return _call_openrouter(messages)
        return _call_ollama(messages)
    except Exception as e:
        current_app.logger.exception('Erro ao chamar provedor de IA (%s)', provider)
        return 'Não consegui acessar o provedor de IA agora. Tente novamente em instantes.'


@ai_bp.route('/', methods=['GET', 'POST'])
@login_required
def chat():
    is_async = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    if request.method == 'POST':
        content = request.form.get('content', '').strip()
        topic = request.form.get('topic', 'geral')
        if not content:
            if is_async:
                return jsonify({'error': 'Mensagem vazia'}), 400
            return redirect(url_for('ai.chat'))
        history = AIChatMessage.query.filter_by(user_id=current_user.id).order_by(AIChatMessage.created_at.asc()).all()
        msgs = [{'role': 'system', 'content': 'Você é o assistente de carreira do ConnectionPro. Responda de forma objetiva, amigável e com passos práticos.'}]
        for m in history[-9:]:
            msgs.append({'role': m.role, 'content': m.content})
        msgs.append({'role': 'user', 'content': content})
        reply = respond(msgs)
        user_msg = AIChatMessage(user_id=current_user.id, role='user', content=content, topic=topic)
        assistant_msg = AIChatMessage(user_id=current_user.id, role='assistant', content=reply, topic=topic)
        db.session.add(user_msg)
        db.session.add(assistant_msg)
        db.session.commit()
        if is_async:
            return jsonify({
                'user': {
                    'id': user_msg.id,
                    'content': user_msg.content,
                    'created_at': user_msg.created_at.strftime('%d/%m/%Y %H:%M'),
                    'role': user_msg.role,
                },
                'assistant': {
                    'id': assistant_msg.id,
                    'content': assistant_msg.content,
                    'created_at': assistant_msg.created_at.strftime('%d/%m/%Y %H:%M'),
                    'role': assistant_msg.role,
                }
            })
        return redirect(url_for('ai.chat'))
    msgs = AIChatMessage.query.filter_by(user_id=current_user.id).order_by(AIChatMessage.created_at.asc()).all()
    return render_template('ai/chat.html', msgs=msgs)
