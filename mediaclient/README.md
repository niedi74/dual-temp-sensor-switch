# mediaclient

Kleines CLI zum Steuern von Enigma2-Receivern mit **OpenATV**-Image über die
OpenWebif-HTTP-API. Eingerichtet für die Box **Edision Optimuss OS1** unter
`http://192.168.0.77/`.

Nur Python-Standardbibliothek, keine Abhängigkeiten (Python 3.10+).

## Konfiguration

`mediaclient/receivers.json` (alternativ `~/.config/mediaclient/receivers.json`
oder der Pfad aus `$MEDIACLIENT_CONFIG` / `--config`):

```json
{
  "receivers": [
    {
      "name": "wohnzimmer",
      "host": "192.168.0.77",
      "port": 80,
      "stream_port": 8001,
      "model": "Edision Optimuss OS1",
      "image": "OpenATV",
      "default": true
    }
  ]
}
```

Ist in OpenWebif ein Passwortschutz aktiv, zusätzlich `"user"` und
`"password"` setzen (Basic Auth). Weitere Boxen einfach als weiteren Eintrag
ergänzen und mit `-r <name>` ansprechen.

## Verwendung

```bash
./bin/mediaclient --start              # Box wecken + laufenden Kanal streamen
./bin/mediaclient --start "Das Erste"  # Kanal suchen, zappen, streamen
./bin/mediaclient start --print-url    # nur die Stream-URL ausgeben
./bin/mediaclient status               # Box, Image, Standby, aktueller Kanal
./bin/mediaclient channels -f ard      # Bouquets/Kanäle auflisten
./bin/mediaclient power wakeup         # toggle|wakeup|standby|deepstandby|reboot|restart-gui
./bin/mediaclient --stop               # Box in den Standby
./bin/mediaclient receivers            # konfigurierte Boxen anzeigen
```

Alternativ als Modul: `python3 -m mediaclient …`.

`--start` / `--stop` / `--status` sind Aliase für die gleichnamigen
Unterkommandos. Die globalen Optionen `-r/--receiver`, `-c/--config` und
`--timeout` dürfen vor oder nach dem Unterkommando stehen.

Für die Wiedergabe wird der erste verfügbare Player aus `mpv`, `vlc`, `ffplay`
benutzt; mit `--player` lässt sich einer erzwingen.
