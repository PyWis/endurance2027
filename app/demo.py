"""Modalità demo (DEMO_MODE=1) per il reparto commerciale.

- Pagamenti simulati: al posto di Stripe c'è una pagina di pagamento finta, gli ordini
  vengono registrati come quelli veri.
- Email simulate: non parte nulla, le email finiscono in Admin → «Email (demo)».
- Calendario simulato al posto di Google Calendar (se GOOGLE_CALENDAR_BOOKING_URL è vuoto).
- Dati di esempio (pagine, prodotti, ordini, link) creati al primo avvio e ripristinabili
  con `flask --app run demo-reset` (es. ogni notte da un'attività pianificata).
"""
import os
import random
import secrets
from datetime import datetime, timedelta
from html import escape

from flask import (Blueprint, abort, current_app, flash, redirect, render_template,
                   request, session, url_for)

from .models import DemoMail, Order, Page, PayLink, Product, User, db, fmt_cents, get_item
from .orders import record_session

bp = Blueprint("demo", __name__, url_prefix="/demo")
PROMO_CODE, PROMO_PCT = "DEMO10", 10


# ---------- pagamento simulato ----------
def start_demo_checkout(item, cents, qmax, cancel_url, paylink):
    sid = "demo_" + secrets.token_hex(12)
    db.session.add(Order(stripe_session_id=sid, item_kind=item.item_kind, item_id=item.id,
                         item_name=item.name, unit_cents=cents, currency=current_app.config["CURRENCY"],
                         paylink_id=paylink.id if paylink else None))
    db.session.commit()
    carts = session.get("demo_carts", {})
    carts = dict(list(carts.items())[-9:])  # pochi carrelli per sessione, il cookie resta piccolo
    carts[sid] = {"cancel": cancel_url, "qmax": max(1, min(qmax, 20))}
    session["demo_carts"] = carts
    return url_for("demo.pay", sid=sid)


