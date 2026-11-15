import os
from dotenv import load_dotenv

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
load_dotenv(os.path.join(BASE, ".env"))


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(BASE, "instance", "endurance.db")
    UPLOAD_FOLDER = os.path.join(BASE, "app", "static", "uploads")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024
    ADMIN_PATH = "/" + os.getenv("ADMIN_PATH", "/gestione-x7k2").strip("/")
    BASE_USER = os.getenv("BASE_USER", "")
    BASE_PASS = os.getenv("BASE_PASS", "")
    BREVO_API_KEY = os.getenv("BREVO_API_KEY", "")
    BREVO_SENDER_EMAIL = os.getenv("BREVO_SENDER_EMAIL", "noreply@example.com")
    BREVO_SENDER_NAME = os.getenv("BREVO_SENDER_NAME", "Endurance 2027")
    STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY", "")
    STRIPE_PUBLISHABLE_KEY = os.getenv("STRIPE_PUBLISHABLE_KEY", "")
    CURRENCY = os.getenv("CURRENCY", "eur")
    SITE_URL = os.getenv("SITE_URL", "http://localhost:5000").rstrip("/")
    # Link della pagina di prenotazione Google Calendar (appointment schedule)
    BOOKING_URL = os.getenv("GOOGLE_CALENDAR_BOOKING_URL", "").strip()
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = SITE_URL.startswith("https://")
    SESSION_COOKIE_SAMESITE = "Lax"

AREAS = {
    "business": "Business",
    "marketing": "Marketing",
    "tecnologia": "Tecnologia",
    "formazione": "Formazione",
}

# Prenotazione call di vendita per pagina monoprodotto / prodotto
CALL_MODES = {
    "none": "Nessuna call",
    "optional": "Call facoltativa (si può pagare subito)",
    "required": "Call obbligatoria (acquisto solo dopo la call)",
}
