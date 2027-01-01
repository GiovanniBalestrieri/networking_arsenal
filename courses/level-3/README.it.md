# Livello 3: Reti più grandi

[English](README.md) | **Italiano**

![Due router, ciascuno con una rete cablata e una Wi-Fi, uniti da un collegamento dorsale](../../assets/level-3.svg)

## Lezione

Qui ogni router ha una rete cablata, una rete Wi-Fi e un collegamento con l'altro
router. In tutto sono cinque reti private:

| Rete | Posizione |
|---|---|
| `192.168.10.0/24` | Router A, cablata |
| `192.168.11.0/24` | Router A, Wi-Fi |
| `192.168.20.0/24` | Router B, cablata |
| `192.168.21.0/24` | Router B, Wi-Fi |
| `10.0.0.0/30` | Collegamento tra i router |

Un router sceglie la rotta più specifica che corrisponde alla destinazione. Al
router A serve una rotta che dica "`192.168.20.0/24` si trova dietro `10.0.0.2`".
Senza, il router A usa la rotta predefinita e manda il pacchetto al provider
internet, dove va perso. Al router B serve una rotta per il ritorno, altrimenti le
risposte non arrivano.

Molti router domestici nascondono le loro macchine dietro un solo indirizzo (NAT).
Due di questi in fila, il cosiddetto doppio NAT, lasciano uscire le macchine ma
bloccano le connessioni in entrata. Per estendere il Wi-Fi senza creare una seconda
rete, imposta il nuovo dispositivo come access point.

## Mappa una rete sconosciuta

Segui questo ordine e disegna mentre procedi:

```bash
ip -br addr                            # la tua rete
ip route                               # il tuo gateway
./diagnostics/ethernet/nosudo-debug.sh # i vicini nella tua rete
traceroute 192.168.20.30               # i router lungo il percorso
nmap -sn 192.168.20.0/24               # le macchine di un'altra rete
nmap 192.168.20.30                     # i servizi di una macchina
```

Ogni riga di `traceroute` prima della destinazione è un router. L'ultimo che
risponde indica il punto da esaminare. Sul posto, aggiungi cavi e porte seguendo
la [guida per tracciare i cavi](../../diagnostics/ethernet/README.md#tracing-a-cable)
(in inglese).

## Confronta Ethernet e Wi-Fi

| | Ethernet | Wi-Fi |
|---|---|---|
| Mezzo | Un cavo per macchina | Aria condivisa |
| Guasto comune | Cavo o porta difettosi | Segnale debole, canale affollato |
| Primo controllo | `cable-watch.sh` | `wifi-check.sh` |
| Adatto a | Server, computer fissi, access point | Portatili, telefoni |

## Esercizi

1. Un portatile in `192.168.11.0/24` apre il server web `192.168.20.30`. Quanti
   router attraversa il pacchetto?
2. `traceroute 192.168.21.60` mostra `192.168.11.1`, poi il router del provider, poi
   asterischi. Che cosa non va?
3. I portatili sul Wi-Fi del router B raggiungono internet, ma le macchine del
   router A non riescono ad aprire connessioni verso di loro. Indica due cause
   possibili.

<details>
<summary>Risposte</summary>

1. Due: il router A, poi il router B.
2. Il router A non ha una rotta per `192.168.21.0/24`, quindi usa quella predefinita
   verso internet.
3. Il router B usa il NAT, oppure al router A manca la rotta. Anche un firewall sul
   router B o sui portatili può bloccarle.

</details>

## Superi il livello quando sai

- [ ] Disegnare una rete mai vista prima usando gli strumenti del terminale
- [ ] Trovare il router che perde un pacchetto
- [ ] Scegliere tra un router e un access point

Prosegui con la [sicurezza, livello 3](../../security/level-3/README.it.md).
