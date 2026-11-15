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

## Prenotazione call di vendita (Google Calendar)

Imposta in `.env` il link pubblico della pagina di prenotazione di Google Calendar
(*Crea → Programma di appuntamenti → Condividi*):

```
GOOGLE_CALENDAR_BOOKING_URL=https://calendar.app.google/xxxxxxxx
```

Per ogni pagina monoprodotto e per ogni prodotto di una raccolta scegli in admin:

- **Nessuna call** – solo «Paga ora».
- **Call facoltativa** – «Paga ora» + «Prenota una call»; il link viene riproposto anche nella pagina di ringraziamento dopo il pagamento.
- **Call obbligatoria** – niente pagamento diretto: il cliente prenota la call e l'acquisto si conclude con il team (il checkout è bloccato anche lato server).

Se il link non è configurato, il pulsante non compare e i prodotti con call obbligatoria non sono acquistabili.
