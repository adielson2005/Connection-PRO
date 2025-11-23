import os
import secrets
from werkzeug.utils import secure_filename
from flask import current_app

ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
ALLOWED_DOC_EXTENSIONS = {"pdf"}


def allowed_file(filename: str, kind: str = "image") -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    if kind == "image":
        return ext in ALLOWED_IMAGE_EXTENSIONS
    if kind == "doc":
        return ext in ALLOWED_DOC_EXTENSIONS
    return False


def save_upload(file_storage, subdir: str = "", kind: str = "image") -> str:
    upload_root = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_root, exist_ok=True)
    if subdir:
        upload_root = os.path.join(upload_root, subdir)
        os.makedirs(upload_root, exist_ok=True)
    filename = secure_filename(file_storage.filename or "")
    if not filename:
        raise ValueError("Arquivo inválido")
    if not allowed_file(filename, kind=kind):
        raise ValueError("Extensão não permitida")
    token = secrets.token_hex(8)
    base, ext = os.path.splitext(filename)
    final_name = f"{base}-{token}{ext}"
    path = os.path.join(upload_root, final_name)
    file_storage.save(path)
    rel = final_name if not subdir else f"{subdir}/{final_name}"
    return f"/uploads/{rel}"
