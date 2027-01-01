# Sicurezza, livello 3: Resisti a un sovraccarico

[English](README.md) | **Italiano**

![Le richieste di molti client riempiono un server; i limiti sul proxy lo mantengono disponibile](../../assets/overload.svg)

**Situazione:** il tuo sito non risponde più. Il server è acceso e nessuno ha
cambiato nulla. Potrebbe essere un attacco denial of service (DoS): più richieste o
connessioni di quante il server possa gestire.

## Verifica

Usa il server dimostrativo del [livello 2 del corso](../../courses/level-2/README.it.md)
su una macchina di tua proprietà, nella tua rete locale. `ab` si trova nel pacchetto
`apache2-utils`. Comincia con poco:

```bash
ab -n 200 -c 10 http://192.168.1.30:8000/
```

Ripeti con 20 e poi 40 richieste simultanee (`-c`) e annota quando le risposte
rallentano. Fermati se altre persone usano la rete. I provider cloud e di hosting
spesso vietano i test di carico, quindi falli solo in casa.

Durante la prova, osserva il server:

```bash
ss -s                          # connessioni totali
uptime                         # carico
ss -Htn state established | awk '{print $4}' | sed 's/:[0-9]*$//' |
  sort | uniq -c | sort -rn | head
```

L'ultimo comando elenca gli indirizzi remoti. Molte connessioni da un solo indirizzo
indicano un unico client; molti indirizzi indicano un attacco distribuito o una
pagina molto visitata.

## Reagisci

1. Conferma la causa: sovraccarico, servizio bloccato, disco pieno o collegamento
   guasto.
2. Salva i log e l'ora di inizio.
3. Se gli indirizzi sono pochi, limita o blocca l'origine.
4. Se è piena la linea stessa, chiama il provider. Il tuo server non può risolverlo.
5. Scrivi che cosa è successo e che cosa hai cambiato.

## Che cosa cambiare

| Dove | Rivedi | Motivo |
|---|---|---|
| Nginx | Le richieste e le connessioni ammesse per client | Un solo client non può occupare tutto il server |
| Nginx | I timeout per i client lenti | Libera le connessioni tenute aperte apposta |
| Nginx | La cache delle pagine che cambiano di rado | Meno lavoro per ogni visita |
| Firewall | Le nuove connessioni ammesse per indirizzo | Ferma presto gli attacchi semplici |
| Fail2ban | Una regola che legge il log dei limiti del proxy | Blocca i client che superano spesso il limite |
| Rete | Reti separate per server, personale e ospiti | Un problema in una rete resta lì |
| Provider | Protezione DDoS o una CDN | Assorbe più traffico di quanto regga la tua linea |
| Squadra | Monitoraggio e un avviso | Lo scopri prima dei tuoi utenti |

Spesso i visitatori di uno stesso ufficio condividono un indirizzo. Tienine conto
quando imposti i limiti.

## Superi il livello quando sai

- [ ] Distinguere un sovraccarico da un servizio bloccato
- [ ] Dire con quale carico rallenta il tuo server dimostrativo
- [ ] Scegliere quali limiti spettano a nginx, al firewall e al provider
