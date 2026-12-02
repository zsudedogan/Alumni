"""
Outbound Mailing Service - Mailtrap Email Sandbox SMTP Integration
Handles secure SMTP configuration loading from .env and transactional/test email delivery.
Part of the Outbound Services (Out Services) architectural layer.
"""

import os
import re
import smtplib
from datetime import datetime
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import dotenv_values
from middlewares.logger import log_error_to_file

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

PLACEHOLDER_VALUES = {
    "",
    "your_mailtrap_username",
    "your_mailtrap_password",
    "changeme",
    "placeholder",
}

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _get_env_value(key: str, default: str = "") -> str:
    """
    Reads configuration securely from .env (reflecting live edits without restart)
    and falls back to process environment variables. During pytest runs, process
    environment variables take precedence so monkeypatch works cleanly.
    """
    file_vals = dotenv_values(ENV_PATH) if ENV_PATH.exists() else {}

    if os.getenv("PYTEST_CURRENT_TEST"):
        val = os.getenv(key)
        if val is not None:
            return val.strip()
        file_val = file_vals.get(key)
        return (file_val or default).strip()

    file_val = file_vals.get(key)
    if file_val is not None and file_val != "":
        return file_val.strip()

    env_val = os.getenv(key)
    if env_val is not None and env_val != "":
        return env_val.strip()

    return default.strip()


def _get_smtp_settings() -> Dict[str, Any]:
    """Loads current Mailtrap / SMTP settings from .env"""
    host = _get_env_value("SMTP_HOST", "sandbox.smtp.mailtrap.io")
    port_raw = _get_env_value("SMTP_PORT", "587")
    try:
        port = int(port_raw)
    except ValueError:
        port = 587

    user = _get_env_value("SMTP_USER", "")
    password = _get_env_value("SMTP_PASSWORD", "")
    use_tls = _get_env_value("SMTP_USE_TLS", "true").lower() in ("true", "1", "yes", "on")
    from_email = _get_env_value("MAIL_FROM", "noreply@unibridge.istanbul.edu.tr")
    from_name = _get_env_value("MAIL_FROM_NAME", "UniBridge - İstanbul Üniversitesi").strip('"').strip("'")
    default_test_to = _get_env_value("MAIL_TEST_TO", "sude@example.com")

    is_configured = (
        bool(host)
        and user.lower() not in PLACEHOLDER_VALUES
        and password.lower() not in PLACEHOLDER_VALUES
    )

    return {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "use_tls": use_tls,
        "from_email": from_email,
        "from_name": from_name,
        "default_test_to": default_test_to,
        "is_configured": is_configured,
    }


def _mask_secret(value: str) -> str:
    """Masks sensitive strings such as SMTP usernames for safe display in UI"""
    if not value or value.lower() in PLACEHOLDER_VALUES:
        return "Tanımlanmadı"
    if len(value) <= 4:
        return "****"
    return f"{value[:2]}{'*' * (len(value) - 4)}{value[-2:]}"


def get_mail_config_status() -> Dict[str, Any]:
    """
    Returns non-sensitive SMTP configuration metadata for Admin Panel display.
    Never exposes raw SMTP password.
    """
    cfg = _get_smtp_settings()
    return {
        "host": cfg["host"],
        "port": cfg["port"],
        "use_tls": cfg["use_tls"],
        "from_email": cfg["from_email"],
        "from_name": cfg["from_name"],
        "default_test_to": cfg["default_test_to"],
        "user_masked": _mask_secret(cfg["user"]),
        "is_configured": cfg["is_configured"],
    }


