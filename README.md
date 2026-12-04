# Endurance 2027

Webapp Flask: sito con 4 aree (Business, Marketing, Tecnologia, Formazione), pagine mono/pluriprodotto, pagamenti Stripe con registro ordini, prenotazione call di vendita su Google Calendar, link di pagamento personali, area admin nascosta.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # compila Stripe / Brevo / Google Calendar / dati azienda
python run.py          # sviluppo
```

## Produzione

```bash
gunicorn -w 2 -b 127.0.0.1:8000 run:app
```

**Docker (es. VPS Hostinger)**: `docker compose up -d --build` avvia sito, HTTPS automatico (Caddy) e backup notturno. Guida passo passo in [`DEPLOY_HOSTINGER.md`](DEPLOY_HOSTINGER.md).

Dietro nginx/caddy con https imposta `TRUST_PROXY=1` e `SITE_URL=https://...` (cookie `Secure` automatico). Usa un solo processo per il limite tentativi di login, oppure accetta che il limite sia per processo.

**Backup** del database (pagine, prodotti, ordini, link) con rotazione degli ultimi `BACKUP_KEEP`:

```bash
flask --app run backup
```

Esempio cron notturno: `15 3 * * * cd /srv/endurance2027 && .venv/bin/flask --app run backup`. Il superadmin può anche scaricare un backup da *Admin*. Copia a parte anche `app/static/uploads/` (immagini).

## Admin

- Admin nascosto su `ADMIN_PATH` (default `/gestione-x7k2`), non linkato e `noindex`. Max 5 login falliti per IP ogni 15 minuti.
- Superadmin iniziale da `BASE_USER` / `BASE_PASS`: al primo accesso deve cambiare email e password.
- Il superadmin crea admin da *Admin*: password casuale inviata con Brevo, da cambiare al primo accesso.
- *Pagine*: crea, duplica (la copia nasce disattivata), anteprima delle pagine non attive, riordino dei prodotti con ↑/↓, «in evidenza» per la home.
- *Ordini*: registro con filtro per stato, incasso totale ed export CSV (separatore `;`, si apre in Excel).
- *Link pagamento*: dopo una call crei un link personale (prezzo concordato, email cliente, scadenza) e lo invii via email.
- I prodotti scaduti o disattivati spariscono da menu, pagine e checkout; una raccolta senza prodotti attivi non compare nel menu.

## Pagamenti Stripe

- Ogni checkout crea un ordine «in attesa», confermato dal **webhook** (`/stripe/webhook`, firma verificata con `STRIPE_WEBHOOK_SECRET`) o, in mancanza, dal ritorno sulla pagina «Grazie». Eventi da abilitare: `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `checkout.session.expired`.
- Al pagamento il cliente riceve una conferma d'ordine via Brevo (con il link della call se facoltativa).
- **Codici sconto**: con `STRIPE_PROMO_CODES=1` il checkout mostra il campo codice; i codici si creano su Stripe (*Prodotti → Coupon → Codici promozionali*).
- **Quantità**: per ogni prodotto si imposta la quantità massima per ordine (1 = nessuna scelta).

## Prenotazione call di vendita (Google Calendar)

Imposta in `.env` il link della pagina di prenotazione di Google Calendar (*Crea → Programma di appuntamenti → Condividi*):

```
GOOGLE_CALENDAR_BOOKING_URL=https://calendar.google.com/calendar/appointments/schedules/...
```

Priorità del link: quello specifico del prodotto (admin) → quello dell'area (`GOOGLE_CALENDAR_BOOKING_URL_<AREA>`) → quello globale. Con il link lungo `calendar.google.com/.../appointments/...` il calendario si apre dentro il sito (caricato solo al clic, quindi niente cookie Google senza azione dell'utente); con il link breve `calendar.app.google` si apre su Google.

Per ogni pagina monoprodotto e ogni prodotto di una raccolta:

- **Nessuna call** – solo «Paga ora».
- **Call facoltativa** – «Paga ora» + «Prenota una call»; il link viene riproposto dopo il pagamento e nell'email di conferma.
- **Call obbligatoria** – niente pagamento dal sito (bloccato anche lato server): il cliente prenota la call, poi l'admin crea un *Link pagamento* con il prezzo concordato.

## SEO e pagine legali

Meta description, Open Graph (con immagine del prodotto), canonical, `/sitemap.xml` e `/robots.txt` sono generati in automatico. Le pagine `/termini`, `/privacy` e `/cookie` usano i dati `COMPANY_*` di `.env`: sono **modelli da far verificare** a un consulente prima di vendere.

## Grafica e immagini

Stile ispirato a enduranceagency.it: navy `#0a2540`, corallo `#e8757a`, teal `#1a8a8a`, font Montserrat / DM Sans / Space Mono serviti dal sito (`app/static/fonts`, licenza OFL, nessuna chiamata a Google Fonts).

Le immagini della grafica vanno in `app/static/img/` con questi nomi (estensione libera tra svg, png, jpg, webp). Sono tutte facoltative: se mancano il sito usa gradienti ed emoji.

| File | Dove compare | Formato consigliato |
|---|---|---|
| `logo` | header e footer | SVG bianco (o PNG trasparente), altezza ~36 px |
| `favicon` | scheda del browser | PNG 512×512 |
| `hero` | sfondo della prima sezione della home (viene scurito a sinistra per il testo) | JPG 2400×1400, soggetto a destra |
| `area-business`, `area-marketing`, `area-tecnologia`, `area-formazione` | icone delle card aree in home | PNG/SVG quadrato 256×256 |
| `og-home` | anteprima quando la home è condivisa sui social (sostituibile da *Admin → Home & SEO*) | JPG 1200×630 |

Le immagini dei prodotti si caricano invece dall'admin, pagina per pagina.

## Home & SEO

Da *Admin → Home & SEO*: titolo e meta description della home (con anteprima Google e conteggio caratteri), immagine social, opzione *noindex* per la fase di test, occhiello / titolo / sottotitolo della sezione principale. La home include anche i dati strutturati `Organization` (JSON-LD).

## Versione demo (reparto commerciale)

La cartella `demo/` pubblica una demo dello stesso sito con `DEMO_MODE=1`: pagamenti, email e calendario simulati, dati di esempio, admin su `/admin` (`demo@endurance.test` / `demo2027`), nessuna chiave richiesta e nessuna indicizzazione.

- `demo/ISTRUZIONI_PYTHONANYWHERE.md` – pubblicazione passo passo su PythonAnywhere (account gratuito).
- `demo/GUIDA_COMMERCIALE.md` – percorso di presentazione in 10 minuti.
- `bash demo/prepara_demo.sh` – installa, configura e popola la demo; `flask --app run demo-reset` la ripristina.

Non impostare mai `DEMO_MODE` sul sito di produzione.
