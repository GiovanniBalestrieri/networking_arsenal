# Sicurezza, livello 2: Proteggi un server

[English](README.md) | **Italiano**

**Situazione:** il frontend e il backend del
[livello 2 del corso](../../courses/level-2/README.it.md). Qualcuno continua a provare
password sul server.

## Verifica

Esamina il server dal portatile:

```bash
nmap -sV 192.168.1.30       # porte aperte e versioni dei programmi
```

Per ogni porta chiediti a chi serve, se cifra il traffico e se quella versione
riceve ancora aggiornamenti di sicurezza.

Poi leggi i tentativi di accesso sul server:

```bash
sudo journalctl -u ssh --since today | grep "Failed password"
```

Contali per indirizzo:

```bash
sudo journalctl -u ssh --since today | grep "Failed password" |
  grep -oE 'from [0-9.]+' | sort | uniq -c | sort -rn | head
```

Un solo indirizzo con molti errori indica un attacco che prova le password. Prima
di bloccarlo, controlla che non sia un collega o un tuo backup automatico.

## Che cosa cambiare

| Dove | Rivedi | Motivo |
|---|---|---|
| SSH | L'accesso con chiave; poi disattiva le password | Nessuno può indovinare una chiave |
| SSH | L'accesso di root e l'elenco degli utenti ammessi | Meno account da attaccare |
| SSH | L'accesso solo da una VPN o da reti note | Nasconde il servizio agli scanner |
| Firewall | Rifiutare le connessioni in entrata, poi aprire le porte necessarie | Il backend resta privato |
| Fail2ban | I limiti per gli accessi falliti e la durata del blocco | Rallenta i tentativi |
| Fail2ban | La jail `recidive` | Blocca molto più a lungo i recidivi |
| Nginx | HTTPS e il suo rinnovo | Protegge accessi e dati in transito |
| Nginx | La versione mostrata e i siti non usati | Dà meno informazioni a chi attacca |

> [!WARNING]
> Tieni aperta una sessione SSH mentre cambi le impostazioni di SSH o del firewall e
> prova l'accesso da un secondo terminale. Prima aggiungi il tuo indirizzo
> all'elenco degli indirizzi ignorati da Fail2ban.

## Esercizi

1. Un indirizzo torna un'ora dopo ogni blocco. Quale funzione di Fail2ban aiuta?
2. `nmap` mostra aperta la porta 23. Perché è importante?

<details>
<summary>Risposte</summary>

1. La jail `recidive`. Legge il log di Fail2ban e blocca gli indirizzi che
   continuano a tornare.
2. La porta 23 è quella di Telnet, che invia le password senza cifrarle.
   Sostituiscilo con SSH.

</details>

## Superi il livello quando sai

- [ ] Giustificare ogni porta aperta sul tuo server
- [ ] Trovare l'indirizzo con più accessi falliti
- [ ] Descrivere un ordine sicuro per cambiare le impostazioni di SSH