def send_email(
    to_email: str,
    subject: str,
    body_text: str,
    body_html: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Sends an email using configured Mailtrap Sandbox SMTP settings.
    Returns structured status dictionary without raising unhandled exceptions.
    """
    recipient = (to_email or "").strip()
    if not recipient or not EMAIL_REGEX.match(recipient):
        return {
            "success": False,
            "recipient": recipient,
            "message": "Geçersiz alıcı e-posta adresi. Lütfen geçerli bir e-posta giriniz.",
            "error": "invalid_recipient",
        }

    cfg = _get_smtp_settings()
    if not cfg["is_configured"]:
        err_msg = (
            "Mailtrap SMTP kimlik bilgileri (.env -> SMTP_USER ve SMTP_PASSWORD) "
            "henüz yapılandırılmamış. Lütfen .env dosyasını güncelleyip tekrar deneyin."
        )
        log_error_to_file(f"[MailService] {err_msg}", status_code=400)
        return {
            "success": False,
            "recipient": recipient,
            "message": err_msg,
            "error": "smtp_not_configured",
        }

    msg = EmailMessage()
    msg["Subject"] = (subject or "UniBridge Bildirim").strip()
    msg["From"] = formataddr((cfg["from_name"], cfg["from_email"]))
    msg["To"] = recipient
    msg.set_content(body_text or "", charset="utf-8")

    if body_html:
        msg.add_alternative(body_html, subtype="html", charset="utf-8")

    try:
        with smtplib.SMTP(cfg["host"], cfg["port"], timeout=10) as server:
            server.ehlo()
            if cfg["use_tls"]:
                server.starttls()
                server.ehlo()
            server.login(cfg["user"], cfg["password"])
            server.send_message(msg)

        return {
            "success": True,
            "recipient": recipient,
            "message": f"Test maili '{recipient}' adresine Mailtrap Sandbox ({cfg['host']}:{cfg['port']}) üzerinden başarıyla gönderildi.",
            "error": None,
        }

    except smtplib.SMTPAuthenticationError as exc:
        err_detail = f"Mailtrap SMTP kimlik doğrulama hatası: Kullanıcı adı veya şifre geçersiz ({exc.smtp_code})."
        log_error_to_file(f"[MailService] Auth Error: {exc}", status_code=502)
        return {
            "success": False,
            "recipient": recipient,
            "message": err_detail,
            "error": "smtp_auth_failed",
        }

    except (smtplib.SMTPConnectError, TimeoutError, OSError) as exc:
        err_detail = f"Mailtrap SMTP sunucusuna ({cfg['host']}:{cfg['port']}) bağlanılamadı: {exc}"
        log_error_to_file(f"[MailService] Connection Error: {exc}", status_code=502)
        return {
            "success": False,
            "recipient": recipient,
            "message": err_detail,
            "error": "smtp_connection_failed",
        }

    except smtplib.SMTPException as exc:
        err_detail = f"SMTP gönderim hatası oluştu: {exc}"
        log_error_to_file(f"[MailService] SMTP Error: {exc}", status_code=502)
        return {
            "success": False,
            "recipient": recipient,
            "message": err_detail,
            "error": "smtp_error",
        }

    except Exception as exc:
        err_detail = f"Beklenmeyen e-posta gönderim hatası: {exc}"
        log_error_to_file(f"[MailService] Unexpected Error: {exc}", status_code=500)
        return {
            "success": False,
            "recipient": recipient,
            "message": err_detail,
            "error": "unexpected_mail_error",
        }


def send_test_email(
    to_email: str,
    triggered_by: str = "Admin",
    custom_subject: Optional[str] = None,
    custom_message: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Constructs and sends a UniBridge-branded test email through Mailtrap Email Sandbox.
    """
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cfg = _get_smtp_settings()

    subject = (custom_subject or "").strip() or "UniBridge • Mailtrap Sandbox SMTP Test Maili"
    user_note = (custom_message or "").strip() or (
        "Bu e-posta, İstanbul Üniversitesi UniBridge Yönetim Paneli üzerinden "
        "Mailtrap Email Sandbox SMTP bağlantısını doğrulamak amacıyla gönderilmiştir."
    )

    body_text = (
        f"UniBridge - İstanbul Üniversitesi\n"
        f"========================================\n\n"
        f"{user_note}\n\n"
        f"Gönderim Detayları:\n"
        f"- Tetikleyen Yönetici: {triggered_by}\n"
        f"- Alıcı: {to_email}\n"
        f"- SMTP Sunucu: {cfg['host']}:{cfg['port']}\n"
        f"- Tarih/Saat: {now_str}\n"
    )

    body_html = f"""<!DOCTYPE html>
<html lang="tr">
<head><meta charset="UTF-8"></head>
<body style="font-family: 'Segoe UI', Arial, sans-serif; background: #f4f7f5; padding: 24px; color: #1e293b;">
  <div style="max-width: 580px; margin: 0 auto; background: #ffffff; border-radius: 12px; border: 1px solid #e2e8f0; overflow: hidden;">
    <div style="background: linear-gradient(135deg, #1b3d23 0%, #204729 100%); color: #ffffff; padding: 20px 24px; border-bottom: 4px solid #c59b27;">
      <h2 style="margin: 0; font-size: 20px;">UniBridge • İstanbul Üniversitesi</h2>
      <p style="margin: 4px 0 0; font-size: 13px; color: #fef08a;">Mailtrap Email Sandbox SMTP Doğrulama Testi</p>
    </div>
    <div style="padding: 24px;">
      <p style="font-size: 15px; line-height: 1.6; margin-top: 0;">{user_note}</p>
      <table style="width: 100%; border-collapse: collapse; margin-top: 16px; font-size: 13px; background: #f8fafc; border-radius: 8px;">
        <tr>
          <td style="padding: 8px 12px; font-weight: 700; color: #204729;">Tetikleyen Yönetici</td>
          <td style="padding: 8px 12px;">{triggered_by}</td>
        </tr>
        <tr>
          <td style="padding: 8px 12px; font-weight: 700; color: #204729;">Alıcı Adresi</td>
          <td style="padding: 8px 12px;">{to_email}</td>
        </tr>
        <tr>
          <td style="padding: 8px 12px; font-weight: 700; color: #204729;">SMTP Sunucusu</td>
          <td style="padding: 8px 12px;">{cfg['host']}:{cfg['port']}</td>
        </tr>
        <tr>
          <td style="padding: 8px 12px; font-weight: 700; color: #204729;">Gönderim Zamanı</td>
          <td style="padding: 8px 12px;">{now_str}</td>
        </tr>
      </table>
    </div>
    <div style="background: #f8fafc; padding: 14px 24px; font-size: 12px; color: #64748b; text-align: center; border-top: 1px solid #e2e8f0;">
      UniBridge Outbound Mailing Service • İstanbul Üniversitesi Bilgi İşlem Sistemi
    </div>
  </div>
</body>
</html>"""

    return send_email(
        to_email=to_email,
        subject=subject,
        body_text=body_text,
        body_html=body_html,
    )
