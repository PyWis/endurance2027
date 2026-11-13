# Endurance 2027

Webapp Flask: sito con 4 aree (Business, Marketing, Tecnologia, Formazione), pagine mono/pluriprodotto, pagamenti Stripe, area admin nascosta.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # compila Stripe / Brevo / ADMIN_PATH
python run.py
```

- Admin nascosto su `ADMIN_PATH` (default `/gestione-x7k2`), non linkato da nessuna parte e `noindex`.
- Superadmin iniziale da `BASE_USER` / `BASE_PASS`: al primo accesso deve cambiare email e password.
- Il superadmin crea admin da *Admin*: password casuale inviata con Brevo, da cambiare al primo accesso.
- I prodotti scaduti o disattivati spariscono da menu, pagine e checkout.