@bp.route("/pagamento/<sid>", methods=["GET", "POST"])
def pay(sid):
    order = Order.query.filter_by(stripe_session_id=sid).first_or_404()
    cart = session.get("demo_carts", {}).get(sid, {"cancel": url_for("public.home"), "qmax": 1})
    if order.status != "pending":
        return redirect(url_for("public.success", session_id=sid) if order.status == "paid" else cart["cancel"])
    link = db.session.get(PayLink, order.paylink_id) if order.paylink_id else None
    promo_ok = current_app.config["STRIPE_PROMO_CODES"] and not link
    if request.method == "POST":
        if request.form.get("action") == "cancel":
            order.status = "expired"
            db.session.commit()
            return redirect(cart["cancel"])
        email = request.form.get("email", "").strip().lower()
        name = request.form.get("name", "").strip()
        try:
            qty = min(cart["qmax"], max(1, int(request.form.get("qty") or 1)))
        except ValueError:
            qty = 1
        code = request.form.get("promo", "").strip().upper()
        if "@" not in email or not name:
            flash("Inserisci nome ed email (anche inventati).", "error")
        elif code and (not promo_ok or code != PROMO_CODE):
            flash(f"Codice non valido. Nella demo prova «{PROMO_CODE}».", "error")
        else:
            sub = order.unit_cents * qty
            total = sub - (sub * PROMO_PCT // 100 if code else 0)
            record_session({"id": sid, "status": "complete", "payment_status": "paid",
                            "amount_subtotal": sub, "amount_total": total,
                            "customer_details": {"email": email, "name": name}})
            return redirect(url_for("public.success", session_id=sid))
    return render_template("demo/pay.html", order=order, qmax=cart["qmax"], link=link,
                           promo_ok=promo_ok, promo_code=PROMO_CODE, promo_pct=PROMO_PCT,
                           email=link.customer_email if link else "")


# ---------- calendario simulato ----------
def demo_slots(days=8):
    """Prossimi giorni lavorativi con orari «liberi» (stabili per tutta la giornata)."""
    out, d = [], datetime.now().date()
    rnd = random.Random(d.toordinal())
    while len(out) < days:
        d += timedelta(days=1)
        if d.weekday() >= 5:
            continue
        hours = sorted(rnd.sample(["09:00", "09:30", "10:30", "11:00", "12:00", "14:30", "15:00",
                                   "16:00", "16:30", "17:30"], 4))
        out.append((d, hours))
    return out


GIORNI = ["lun", "mar", "mer", "gio", "ven", "sab", "dom"]
MESI = ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"]


@bp.app_template_filter("cents")
def cents_filter(c):
    return fmt_cents(c)


@bp.app_template_global("demo_slots")
def demo_slots_global():
    return demo_slots()


@bp.app_template_filter("giorno")
def giorno(d):
    return f"{GIORNI[d.weekday()]} {d.day} {MESI[d.month - 1]}"


@bp.route("/calendario", methods=["GET", "POST"])
def calendar():
    kind, _, iid = request.values.get("per", "").partition(":")
    item = get_item(kind, iid)
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        name = request.form.get("name", "").strip()
        slot = request.form.get("slot", "")
        if "@" not in email or not name or not slot:
            flash("Scegli un orario e inserisci nome ed email.", "error")
        else:
            what = f" per «{escape(item.name)}»" if item else ""
            send_demo_mail(email, f"Invito: call con {current_app.config['SITE_NAME']} – {slot}",
                           f"<p>Ciao {escape(name)},</p><p>la tua call{what} è confermata per "
                           f"<b>{escape(slot)}</b> (30 minuti, videochiamata Google Meet).</p>"
                           f"<p>Riceverai il link alla videochiamata e un promemoria prima dell'appuntamento.</p>")
            return render_template("demo/booked.html", item=item, slot=slot, email=email)
    return render_template("demo/calendar_page.html", item=item, slots=demo_slots())


def send_demo_mail(to, subject, html):
    db.session.add(DemoMail(to_email=to, subject=subject, html=html))
    db.session.commit()


# ---------- dati di esempio ----------
AREA_COLORS = {"business": ("#0a2540", "#1a5276"), "marketing": ("#e8757a", "#b8486d"),
               "tecnologia": ("#1a8a8a", "#0a2540"), "formazione": ("#133a5e", "#1a8a8a")}


def make_image(name, area, emoji):
    """Immagine SVG segnaposto (gradiente + emoji) salvata in uploads."""
    c1, c2 = AREA_COLORS[area]
    fname = f"demo-{area}-{secrets.token_hex(4)}.svg"
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 500" width="800" height="500">'
           f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c1}"/>'
           f'<stop offset="1" stop-color="{c2}"/></linearGradient></defs>'
           f'<rect width="800" height="500" fill="url(#g)"/>'
           f'<circle cx="650" cy="90" r="180" fill="#fff" opacity=".07"/>'
           f'<circle cx="120" cy="470" r="140" fill="#fff" opacity=".06"/>'
           f'<text x="400" y="250" font-size="150" text-anchor="middle" dominant-baseline="middle">{emoji}</text>'
           f'<text x="400" y="430" font-size="34" font-family="Montserrat,Arial,sans-serif" font-weight="700" '
           f'fill="#fff" text-anchor="middle">{escape(name)}</text></svg>')
    with open(os.path.join(current_app.config["UPLOAD_FOLDER"], fname), "w", encoding="utf-8") as f:
        f.write(svg)
    return fname


DESC = {
    "checkup": "Analisi completa di conti, processi e organizzazione in 2 settimane. Ricevi un report "
               "con le priorità e un piano d'azione a 90 giorni.",
    "ads": "Configurazione professionale di Google Ads: ricerca parole chiave, struttura campagne, "
           "monitoraggio conversioni e primo mese di ottimizzazione.",
    "sito": "Sito vetrina fino a 6 pagine, responsive, ottimizzato SEO e con modulo contatti. "
            "Prezzo di partenza: il preventivo finale si definisce in call.",
    "inhouse": "Giornate di formazione su misura nella tua sede, per gruppi fino a 15 persone. "
               "Programma concordato in call prima dell'acquisto.",
}

