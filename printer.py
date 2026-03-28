"""Thermal printer interface for VillagePOS.

Sends ESC/POS data over TCP to either the PT-210 emulator
or a real printer (network-attached or ser2net bridge).
Falls back to console output when nothing is listening.
"""
import socket

from thermal import ThermalPrinter, ALIGN_CENTER

PRINTER_HOST = "localhost"
PRINTER_PORT = 9100


def print_ticket(uuid: str, items: list[dict], title: str = ""):
    """Format and print a receipt for an order."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        sock.connect((PRINTER_HOST, PRINTER_PORT))
    except (ConnectionRefusedError, socket.timeout, OSError):
        _console_fallback(uuid, items, title)
        return

    try:
        p = ThermalPrinter(sock.sendall)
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

        p.feed(1)
    finally:
        sock.close()


def _console_fallback(uuid: str, items: list[dict], title: str = ""):
    """Print to stdout when no printer/emulator is available."""
    if title:
        print(f"  {title}")
    print(f"  QR: {uuid}")
    parts = [f"{it['product_name']} x{it['quantity']}" for it in items]
    print(f"  {', '.join(parts)}")
    print()
