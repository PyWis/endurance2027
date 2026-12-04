# Pubblicare Endurance 2027 su Hostinger con Docker

Il progetto contiene tutto il necessario per girare in Docker su una **VPS Hostinger** (anche su qualsiasi altra VPS Linux):

| File | A cosa serve |
|---|---|
| `Dockerfile` | immagine dell'app (Python 3.12 + gunicorn, utente senza privilegi) |
| `docker-compose.yml` | 3 servizi: `app` (il sito), `scheduler` (backup notturno), `caddy` (HTTPS automatico) |
| `Caddyfile` | certificato Let's Encrypt per il tuo dominio e redirect `www` → dominio |
| `docker/scheduler.sh` | ogni notte esegue il backup del database (e, in demo, ripristina i dati di esempio) |

> Serve una **VPS** (piano *KVM*). L'hosting condiviso / web hosting di Hostinger non supporta Docker.

I dati restano nei volumi Docker anche quando aggiorni o ricrei i container:

- `data` → database SQLite e backup (`/app/instance`)
- `uploads` → immagini caricate dall'admin
- `caddy_data` → certificati HTTPS

---

## 1. Prepara la VPS

1. Nel pannello Hostinger (hPanel) → **VPS** → *Sistema operativo* → scegli il modello **Ubuntu 24.04 with Docker** (oppure installa Docker a mano: `curl -fsSL https://get.docker.com | sh`).
   *Non* usare il modello con Traefik o altri proxy già installati: occuperebbero le porte 80/443 che servono a Caddy.
2. Annota l'**indirizzo IP** della VPS.
3. Nella gestione DNS del dominio crea due record:
   - `A` · nome `@` · valore = IP della VPS
   - `A` · nome `www` · valore = IP della VPS

   Aspetta che il DNS si propaghi (di solito pochi minuti, a volte qualche ora): Caddy chiede il certificato solo quando il dominio punta già alla VPS.
4. Se hai attivato il firewall di Hostinger, apri le porte **22, 80, 443** (TCP) e **443 UDP**.

## 2. Scarica il progetto sulla VPS

Collegati in SSH (hPanel → VPS → *Accesso SSH*):

```bash
ssh root@IP_DELLA_VPS
```

Il repository è privato: crea su GitHub un *Personal access token* (Settings → Developer settings → Fine-grained tokens, permesso *Contents: Read-only* sul solo repository) e clona:

```bash
git clone https://github.com/PyWis/endurance2027.git /opt/endurance2027
cd /opt/endurance2027
```

(git chiede utente e password: come password incolla il token.)

## 3. Configura `.env`

```bash
cp .env.example .env
nano .env
```

Valori obbligatori:

| Variabile | Esempio |
|---|---|
| `DOMAIN` | `endurance2027.it` (senza `https://`) |
| `SITE_URL` | `https://endurance2027.it` |
| `SECRET_KEY` | genera con `python3 -c "import secrets; print(secrets.token_hex(32))"` |
| `ADMIN_PATH` | un percorso segreto, es. `/gestione-a8f3k1` |
| `BASE_USER` / `BASE_PASS` | superadmin iniziale (al primo accesso chiede di cambiarli) |
| `STRIPE_*`, `BREVO_*`, `GOOGLE_CALENDAR_*`, `COMPANY_*` | come descritto nel `README.md` |

`TRUST_PROXY` è già impostato a `1` dal `docker-compose.yml`: non serve toccarlo.

**Versione demo** per il reparto commerciale: invece di `.env.example` parti da `demo/env.demo`, sostituisci `__SECRET__` e `__SITE_URL__` e aggiungi `DOMAIN=...`. Lo scheduler ripristinerà da solo i dati di esempio ogni notte.

## 4. Avvia

```bash
docker compose up -d --build
```

Controlla che tutto sia partito:

```bash
docker compose ps
```

```bash
docker compose logs -f caddy
```

Quando nei log di Caddy compare `certificate obtained successfully`, il sito è online su `https://DOMINIO` e l'admin su `https://DOMINIO/ADMIN_PATH`.

## 5. Stripe webhook

Su Stripe → *Sviluppatori → Webhook* crea l'endpoint `https://DOMINIO/stripe/webhook` con gli eventi `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `checkout.session.expired`, copia la chiave `whsec_...` in `STRIPE_WEBHOOK_SECRET` dentro `.env` e riavvia:

```bash
docker compose up -d
```

---

## Operazioni quotidiane

Aggiornare il sito dopo una modifica su GitHub:

```bash
cd /opt/endurance2027 && git pull && docker compose up -d --build
```

Dopo aver modificato `.env` (basta ricreare i container, i dati restano):

```bash
docker compose up -d
```

Log del sito:

```bash
docker compose logs -f app
```

Backup manuale (quello automatico gira ogni notte alle `NIGHTLY_AT`, default 03:15, e tiene gli ultimi `BACKUP_KEEP`):

```bash
docker compose exec app flask --app run backup
```

Copiare backup e immagini fuori dal server (da eseguire sulla VPS; poi scarica `/root/endurance-backup.tar.gz` con scp o SFTP):

```bash
docker run --rm -v endurance2027_data:/data -v endurance2027_uploads:/uploads -v /root:/out alpine tar czf /out/endurance-backup.tar.gz /data /uploads
```

Consigliato anche lo **snapshot/backup automatico della VPS** dal pannello Hostinger.

Immagini della grafica (`logo`, `hero`, `favicon`...): vanno in `app/static/img/` nel repository, poi `git pull && docker compose up -d --build`.

## Problemi comuni

- **Caddy non ottiene il certificato**: il dominio non punta ancora all'IP della VPS, oppure le porte 80/443 sono chiuse o occupate (`ss -tlnp | grep -E ':80|:443'`).
- **Errore «imposta DOMAIN nel file .env»**: manca `DOMAIN` in `.env`.
- **Il login admin fallisce subito / cookie non salvato**: `SITE_URL` deve iniziare con `https://` ed essere esattamente il dominio usato nel browser.
- **Usi già un altro reverse proxy** (Nginx, Traefik, il pannello di Hostinger): rimuovi il servizio `caddy` da `docker-compose.yml` e punta il tuo proxy a `127.0.0.1:8000`, passando le intestazioni `X-Forwarded-For` e `X-Forwarded-Proto`.