CATALOG = [
    # (area, kind, titolo, descrizione, prezzo, call, emoji, in evidenza, prodotti)
    ("business", "mono", "Check-up aziendale", DESC["checkup"], 49000, "optional", "📊", True, []),
    ("business", "multi", "Consulenza strategica",
     "Supporto di un consulente senior: dalla singola sessione al progetto completo.", None, "none", "🧭", False, [
         ("Sessione di consulenza 90'", "Una videochiamata per affrontare un tema specifico. Acquistabile in più sessioni.", 18000, "none", 5, "💬", False),
         ("Business plan completo", "Piano economico-finanziario a 3 anni, pronto per banche e investitori.", 190000, "required", 1, "📈", False),
         ("Controllo di gestione", "Impostazione di budget, KPI e reportistica mensile.", 240000, "required", 1, "🧮", False),
     ]),
    ("marketing", "multi", "Social media management",
     "Gestione dei tuoi canali social con piano editoriale, grafiche e report mensile.", None, "none", "📱", False, [
         ("Piano Starter", "2 canali, 8 post al mese, report mensile.", 39000, "none", 1, "🌱", False),
         ("Piano Growth", "3 canali, 12 post e 4 reel al mese, gestione community.", 79000, "optional", 1, "🚀", True),
         ("Piano Pro", "Tutti i canali, contenuti illimitati e campagne sponsorizzate.", 149000, "optional", 1, "🏆", False),
     ]),
    ("marketing", "mono", "Campagna Google Ads", DESC["ads"], 65000, "optional", "🎯", False, []),
    ("tecnologia", "mono", "Sito vetrina professionale", DESC["sito"], 129000, "required", "🖥️", True, []),
    ("tecnologia", "multi", "Automazioni e intelligenza artificiale",
     "Fai lavorare il software al posto tuo: meno attività ripetitive, più tempo per i clienti.", None, "none", "🤖", False, [
         ("Chatbot WhatsApp", "Assistente automatico per rispondere ai clienti 24/7.", 89000, "optional", 1, "💬", False),
         ("Automazione processi", "Colleghiamo i tuoi strumenti (CRM, email, fogli) con Make o Zapier.", 59000, "none", 1, "⚙️", False),
         ("Audit sicurezza IT", "Verifica di password, backup, accessi e dispositivi con report finale.", 75000, "required", 1, "🛡️", False),
     ]),
    ("formazione", "multi", "Corsi online",
     "Corsi pratici on demand con attestato. Acquista più posti per il tuo team.", None, "none", "🎓", False, [
         ("Excel avanzato", "Tabelle pivot, formule avanzate e dashboard. 8 ore di video.", 14900, "none", 10, "📗", True),
         ("Marketing digitale", "Dalla strategia agli strumenti: social, email, advertising. 10 ore.", 19900, "none", 10, "📣", False),
         ("Masterclass vendita B2B", "Tecniche di vendita consulenziale e gestione trattative. 6 ore.", 24900, "optional", 10, "🤝", False),
     ]),
    ("formazione", "mono", "Formazione aziendale in sede", DESC["inhouse"], 180000, "required", "🏫", False, []),
]

CUSTOMERS = [("Giulia Rossi", "giulia.rossi"), ("Marco Bianchi", "m.bianchi"), ("Sara Colombo", "sara.colombo"),
             ("Luca Ferrari", "luca.ferrari"), ("Elena Ricci", "e.ricci"), ("Davide Romano", "davide.romano"),
             ("Chiara Greco", "chiara.greco"), ("Paolo Marino", "p.marino"), ("Francesca Gallo", "f.gallo"),
             ("Andrea Conti", "andrea.conti"), ("Valentina Costa", "v.costa"), ("Matteo Fontana", "matteo.fontana")]


