<p align="center">
  <img src="assets/header.svg" alt="NETWORKING ARSENAL in lettere figlet al neon su un tramonto synthwave con le palme" width="100%">
</p>

# networking_arsenal

[English](README.md) | **Italiano**

Impara come funzionano le reti, scopri perché una rete è guasta e verifica quanto è
protetta. Il progetto unisce un corso in tre livelli, un gioco e strumenti Bash per
Ethernet e Wi-Fi, per Ubuntu, Debian e Kali Linux.

![Due router, ciascuno con una rete cablata e una Wi-Fi](assets/level-3.svg)

## Percorso

| Livello | Corso | Poi esercitati sulla sicurezza |
|:---:|---|---|
| 1 | [La tua prima rete](courses/level-1/README.it.md): portatile, computer fisso, switch, router, SSH | [Scopri che cosa esponi](security/level-1/README.it.md) |
| 2 | [I server](courses/level-2/README.it.md): frontend, backend, porte, errori | [Proteggi un server](security/level-2/README.it.md) |
| 3 | [Reti più grandi](courses/level-3/README.it.md): più router, Wi-Fi, rotte | [Resisti a un sovraccarico](security/level-3/README.it.md) |

## Gioca

Impara facendo, su una rete simulata, nel terminale o nel browser. Scrivi comandi
Linux, risolvi 40 missioni e supera tre livelli. Nulla raggiunge una rete vera e non
servono né sudo né altri pacchetti oltre a Python.

```bash
git clone https://github.com/GiovanniBalestrieri/networking_arsenal.git
cd networking_arsenal
./play.sh --lang it    # terminale
./play.sh web          # browser, su questo computer
```

Scrivi `mission` per leggere la missione, `hint` per un suggerimento e `quit` per
uscire. Nel browser cambi lingua con il pulsante in alto.

## Controlla una rete vera

Senza password di amministratore:

```bash
./diagnostics/ethernet/nosudo-debug.sh    # connessione via cavo
./diagnostics/wireless/wifi-check.sh      # connessione Wi-Fi
```

Per provare se una presa a muro ha internet, installa gli strumenti ed esegui
`netcheck.sh`:

```bash
./install-tools.sh
./diagnostics/ethernet/netcheck.sh -d -l "Piano 2, scrivania 3"
```

Gli script scrivono in inglese. Le guide complete, anche queste in inglese, sono in
[diagnostics](diagnostics/README.md).

Usa questi strumenti solo sulle reti che amministri o che hai il permesso di
testare.

## Prossimi passi

Oggi tutti i computer del corso usano Ubuntu. In una prossima versione si aggiungerà
un computer Windows, da cui ripetere gli stessi controlli.

## Contribuisci

Puoi migliorare le lezioni, aggiungere livelli o correggere le traduzioni. Le regole
sono in [CONTRIBUTING.md](CONTRIBUTING.md) (in inglese).

## Licenza

Copyright 2027 Giovanni Balestrieri and contributors.

Questo progetto è software libero: chiunque può usarlo, modificarlo, condividerlo e
venderlo secondo la [GNU General Public License](LICENSE), versione 3 o successiva. Se lo
distribuisci, condividi il codice sorgente con la stessa licenza e conserva i crediti in
[NOTICE](NOTICE).

Nato per la comunità del [Pesco Innovation Hub](https://pescoinnovationhub.com).
