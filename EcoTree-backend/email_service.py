import os


class EmailConfigurationError(RuntimeError):
    pass


class EmailDeliveryError(RuntimeError):
    pass


def _email_html(code: str) -> str:
    return f"""<!doctype html>
<html lang="pt-BR"><body style="margin:0;background:#f3f8f5;font-family:Arial,sans-serif;color:#12372a">
<div style="max-width:560px;margin:0 auto;padding:32px 18px">
  <div style="background:#fff;border:1px solid #d6e8df;border-radius:20px;padding:32px">
    <div style="font-size:22px;font-weight:800;color:#126443">EcoTree</div>
    <h1 style="font-size:26px;margin:24px 0 12px">Confirme seu e-mail no EcoTree</h1>
    <p>Use o código abaixo para concluir seu cadastro:</p>
    <div style="margin:24px 0;padding:18px;border-radius:14px;background:#e1f5e9;text-align:center;
                font-size:34px;font-weight:800;letter-spacing:8px;color:#0d4a35">{code}</div>
    <p>Este código expira em 10 minutos.</p>
    <p style="color:#5b7468;font-size:14px">Se você não solicitou este cadastro, ignore esta mensagem.</p>
  </div>
</div></body></html>"""


def send_verification_email(email: str, code: str) -> None:
    api_key = os.getenv("RESEND_API_KEY", "").strip()
    from_email = os.getenv("ECOTREE_FROM_EMAIL", "").strip()
    if not api_key or not from_email:
        raise EmailConfigurationError(
            "O serviço de e-mail não está configurado no servidor."
        )

    try:
        import resend

        resend.api_key = api_key
        resend.Emails.send({
            "from": from_email,
            "to": [email],
            "subject": "Confirme seu e-mail no EcoTree",
            "html": _email_html(code),
            "text": (
                "Confirme seu e-mail no EcoTree\n\n"
                f"Seu código é: {code}\n"
                "Ele expira em 10 minutos.\n\n"
                "Se você não solicitou este cadastro, ignore esta mensagem."
            ),
        })
    except EmailConfigurationError:
        raise
    except Exception as exc:
        raise EmailDeliveryError(
            "Não foi possível enviar o e-mail de verificação agora."
        ) from exc