def seed_demo():
    """Crea admin demo, catalogo, ordini e link di pagamento di esempio."""
    cfg = current_app.config
    rnd = random.Random(2027)
    u = User(email=cfg["DEMO_USER"].lower(), is_superadmin=True, must_change=False)
    u.set_password(cfg["DEMO_PASS"])
    db.session.add(u)

    items = []
    for area, kind, title, desc, price, call, emoji, feat, prods in CATALOG:
        slug = "-".join(title.lower().replace("'", " ").split())
        p = Page(area=area, kind=kind, title=title, slug=slug, description=desc, columns=3,
                 price_cents=price, call_mode=call, featured=feat, enabled=True,
                 image=make_image(title, area, emoji) if kind == "mono" else None)
        for pos, (name, pdesc, cents, pcall, qmax, pemoji, pfeat) in enumerate(prods):
            p.products.append(Product(name=name, description=pdesc, price_cents=cents, call_mode=pcall,
                                      max_quantity=qmax, featured=pfeat, position=pos,
                                      image=make_image(name, area, pemoji)))
        db.session.add(p)
        items += [p] if kind == "mono" else p.products
    # una pagina in bozza (disattivata) per mostrare l'anteprima admin
    db.session.add(Page(area="formazione", kind="mono", title="Workshop leadership (bozza)",
                        slug="workshop-leadership", price_cents=59000, enabled=False,
                        description="Due giornate per capi reparto e team leader. In preparazione.",
                        image=make_image("Workshop leadership", "formazione", "🧑‍🏫")))
    db.session.flush()

    # ordini degli ultimi 60 giorni
    now = datetime.now()
    buyable = [i for i in items if i.call_mode != "required"]
    for n in range(34):
        it = rnd.choice(buyable)
        name, mail = rnd.choice(CUSTOMERS)
        created = now - timedelta(days=rnd.randint(0, 60), hours=rnd.randint(0, 10), minutes=rnd.randint(0, 59))
        qty = rnd.choice([1, 1, 1, 2, 3]) if it.max_quantity > 1 else 1
        status = rnd.choices(["paid", "pending", "expired"], [8, 1, 1])[0]
        disc = status == "paid" and rnd.random() < .15
        total = it.price_cents * qty * (90 if disc else 100) // 100
        db.session.add(Order(stripe_session_id="demo_seed_%03d" % n, status=status, item_kind=it.item_kind,
                             item_id=it.id, item_name=it.name, unit_cents=it.price_cents, quantity=qty,
                             amount_cents=total if status == "paid" else None,
                             customer_email=f"{mail}@example.com" if status == "paid" else "",
                             customer_name=name if status == "paid" else "", email_sent=status == "paid",
                             created_at=created, paid_at=created + timedelta(minutes=3) if status == "paid" else None))

    # link di pagamento dopo la call (uno pagato, uno attivo, uno scaduto)
    required = [i for i in items if i.call_mode == "required"]
    for k, (days_ago, valid, paid) in enumerate([(12, 7, True), (1, 7, False), (20, 7, False)]):
        it = required[k % len(required)]
        name, mail = CUSTOMERS[k + 3]
        created = now - timedelta(days=days_ago)
        cents = it.price_cents * (85 if k == 0 else 100) // 100
        link = PayLink(token=secrets.token_urlsafe(24), item_kind=it.item_kind, item_id=it.id, item_name=it.name,
                       amount_cents=cents, customer_email=f"{mail}@example.com", created_by=cfg["DEMO_USER"],
                       note="Prezzo concordato in call." if k == 0 else "", created_at=created,
                       expires_at=created + timedelta(days=valid),
                       paid_at=created + timedelta(days=2) if paid else None)
        db.session.add(link)
        if paid:
            db.session.flush()
            db.session.add(Order(stripe_session_id=f"demo_seed_link_{k}", status="paid", item_kind=it.item_kind,
                                 item_id=it.id, item_name=it.name, unit_cents=cents, amount_cents=cents,
                                 customer_email=f"{mail}@example.com", customer_name=name, paylink_id=link.id,
                                 email_sent=True, created_at=link.paid_at, paid_at=link.paid_at))
    db.session.commit()


def reset_demo():
    """Cancella tutto (database e immagini caricate) e ricrea i dati di esempio."""
    folder = current_app.config["UPLOAD_FOLDER"]
    for f in os.listdir(folder):
        if f != ".gitkeep":
            try:
                os.remove(os.path.join(folder, f))
            except OSError:
                pass
    db.session.remove()
    db.drop_all()
    db.create_all()
    seed_demo()


def ensure_demo_data():
    if not User.query.first() and not Page.query.first():
        seed_demo()


def demo_mails():
    return DemoMail.query.order_by(DemoMail.id.desc()).limit(200).all()

