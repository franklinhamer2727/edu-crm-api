from fastapi import HTTPException, status

async def verify_captcha_or_400(token: str | None):
    if not token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing X-Captcha-Token")
    # Aquí llamarías a tu proveedor (hcaptcha/recaptcha). Por ahora, aceptamos cualquier non-empty.
    if token.strip() == "":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid captcha token")
