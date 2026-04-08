"""Thermal printer interface for VillagePOS.

Transport is selected via the PRINTER env var:
  tcp:host:port   – TCP socket (emulator or network printer, default)
  bt:AA:BB:CC:DD:EE:FF – Bluetooth RFCOMM
  /dev/...        – USB serial device
  console         – stdout fallback
"""
import os
import socket

from thermal import ThermalPrinter, ALIGN_CENTER

PRINTER = os.environ.get("PRINTER", "tcp:localhost:9100")


def _open_transport(spec: str):
    """Return (write_fn, close_fn) for the given PRINTER spec."""
    if spec == "console":
        return None, None

    if spec.startswith("bt:"):
        addr = spec[3:]
        sock = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM,
                             socket.BTPROTO_RFCOMM)
        sock.settimeout(5)
        sock.connect((addr, 1))
        return sock.sendall, sock.close

    if spec.startswith("tcp:"):
        rest = spec[4:]
        host, port = rest.rsplit(":", 1)
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        sock.connect((host, int(port)))
        return sock.sendall, sock.close

    if spec.startswith("/dev/"):
        fd = open(spec, "wb")  # noqa: SIM115
        return fd.write, fd.close

    return None, None


def print_ticket(uuid: str, items: list[dict], title: str = ""):
    """Format and print a receipt for an order."""
    try:
        write_fn, close_fn = _open_transport(PRINTER)
    except (ConnectionRefusedError, socket.timeout, OSError) as exc:
        print(f"  [printer] {exc}")
        _console_fallback(uuid, items, title)
        return

    if write_fn is None:
        _console_fallback(uuid, items, title)
        return

    try:
        p = ThermalPrinter(write_fn)
        p.align(ALIGN_CENTER)

        # -- Title (optional)
        if title:
            p.set_font(bold=True, double_wide=True, double_tall=True)
            p.set_line_spacing(28)
            p.print_line(title)
            p.reset_line_spacing()
            p.set_font()

        # -- QR code
        p.qr_code(uuid, size=6)

        # -- Items (compact, single line if possible)
        parts = [f"{it['product_name']} x{it['quantity']}" for it in items]
        p.print_line(", ".join(parts))

        p.feed(4)
    finally:
        if close_fn:
            close_fn()


def _console_fallback(uuid: str, items: list[dict], title: str = ""):
    """Print to stdout when no printer/emulator is available."""
    if title:
        print(f"  {title}")
    print(f"  QR: {uuid}")
    parts = [f"{it['product_name']} x{it['quantity']}" for it in items]
    print(f"  {', '.join(parts)}")
    print()
