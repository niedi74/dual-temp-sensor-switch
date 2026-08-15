"""CLI für den mediaclient: steuert OpenATV-Receiver via OpenWebif."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys

from .config import load_config
from .openwebif import OpenWebifClient, OpenWebifError

PLAYERS = ("mpv", "vlc", "ffplay")


def _client(args: argparse.Namespace) -> OpenWebifClient:
    config = load_config(args.config)
    return OpenWebifClient(config.get(args.receiver), timeout=args.timeout)


def _pick_player(preferred: str | None) -> str | None:
    for candidate in ([preferred] if preferred else []) + list(PLAYERS):
        if candidate and shutil.which(candidate):
            return candidate
    return None


def cmd_list(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    for receiver in config.receivers:
        mark = "*" if receiver.default else " "
        details = " ".join(filter(None, [receiver.model, receiver.image]))
        print(f"{mark} {receiver.name:<14} {receiver.base_url:<28} {details}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    client = _client(args)
    about = client.about().get("info", {})
    status = client.status()
    print(f"Receiver : {client.receiver.name} ({client.receiver.base_url})")
    print(f"Box      : {about.get('brand', '?')} {about.get('model', '?')}")
    print(f"Image    : {about.get('imagedistro', '?')} {about.get('imagever', '')}")
    print(f"Standby  : {'ja' if client.is_in_standby() else 'nein'}")
    print(f"Kanal    : {status.get('currservice_station', '-')}")
    print(f"Sendung  : {status.get('currservice_name', '-')}")
    return 0


def cmd_channels(args: argparse.Namespace) -> int:
    client = _client(args)
    for bouquet in client.bouquets():
        print(f"[{bouquet.get('servicename')}]")
        for service in client.services(bouquet.get("servicereference", "")):
            name = service.get("servicename", "")
            if args.filter and args.filter.lower() not in name.lower():
                continue
            print(f"  {name}\t{service.get('servicereference')}")
    return 0


def cmd_power(args: argparse.Namespace) -> int:
    client = _client(args)
    client.powerstate(args.state)
    print(f"Powerstate {args.state} an {client.receiver.name} gesendet.")
    return 0


def cmd_start(args: argparse.Namespace) -> int:
    """Weckt die Box, schaltet auf den Kanal und startet lokal den Player."""
    client = _client(args)

    if client.is_in_standby():
        print(f"{client.receiver.name} ist im Standby - wecke auf ...")
        client.powerstate("wakeup")

    service_ref = args.service_ref
    if args.channel and not service_ref:
        service = client.find_service(args.channel)
        service_ref = service["servicereference"]
        print(f"Kanal: {service['servicename']}")

    if service_ref:
        if args.zap:
            client.zap(service_ref)
            print(f"Auf {service_ref} geschaltet.")
    else:
        service_ref = client.status().get("currservice_serviceref")
        if not service_ref:
            print("Kein aktueller Kanal ermittelbar.", file=sys.stderr)
            return 1

    url = client.stream_url(service_ref)
    if args.print_url:
        print(url)
        return 0

    player = _pick_player(args.player)
    if not player:
        print(f"Kein Player gefunden ({', '.join(PLAYERS)}). Stream-URL: {url}", file=sys.stderr)
        return 1

    print(f"Starte {player} ...")
    return subprocess.call([player, url])


def cmd_stop(args: argparse.Namespace) -> int:
    client = _client(args)
    client.powerstate("standby")
    print(f"{client.receiver.name} in Standby geschickt.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    # Gemeinsame Optionen, damit sie vor *und* nach dem Unterkommando stehen dürfen.
    # default=SUPPRESS: sonst würden die Defaults des Unterkommandos einen vorher
    # angegebenen globalen Wert wieder überschreiben.
    common = argparse.ArgumentParser(add_help=False, argument_default=argparse.SUPPRESS)
    common.add_argument("-r", "--receiver", help="Name oder Host aus der Konfiguration")
    common.add_argument("-c", "--config", help="Pfad zur receivers.json")
    common.add_argument("--timeout", type=float, help="HTTP-Timeout in Sekunden (Standard: 10)")

    parser = argparse.ArgumentParser(
        prog="mediaclient", description="OpenATV/Enigma2-Receiver steuern", parents=[common]
    )
    sub = parser.add_subparsers(dest="command", parser_class=lambda **kw: argparse.ArgumentParser(parents=[common], **kw))

    p_start = sub.add_parser("start", help="Box aufwecken, zappen und Stream abspielen")
    p_start.add_argument("channel", nargs="?", help="Kanalname (Teilstring)")
    p_start.add_argument("--service-ref", help="Service-Referenz statt Kanalname")
    p_start.add_argument("--no-zap", dest="zap", action="store_false", help="Nicht umschalten, nur streamen")
    p_start.add_argument("--player", help="Bevorzugter Player (mpv, vlc, ffplay)")
    p_start.add_argument("--print-url", action="store_true", help="Nur die Stream-URL ausgeben")
    p_start.set_defaults(func=cmd_start, zap=True)

    p_stop = sub.add_parser("stop", help="Box in Standby schicken")
    p_stop.set_defaults(func=cmd_stop)

    p_status = sub.add_parser("status", help="Status der Box anzeigen")
    p_status.set_defaults(func=cmd_status)

    p_list = sub.add_parser("receivers", help="Konfigurierte Receiver anzeigen")
    p_list.set_defaults(func=cmd_list)

    p_channels = sub.add_parser("channels", help="Bouquets und Kanäle auflisten")
    p_channels.add_argument("-f", "--filter", help="Nur Kanäle mit diesem Namensteil")
    p_channels.set_defaults(func=cmd_channels)

    p_power = sub.add_parser("power", help="Powerstate setzen")
    p_power.add_argument("state", choices=["toggle", "deepstandby", "reboot", "restart-gui", "wakeup", "standby"])
    p_power.set_defaults(func=cmd_power)

    return parser


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    # Komfort: "mediaclient --start [kanal]" wie ein Unterkommando behandeln.
    argv = [f"{arg[2:]}" if arg in ("--start", "--stop", "--status") else arg for arg in argv]

    parser = build_parser()
    args = parser.parse_args(argv)
    for name, default in (("receiver", None), ("config", None), ("timeout", 10.0)):
        if not hasattr(args, name):
            setattr(args, name, default)
    if not getattr(args, "func", None):
        parser.print_help()
        return 1
    try:
        return args.func(args)
    except (OpenWebifError, LookupError, FileNotFoundError, ValueError) as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
