import logging
from html import escape

import requests
from flask import current_app

log = logging.getLogger(__name__)


def send_password_email(to_email, password, admin_url):
    """Invia la password temporanea via Brevo. Ritorna True se inviata."""
    cfg = current_app.config
    if not cfg["BREVO_API_KEY"]:
        log.warning("BREVO_API_KEY mancante: email NON inviata a %s", to_email)
        return False
    to_e, pw_e, url_e = escape(to_email), escape(password), escape(admin_url)
    html = (f"<p>Ciao,</p><p>sei stato aggiunto come amministratore.</p>"
            f"<p>Accedi a <a href='{url_e}'>{url_e}</a><br>"
            f"Email: <b>{to_e}</b><br>Password temporanea: <b>{pw_e}</b></p>"
            f"<p>Al primo accesso ti verrà chiesto di cambiarla.</p>")
    try:
        r = requests.post(
            "https://api.brevo.com/v3/smtp/email",
            headers={"api-key": cfg["BREVO_API_KEY"], "accept": "application/json"},
            json={
                "sender": {"email": cfg["BREVO_SENDER_EMAIL"], "name": cfg["BREVO_SENDER_NAME"]},
                "to": [{"email": to_email}],
                "subject": "Accesso amministratore",
                "htmlContent": html,
            },
            timeout=15,
        )
        r.raise_for_status()
        return True
    except requests.RequestException as e:
        log.error("Errore Brevo: %s", e)
        return False
