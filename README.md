# Lotteria del Baretto - Bot Telegram su Android (Termux)

Sistema completo di **lotteria istantanea per bar e locali** basato su Telegram, QR Code monouso e database SQLite locale, progettato per girare 24/7 su uno smartphone Android dedicato tramite **Termux**.

## Stack Tecnologico e Tools Utilizzati
* **Server:** Smartphone Android dedicato + **Termux** + `termux-wake-lock`
* **Gestione Remota:** OpenSSH (`sshd` porta `8022`) + `scp`
* **Linguaggio:** Python 3
* **Librerie:** `python-telegram-bot[job-queue]`, `qrcode`, `Pillow`, `sqlite3`

## Legenda Comandi Telegram

### Comandi Pubblici (Clienti e Staff)
* `/start` - Avvia il bot, registra il cliente e mostra il saldo dei biglietti attivi.
* `/start <CODICE>` - Attivato dal QR Code: riscatta un codice monouso e accredita i biglietti.
* `/id` - Restituisce l'ID numerico Telegram dell'utente (per configurare `ADMIN_ID`).

### Comandi Amministratore (Solo `ADMIN_ID` - Bancone)
* `/qr [biglietti]` - Genera e invia l'immagine PNG del QR Code monouso (es. `/qr` oppure `/qr 2`).
* `/genera [qty] [biglietti]` - Genera in blocco piu codici alfanumerici monouso (es. `/genera 5 1`).
* `/stato` - Mostra partecipanti attivi, biglietti totali nell'urna e codici non ancora riscattati.
* `/estrai [premio]` - Estrae un vincitore pesato sui biglietti, azzera l'urna e avvia il timer di 3 minuti (es. `/estrai Caffe Gratis`).

## Installazione su Android (Termux)

1. Installa **Termux** (da F-Droid/GitHub), imposta **Batteria -> Nessuna restrizione** nelle impostazioni Android e attiva il wake-lock:
   `termux-wake-lock`

2. Installa Python e le librerie necessarie su Termux:
   `pkg update && pkg upgrade -y`
   `pkg install python python-pillow openssh -y`
   `pip install "python-telegram-bot[job-queue]" qrcode`

3. Crea un bot su **@BotFather** (`/newbot`), copia il token, configura `.env` partendo da `.env.example` e avvia:
   `python lotteria_bar.py`

## Documentazione per il Personale
Consulta la guida operativa per i baristi: **[Manuale Staff Bar](MANUALE_STAFF_BAR.md)**

## Nuovi Comandi (v1.1) & Avvio Automatico
* `/classifica` - (Pubblico) Mostra la Top 10 dei partecipanti con piu biglietti attivi.
* `/vincitori` - (Solo Admin) Mostra lo storico delle ultime 10 estrazioni con esito (`CLAIMED` / `EXPIRED`).
* **Termux:Boot:** Inserire lo script di avvio in `~/.termux/boot/start-lotteria.sh` con `termux-wake-lock` e `nohup python lotteria_bar.py &` per riavvio automatico 24/7.

## Aggiornamento v1.2 — Multi-Admin & Reset Manuale
* **Multi-Admin:** Nel file `.env` e possibile inserire piu ID separati da virgola (`ADMIN_ID="ID1,ID2"`). Il primo ID riceve le notifiche di convalida al banco.
* `/reset` - (Solo Admin) Azzera manualmente tutti i biglietti attivi nell'urna senza effettuare un'estrazione.
