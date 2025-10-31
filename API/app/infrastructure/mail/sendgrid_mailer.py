from typing import Optional
import logging
from urllib.parse import urlencode
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, To, Content
from ...core.config import settings

log = logging.getLogger("app")

def send_email_sendgrid(
    to_email: str, subject: str, html_body: str, text_body: Optional[str] = None
) -> bool:
    api_key = getattr(settings, "sendgrid_api_key", None)
    if not api_key:
        log.error("[SendGrid] API key no configurada (SENDGRID_API_KEY vacío)")
        return False

    from_email = Email(email=settings.mail_from, name=settings.mail_from_name)
    to = To(to_email)

    if text_body:
        message = Mail(from_email=from_email, to_emails=to, subject=subject)
        message.add_content(Content(mime_type="text/plain", content=text_body))
        message.add_content(Content(mime_type="text/html", content=html_body))
    else:
        message = Mail(from_email=from_email, to_emails=to, subject=subject, html_content=html_body)

    log.info(f"[SendGrid] usando key={api_key[:6]}******  from={settings.mail_from}  to={to_email}")

    try:
        sg = SendGridAPIClient(api_key=api_key)
        resp = sg.send(message)
        log.info(f"[SendGrid] status={resp.status_code}")
        if getattr(resp, "body", None):
            log.warning(f"[SendGrid] body={str(resp.body)[:400]}")
        return 200 <= resp.status_code < 300
    except Exception:
        log.exception("[SendGrid] Error enviando correo")
        return False


def build_verify_link(token: str, tenant_id: str | None) -> str:
    """
    Construye el link al FRONTEND con el token como query param.
    Si quieres también pasar el tenantId en la URL (no es requerido, va dentro del JWT),
    lo agregamos como conveniencia para el front.
    """
    params = {"token": token}
    if tenant_id is not None:
        params["tenantId"] = tenant_id
    return f"{settings.frontend_verify_url}?{urlencode(params)}"
