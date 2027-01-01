# Livello 1: La tua prima rete

[English](README.md) | **Italiano**

![Un portatile e un computer fisso collegati, tramite uno switch, a un router e a internet](../../assets/level-1.svg)

## Lezione

| Dispositivo | Compito |
|---|---|
| Switch | Collega le macchine della stessa rete |
| Router | Fa passare il traffico tra la tua rete e le altre |
| Gateway | L'indirizzo del router a cui la tua macchina manda il traffico diretto fuori |
| Server DNS | Trasforma un nome come `example.com` in un indirizzo IP |

`192.168.1.10/24` significa che i primi 24 bit indicano la rete. Le macchine da
`192.168.1.1` a `192.168.1.254` si raggiungono attraverso lo switch. Per qualsiasi
altro indirizzo, il portatile manda il pacchetto al gateway.

Controlla una connessione partendo dal punto più vicino. Il primo passo che
fallisce ti dice dove guardare.

| Passo | Comando | Risultato corretto |
|---|---|---|
| 1. Collegamento | `ip -br link` | La tua scheda mostra `UP` |
| 2. Indirizzo | `ip -br addr` | Un indirizzo come `192.168.1.10/24` |
| 3. Gateway | `ip route` | Una riga con `default via` |
| 4. Router | `ping -c 3 192.168.1.1` | `0% packet loss` |
| 5. Internet | `ping -c 3 8.8.8.8` | `0% packet loss` |
| 6. Nomi | `dig +short example.com` | Uno o più indirizzi |

Poi confronta i tuoi risultati con quelli degli script:

```bash
./diagnostics/ethernet/nosudo-debug.sh
./diagnostics/wireless/wifi-check.sh
```

## Lavora su un'altra macchina

SSH apre una shell cifrata su un computer remoto. L'altra macchina deve avere il
pacchetto `openssh-server`.

```bash
ssh student@192.168.1.20        # accedi al computer fisso
mkdir -p projects/website       # crea una cartella dentro un'altra
cd projects/website             # entra nella cartella
echo "ciao" > notes.txt         # scrivi un file
cat notes.txt                   # leggilo
cp notes.txt backup.txt         # copialo
mv backup.txt old-notes.txt     # rinominalo
ls -l                           # elenca il contenuto
exit                            # torna al portatile
```

Il desktop remoto mostra lo schermo dell'altra macchina. Windows e Ubuntu usano
RDP sulla porta 3389. Da fuori raggiungilo con una VPN o un tunnel SSH; non aprire
la porta verso internet.

## Esercizi

1. Il portatile raggiunge `8.8.8.8` con il ping, ma nessun sito si apre per nome.
   Che cosa controlli?
2. Il tuo indirizzo è `192.168.0.52/24` e il router è `192.168.1.1`. Perché il ping
   fallisce?
3. Crea `projects/network` su una seconda macchina tramite SSH e salva al suo
   interno l'output di `ip route`.

<details>
<summary>Risposte</summary>

1. Il DNS. Esegui `dig example.com` e controlla quale server risponde.
2. I due indirizzi appartengono a reti diverse, quindi il portatile non ha un
   percorso diretto verso il router. Gli serve un indirizzo in `192.168.1.0/24`.
3. Dopo l'accesso: `mkdir -p projects/network` e
   `ip route > projects/network/route.txt`.

</details>

## Superi il livello quando sai

- [ ] Disegnare la tua rete con i suoi indirizzi
- [ ] Indicare il primo passo che fallisce in una connessione guasta
- [ ] Creare, spostare e leggere file su una macchina remota

Prosegui con la [sicurezza, livello 1](../../security/level-1/README.it.md), poi con
il [livello 2](../level-2/README.it.md).
