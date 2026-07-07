# Aufbau & Schaltplan — Failsafe-Umschaltung

Zwei Zylinderkopf-Temperaturfühler laufen im Grundzustand unverändert auf das
vorhandene analoge VDO-Instrument. Der ESP32 klinkt sich nur bei aktivem
Relais dazwischen, um digital zu messen und zu loggen.

> **Failsafe-Prinzip:** kein Strom / kein Schaltsignal → Relais in Ruhelage
> (NC) → Analog-Pfad aktiv. Das VDO-Instrument hängt **nie** von der
> Elektronik ab — erst ein aktiv angezogenes Relais (GPIO HIGH über
> ULN2003A) legt die Fühler auf die MAX31856-Wandler um.

## Aufbau — Signalweg

Beide Adern eines Fühlers (TC+ und TC−) laufen durch **dasselbe** Relais
(ein DPDT je Sensor, Omron `G6K-2F-Y`, Goldkontakte). Das hebt die
thermischen EMKs der beiden Kontaktübergänge gegeneinander auf — bei
getrennten Relais je Ader würden sich die Fehler stattdessen addieren. Die
Goldkontakte sind nötig, weil die µV-Thermoelement-Signale keinen Oxidfilm
durchbrechen können ("Wetting Current" fehlt bei Standardkontakten).

## Schaltplan

![Schaltplan: Dual-Temp-Sensor Failsafe-Umschaltung](schaltplan.svg)

**Legende:**

| Farbe | Bedeutung |
|---|---|
| 🟧 Amber | Analog- / Failsafe-Pfad (immer aktiv, stromlos) |
| 🟦 Teal | Digital- / Mess-Pfad (SPI, nur bei aktivem Relais) |
| 🟪 Violett | Relais-Steuerung (GPIO → ULN2003A → Spule) |
| 🟥 Rot | +5V / +3,3V Versorgung |
| ⬛ Grau | GND |
| ⬛ Dunkelgrau | Sensor-Rohsignal (µV, undefiniert bis Relais schaltet) |

## Verdrahtung im Detail

| Signal | ESP32-GPIO | Ziel |
|---|---|---|
| SPI SCK | 18 | MAX31856 #1 + #2 (gemeinsam) |
| SPI MISO | 19 | MAX31856 #1 + #2 (gemeinsam) |
| SPI MOSI | 23 | MAX31856 #1 + #2 (gemeinsam) |
| CS Sensor 1 | 5 | MAX31856 #1 |
| CS Sensor 2 | 17 | MAX31856 #2 |
| Relais 1 | 25 | ULN2003A IN1 |
| Relais 2 | 26 | ULN2003A IN2 |

| Verbindung | Hinweis |
|---|---|
| ULN OUT1/2 → Spule − | Spule + liegt fest auf 5V |
| ULN COM → 5V | interne Freilaufdioden |
| ULN GND → GND | gemeinsame Masse |
| MAX31856 VCC | 3,3V vom ESP32 |
| Settle-Delay | 500 ms nach Relaisanzug vor Messung |

Die Relais-GPIOs (25/26) werden beim Boot als Allererstes auf LOW gesetzt,
damit der Analog-Pfad auch während des Bootens garantiert aktiv bleibt.

## Stückliste

| Bauteil | Typ | Menge | Pfad |
|---|---|---|---|
| Signal-Relais | Omron G6K-2F-Y-5VDC (DPDT, Goldkontakte) | 2 | analog |
| Relais-Treiber | ULN2003A (DIP-16) | 1 | steuerung |
| Thermoelement-Wandler | MAX31856 Breakout (SPI, typ-flexibel) | 2 | digital |
| Mikrocontroller | ESP32 DevKit WROOM-32 | 1 | digital |

Siehe auch [`README.md`](../README.md) für Bedienung, WLAN-Konfiguration und Build-Anleitung.
