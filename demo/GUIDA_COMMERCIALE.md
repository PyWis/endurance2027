# Guida alla demo per il reparto commerciale

Indirizzo della demo: `https://NOMEUTENTE.pythonanywhere.com` (chiedi il link a chi l'ha pubblicata)
Area riservata: aggiungi `/admin` all'indirizzo · accesso **demo@endurance.test** / **demo2027**

Nella demo **non si paga e non parte nessuna email**: usa pure dati inventati (`mario@example.com`). Se qualcosa resta «sporco» dopo una presentazione: *Admin → Admin → Ripristina dati demo* (si ripristina comunque da sola ogni notte).

---

## Percorso consigliato (10 minuti)

### 1. Il sito visto dal cliente (3 min)

1. **Home**: quattro aree (Business, Marketing, Tecnologia, Formazione) e le proposte «In evidenza», scelte dall'admin con una spunta.
2. **Business → Check-up aziendale**: pagina di un singolo prodotto con prezzo chiaro e due strade, *Paga ora* oppure *Prenota una call (facoltativa)*.
3. **Marketing → Social media management**: pagina con più prodotti affiancati (pacchetti Starter / Growth / Pro).

### 2. Acquisto online (2 min)

1. Su *Check-up aziendale* premi **Paga ora**.
2. Compila nome ed email inventati e, come codice promozionale, scrivi **DEMO10** (−10%).
3. Premi **Paga (simulato)** → pagina «Grazie» con il riepilogo e l'invito a prenotare la call.

> Da dire: nel sito vero qui si apre il **checkout di Stripe** (carte, Apple Pay, Google Pay), il cliente riceve la ricevuta di Stripe più la nostra conferma d'ordine.

Per mostrare la **quantità**: *Formazione → Corsi online → Excel avanzato* → si possono comprare più posti per il team.

### 3. Vendita con call (3 min) – il punto forte per i servizi su misura

1. **Tecnologia → Sito vetrina professionale**: non c'è *Paga ora*, solo **Prenota la call per acquistare**.
2. Scegli giorno e ora, inserisci nome ed email → call confermata.
   > Nel sito vero è il **calendario Google** del consulente (anche uno diverso per ogni area).
3. Dopo la call il commerciale entra in **Admin → Link pagamento**:
   - sceglie il prodotto, scrive l'**email del cliente** e il **prezzo concordato** (es. 1.100 invece di 1.290), lascia la spunta «invia»;
   - premi **Crea link**.
4. Apri **Admin → Email (demo)**: c'è l'email che riceverebbe il cliente con il link personale. Cliccalo → il cliente paga il prezzo concordato, con l'email già compilata.
5. In **Link pagamento** il link risulta *pagato*; i link hanno una scadenza e si possono annullare.

### 4. Il pannello di gestione (2 min)

- **Ordini**: registro di tutti gli acquisti con filtro (pagati / in attesa / scaduti), incasso totale ed **export Excel (CSV)**.
- **Pagine**: crea una pagina nuova in un minuto (titolo, area, prezzo, immagine) → compare subito nel menu. *Duplica* per creare varianti; le pagine disattivate si vedono in anteprima (es. «Workshop leadership (bozza)»).
- Per ogni prodotto si sceglie: nessuna call / call facoltativa / call obbligatoria, quantità massima, scadenza (es. offerte a tempo), «in evidenza».
- **Home & SEO**: testi della home e anteprima per i social, senza toccare codice.
- **Admin**: si aggiungono colleghi; ricevono la password via email (nella demo la trovi in *Email (demo)*).

---

## Domande frequenti dei clienti

| Domanda | Risposta |
|---|---|
| I pagamenti sono sicuri? | Sì, passano da **Stripe**: i dati della carta non toccano mai il nostro sito. |
| Posso fare sconti? | Sì: codici promozionali gestiti su Stripe, oppure prezzo personalizzato con il link di pagamento dopo la call. |
| Le call dove finiscono? | Nel **Google Calendar** del consulente, con link Google Meet automatico. |
| Le email chi le manda? | Il sito, tramite **Brevo**: conferma d'ordine, link di pagamento, accessi admin. |
| Posso vedere le vendite in Excel? | Sì, export CSV dagli *Ordini*. |
| E la privacy / i cookie? | Pagine privacy, cookie e termini già presenti (da far verificare a un consulente); il calendario Google si carica solo se il cliente lo richiede. |
