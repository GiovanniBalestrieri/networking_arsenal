# Livello 2: I server

[English](README.md) | **Italiano**

![Un portatile raggiunge un server frontend, che passa le richieste API a un backend](../../assets/level-2.svg)

## Lezione

Un server è un programma che attende richieste su una porta. L'indirizzo IP sceglie
la macchina e la porta sceglie il programma.

| Porta | Servizio |
|---|---|
| 22 | SSH |
| 53 | DNS |
| 80 | HTTP |
| 443 | HTTPS |
| 3389 | Desktop remoto (RDP) |

Il **frontend** serve le pagine che vedi. Il **backend** esegue la logica e legge i
dati. Il portatile parla con il frontend, che passa al backend le richieste come
`/api/orders`. Un programma che fa questo lavoro, come nginx, si chiama reverse
proxy.

I messaggi di errore ti dicono fin dove è arrivata una richiesta:

| Vedi | Significato |
|---|---|
| `Connection refused` | La macchina ha risposto, ma nessun programma ascolta su quella porta |
| `Connection timed out` | Nessuna risposta: macchina spenta, firewall o sovraccarico |
| `404` | Il server web funziona, ma quella pagina non esiste |
| `502` | Il frontend funziona, ma non ha avuto una risposta valida dal backend |

## Prova

Sulla seconda macchina, avvia un piccolo server web in una cartella vuota:

```bash
mkdir -p ~/demo && cd ~/demo
echo "funziona" > index.html
python3 -m http.server 8000
```

Dal portatile:

```bash
curl -i http://192.168.1.30:8000/           # pagina e codice di stato
curl -i http://192.168.1.30:8000/missing    # 404
nmap -p 22,80,8000 192.168.1.30             # porte aperte
```

Ferma il server con Ctrl+C, esegui di nuovo `curl` e leggi il nuovo errore.

Su un server che gestisci, questi comandi mostrano che cosa è attivo e perché si è
guastato:

```bash
ss -tln                         # porte in ascolto
systemctl status nginx          # stato di un servizio
journalctl -u nginx -n 30       # le sue ultime 30 righe di log
```

## Esercizi

1. La pagina iniziale si carica, ma ogni richiesta a `/api/` restituisce 502. Quale
   macchina controlli per prima?
2. Sul backend `ss -tln` mostra `127.0.0.1:8000`. Il frontend è su un'altra
   macchina e riceve `Connection refused`. Perché?
3. Il router deve inoltrare verso internet la porta del backend?

<details>
<summary>Risposte</summary>

1. Il backend. Il frontend ti ha risposto, quindi funziona. Controlla il servizio
   del backend e il suo log.
2. `127.0.0.1` accetta connessioni solo dalla stessa macchina. Il backend deve
   ascoltare sul suo indirizzo di rete.
3. No. Ai visitatori serve solo il frontend. Fai in modo che il backend sia
   raggiungibile dal frontend e blocca il resto.

</details>

## Superi il livello quando sai

- [ ] Spiegare la differenza tra connessione rifiutata, tempo scaduto, 404 e 502
- [ ] Elencare le porte in ascolto su un server
- [ ] Trovare il servizio guasto tra un frontend e un backend

Prosegui con la [sicurezza, livello 2](../../security/level-2/README.it.md), poi con
il [livello 3](../level-3/README.it.md).
