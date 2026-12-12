# Manuale Rapido per lo Staff - Lotteria del Baretto

Benvenuti! Questa guida spiega in 2 minuti come gestire la lotteria del bar dal telefono del bancone.

## Come funziona (in 3 passi)
1. Il cliente fa una consumazione e riceve un **QR Code monouso**.
2. Il cliente inquadra il QR Code con la fotocamera: si apre Telegram e riceve subito **1 biglietto** nell'urna.
3. All'estrazione il sistema pesca un vincitore: ha **3 minuti di tempo** per venire al bancone e riscattare il premio.

## Comandi Rapidi per il Barista
Apri la chat del bot **Lotteria del Baretto** sul dispositivo del banco:

* **`/qr`** -> Genera subito l'immagine di un **QR Code valido 1 sola volta** da mostrare o stampare al cliente. (Scrivi `/qr 2` per dare 2 biglietti).
* **`/stato`** -> Mostra quanti partecipanti e quanti biglietti totali ci sono nell'urna.
* **`/estrai Nome Premio`** -> Estrae il vincitore, azzera l'urna e fa partire il timer di 3 minuti (es. `/estrai Caffe Gratis`).

## Come convalidare la vincita al banco
1. Il cliente vincitore viene al bancone entro **3 minuti** mostrando il messaggio **HAI VINTO!**.
2. Il cliente (o tu davanti a lui) preme il pulsante **CONVALIDA AL BANCO**.
3. Compare la conferma verde **PREMIO CONVALIDATO!** su entrambi i telefoni.
4. Se passano 3 minuti senza convalida, il premio scade in automatico e puoi rifare **`/estrai`**.

## Se il bot non risponde
Controlla che il telefono server del bar sia acceso, connesso al Wi-Fi e con Termux aperto (se fermo su `$`, scrivi `python lotteria_bar.py` e premi Invio).

## Comandi Extra Utili
* **`/classifica`** -> Mostra i 10 clienti con piu biglietti accumulati nel turno attuale.
* **`/vincitori`** -> Mostra lo storico degli ultimi 10 premi estratti e se sono stati ritirati (`CLAIMED`) o scaduti (`EXPIRED`).
* **`/reset`** -> Azzera manualmente l'urna riportando a zero tutti i biglietti attivi (utile per iniziare una nuova giornata/serata da zero senza estrarre).
