"""Thermal printer interface for VillagePOS."""


def print_ticket(uuid: str, items: list[dict]):
    """Stub — prints to console what would be sent to PT-210 thermal printer.

    Will be replaced with serial communication (UART/Bluetooth SPP) using
    commands from https://github.com/bitbank2/Thermal_Printer
    """
    print("=" * 32)
    print("       VILLAGE POS TICKET")
    print("=" * 32)
    for item in items:
        qty = item["quantity"]
        name = item["product_name"]
        print(f"  {qty}x {name}")
    print("-" * 32)
    print(f"  QR: {uuid}")
    print("=" * 32)
    print()
