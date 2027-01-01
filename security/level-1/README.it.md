# Sicurezza, livello 1: Scopri che cosa esponi

[English](README.md) | **Italiano**

**Situazione:** la rete del [livello 1 del corso](../../courses/level-1/README.it.md).
Vuoi sapere quali porte lasciano aperte il tuo computer e il router.

## Verifica

Sul tuo computer:

```bash
ss -tln                     # programmi che accettano connessioni
sudo ufw status             # stato del firewall su Ubuntu
```

Da una seconda macchina, sostituendo l'indirizzo con quello del tuo computer:

```bash
nmap 192.168.1.10           # che cosa vedono gli altri
```

Nell'output di `ss`, `127.0.0.1` significa che il programma accetta solo connessioni
locali. `0.0.0.0` o `[::]` significa che accetta connessioni dalla rete.

Controlla il Wi-Fi:

```bash
./diagnostics/wireless/wifi-check.sh
```

## Che cosa cambiare

| Dove | Rivedi | Motivo |
|---|---|---|
| Computer | I servizi che non usi | Un servizio fermo non può essere attaccato |
| Computer | Il firewall: rifiutare le connessioni in entrata se non previste | I nuovi programmi restano privati finché non decidi tu |
| Computer | Gli aggiornamenti di sicurezza automatici | Chi attacca cerca difetti noti e non corretti |
| Router | La password di amministratore | Le password predefinite sono pubbliche |
| Router | La sicurezza Wi-Fi: WPA2 o WPA3 | Le modalità più vecchie si possono violare |
| Router | L'amministrazione remota e il WPS | In quasi tutte le case non servono |
| Router | Una rete ospiti per i visitatori | Tiene i loro dispositivi lontani dai tuoi |

## Superi il livello quando sai

- [ ] Spiegare ogni porta in ascolto sul tuo computer
- [ ] Mostrare la differenza tra la vista locale e quella remota
- [ ] Dire chi può accedere al tuo router
