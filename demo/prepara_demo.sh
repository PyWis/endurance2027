#!/usr/bin/env bash
# Prepara la VERSIONE DEMO su PythonAnywhere (o su qualsiasi server Linux).
# Uso, dalla cartella del progetto:   bash demo/prepara_demo.sh [https://indirizzo-del-sito]
# Si può rilanciare: aggiorna librerie e file WSGI, NON tocca .env se esiste già,
# ma riporta i dati della demo allo stato iniziale.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
USER_NAME="${USER:-$(whoami)}"
SITE_URL="${1:-https://${USER_NAME}.pythonanywhere.com}"
SITE_URL="${SITE_URL%/}"
VENV="$HOME/.virtualenvs/endurance-demo"
PY=""
for v in python3.13 python3.12 python3.11 python3.10 python3; do
  if command -v "$v" >/dev/null 2>&1; then PY="$v"; break; fi
done
[ -n "$PY" ] || { echo "Python 3 non trovato"; exit 1; }

echo "==> Progetto:   $ROOT"
echo "==> Sito:       $SITE_URL"
echo "==> Python:     $($PY --version)"

# 1. ambiente virtuale e librerie
if [ ! -x "$VENV/bin/python" ]; then
  echo "==> Creo l'ambiente virtuale in $VENV"
  "$PY" -m venv "$VENV"
fi
"$VENV/bin/pip" install --quiet --upgrade pip
"$VENV/bin/pip" install --quiet -r "$ROOT/requirements.txt"

# 2. configurazione .env (solo se manca)
if [ -f "$ROOT/.env" ]; then
  echo "==> .env esiste già: lo lascio com'è"
  grep -q '^DEMO_MODE=1' "$ROOT/.env" || echo "!!  ATTENZIONE: nel .env esistente manca DEMO_MODE=1 (non è una demo)"
else
  SECRET="$("$VENV/bin/python" -c 'import secrets; print(secrets.token_hex(32))')"
  sed -e "s|__SECRET__|$SECRET|" -e "s|__SITE_URL__|$SITE_URL|" "$ROOT/demo/env.demo" > "$ROOT/.env"
  echo "==> Creato .env della demo"
fi

# 3. database con i dati di esempio
cd "$ROOT"
"$VENV/bin/flask" --app run demo-reset

# 4. file WSGI di PythonAnywhere (se la web app è già stata creata)
WSGI="/var/www/$(echo "${SITE_URL#https://}" | sed -e 's|^http://||' -e 's|[.-]|_|g')_wsgi.py"
WSGI_CONTENT="import sys
path = '$ROOT'
if path not in sys.path:
    sys.path.insert(0, path)
from run import app as application  # noqa"
if [ -f "$WSGI" ]; then
  cp "$WSGI" "$WSGI.bak"
  printf '%s\n' "$WSGI_CONTENT" > "$WSGI"
  echo "==> Aggiornato $WSGI (copia del vecchio in .bak)"
else
  echo "==> File WSGI non trovato ($WSGI): incollalo a mano dalla scheda Web (vedi sotto)"
fi

cat <<INFO

=====================================================================
 Demo pronta. Ora nella scheda «Web» di PythonAnywhere imposta:

   Virtualenv:            $VENV
   Static files:  URL     /static/
                  Directory $ROOT/app/static
   Force HTTPS:           Enabled

 Contenuto del file WSGI (link «WSGI configuration file»):
$(printf '%s\n' "$WSGI_CONTENT" | sed 's/^/   /')

 Poi premi il pulsante verde «Reload».

 Sito:   $SITE_URL
 Admin:  $SITE_URL/admin   (demo@endurance.test / demo2027, vedi .env)

 Ripristino notturno (scheda «Tasks», attività giornaliera):
   cd $ROOT && $VENV/bin/flask --app run demo-reset
=====================================================================
INFO
