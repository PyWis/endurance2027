# Demo Endurance 2027 su PythonAnywhere

Versione dimostrativa del sito per il reparto commerciale. È **lo stesso codice del sito vero**, avviato con `DEMO_MODE=1`:

| Nel sito vero | Nella demo |
|---|---|
| Checkout Stripe | Pagina di pagamento simulata (carta finta, codice sconto `DEMO10` = −10%) |
| Email con Brevo | Nessun invio: le email si leggono in *Admin → Email (demo)* |
| Calendario Google per le call | Calendario simulato con orari di esempio |
| Database vuoto | Catalogo di esempio nelle 4 aree, ~35 ordini, link di pagamento |
| Admin su percorso segreto | Admin su `/admin`, accesso `demo@endurance.test` / `demo2027` |

Il sito mostra in alto la fascia «Versione dimostrativa», non viene indicizzato da Google (`robots.txt` + `noindex`) e non serve nessuna chiave (Stripe, Brevo, Google).

Tempo richiesto: circa 15 minuti. Basta un account **gratuito** (*Beginner*); l'indirizzo sarà `https://NOMEUTENTE.pythonanywhere.com`.

---

## 1. Crea l'account

1. Vai su <https://www.pythonanywhere.com> → *Pricing & signup* → *Create a Beginner account*.
2. Il **nome utente** diventa l'indirizzo del sito: scegline uno chiaro, ad esempio `endurancedemo` → `https://endurancedemo.pythonanywhere.com`. (Solo lettere e numeri.)
3. Conferma l'email.

## 2. Crea la web app (vuota)

1. Scheda **Web** → *Add a new web app* → *Next*.
2. Scegli **Manual configuration** (non «Flask»).
3. Scegli la versione di Python più recente proposta (3.12 o 3.13) → *Next*.

Così PythonAnywhere crea il file di configurazione WSGI, che lo script del passo 4 compila da solo.

## 3. Carica il progetto

Apri una console: scheda **Consoles** → *Bash*. Poi una delle due strade.

**A) Da GitHub (consigliato, così gli aggiornamenti sono un comando)**

Il repository è privato: serve un token GitHub in sola lettura (GitHub → *Settings → Developer settings → Fine-grained tokens* → accesso *Contents: Read-only* al solo repository `endurance2027`).

```bash
git clone https://github.com/PyWis/endurance2027.git ~/endurance2027
```

Quando chiede utente e password: utente GitHub e, come password, il **token**. Se la demo è su un ramo non ancora unito al principale, aggiungi `-b NOME-RAMO`.

**B) Con un file ZIP (senza GitHub)**

1. Su GitHub: *Code → Download ZIP* (sul tuo PC).
2. Su PythonAnywhere: scheda **Files** → *Upload a file* → carica lo ZIP nella cartella home.
3. Nella console Bash:

```bash
cd ~ && unzip -q endurance2027-*.zip && mv endurance2027-*/ endurance2027 && rm endurance2027-*.zip
```

## 4. Prepara la demo (un comando)

Nella console Bash:

```bash
cd ~/endurance2027 && bash demo/prepara_demo.sh
```

Lo script (2–3 minuti):

- crea l'ambiente Python in `~/.virtualenvs/endurance-demo` e installa le librerie;
- crea il file `.env` della demo (da `demo/env.demo`) con una chiave segreta casuale e l'indirizzo `https://NOMEUTENTE.pythonanywhere.com`;
- crea il database con i dati di esempio;
- scrive il file WSGI della web app;
- alla fine **stampa i valori da inserire** nel passo 5.

Se usi un dominio diverso, passalo come argomento: `bash demo/prepara_demo.sh https://demo.tuodominio.it`.

## 5. Completa la scheda Web

Nella scheda **Web**, sulla tua web app (sostituisci `NOMEUTENTE`):

