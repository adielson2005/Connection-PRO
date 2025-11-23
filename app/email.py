from flask import current_app
from flask_mail import Message
from .extensions import mail


def send_email(subject: str, recipients: list[str], html_body: str, text_body: str | None = None) -> bool:
    msg = Message(subject=subject, recipients=recipients, html=html_body, body=text_body or '')
    suppress = current_app.config.get('MAIL_SUPPRESS_SEND', True)

    try:
        if suppress or not current_app.config.get('MAIL_SERVER'):
            # Em desenvolvimento, suprimir envio e apenas "simular" envio
            current_app.logger.info("[DEV] E-mail suprimido: %s -> %s", subject, recipients)
            return False
        mail.send(msg)
        return True
    except Exception as e:
        current_app.logger.exception("Erro ao enviar e-mail: %s", e)
        return False