| Sezione | Campo | Valore |
|---|---|---|
| *Virtualenv* | path | `/home/NOMEUTENTE/.virtualenvs/endurance-demo` |
| *Static files* | URL | `/static/` |
| *Static files* | Directory | `/home/NOMEUTENTE/endurance2027/app/static` |
| *Security* | Force HTTPS | **Enabled** |

Poi premi il pulsante verde **Reload** in cima alla pagina e apri `https://NOMEUTENTE.pythonanywhere.com`.

Se lo script ha detto «File WSGI non trovato», apri il link *WSGI configuration file* della scheda Web, cancella tutto e incolla il testo che lo script ha stampato, poi *Save* e *Reload*.

## 6. Ripristino automatico ogni notte (consigliato)

Più commerciali usano la stessa demo: ogni notte conviene riportarla allo stato iniziale (catalogo, ordini e link di esempio; cancella pagine create, email, admin aggiunti e immagini caricate).

Scheda **Tasks** → *Scheduled tasks* → orario es. `03:00` (UTC) → comando:

```bash
cd ~/endurance2027 && ~/.virtualenvs/endurance-demo/bin/flask --app run demo-reset
```

L'account gratuito permette una sola attività giornaliera: basta questa. Si può anche ripristinare a mano in qualsiasi momento da *Admin → Admin → Ripristina dati demo*.

## 7. Mantenere la demo attiva

- Con l'account gratuito la web app va **rinnovata ogni 3 mesi**: PythonAnywhere manda un'email, basta entrare nella scheda **Web** e premere *Run until 3 months from today*.
- L'account gratuito non ha dominio personalizzato e ha risorse limitate: per una demo va benissimo. Per un dominio tipo `demo.endurance...` serve un piano a pagamento (*Hacker* o superiore) e la sezione *Web → Add a new web app* con il proprio dominio.

## Aggiornare la demo alla versione più recente

Strada A (GitHub):

```bash
cd ~/endurance2027 && git pull && bash demo/prepara_demo.sh
```

Strada B (ZIP): carica il nuovo ZIP, sostituisci la cartella **tenendo il file `.env`**, poi rilancia `bash demo/prepara_demo.sh`.

Infine **Reload** nella scheda Web. Lo script non tocca `.env` se esiste già, ma riporta i dati della demo allo stato iniziale.

## Personalizzare

Tutto si cambia nel file `~/endurance2027/.env` (scheda **Files**, poi *Reload* nella scheda Web):

- `DEMO_USER` / `DEMO_PASS` – accesso all'admin della demo (dopo la modifica lancia il comando di ripristino del passo 6);
- `SITE_NAME`, `COMPANY_NAME` – nome mostrato nel sito;
- `GOOGLE_CALENDAR_BOOKING_URL=https://calendar.google.com/calendar/appointments/schedules/...` – per mostrare **il vero calendario** di un commerciale al posto di quello simulato (le prenotazioni arrivano davvero su Google Calendar!);
- logo e immagini: carica i file in `app/static/img/` con i nomi indicati nel README principale (`logo.svg`, `hero.jpg`, ...).

## Problemi frequenti

| Sintomo | Soluzione |
|---|---|
| «Something went wrong :-(» | Scheda **Web** → *Log files* → *Error log*: l'ultima riga dice cosa manca. Spesso è il *Virtualenv* non impostato o il file WSGI non salvato. |
| Sito senza grafica (testo nudo) | Manca la riga *Static files* del passo 5, o il percorso è sbagliato. Dopo la correzione: *Reload*. |
| «Troppi tentativi falliti» al login admin | 5 password sbagliate in 15 minuti dallo stesso indirizzo: attendi o premi *Reload*. |
| Modifiche al `.env` non visibili | Serve *Reload* nella scheda Web. |
| Demo «sporca» dopo una presentazione | *Admin → Admin → Ripristina dati demo*. |

> **Attenzione:** la cartella `demo/` e `DEMO_MODE=1` servono solo per la demo. Sul sito vero `DEMO_MODE` non va mai impostato: altrimenti i pagamenti non passerebbero da Stripe.
