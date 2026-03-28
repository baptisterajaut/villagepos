"""Python ESC/POS driver for PT-210 thermal printer.

Port of https://github.com/bitbank2/Thermal_Printer (PT-210 subset).
Transport-agnostic: pass any callable(bytes) as the write backend.
"""

# Font IDs
FONT_SMALL = 0   # 12x24 - 32 chars/line
FONT_MEDIUM = 1  # 9x17  - 42 chars/line

# Alignment
ALIGN_LEFT = 0
ALIGN_CENTER = 1
ALIGN_RIGHT = 2

# PT-210 hardware specs
PAPER_WIDTH = 384  # dots

_CHARS_PER_LINE = {FONT_SMALL: 32, FONT_MEDIUM: 42}


class ThermalPrinter:
    """Generates ESC/POS byte commands for a PT-210 thermal printer."""

    def __init__(self, write_fn):
        self._write = write_fn
        self._font = FONT_SMALL
        self._double_wide = False

    @property
    def chars_per_line(self):
        base = _CHARS_PER_LINE[self._font]
        return base // 2 if self._double_wide else base

    # -- Text ----------------------------------------------------------

    def print_text(self, text):
        """Send text without line feed."""
        self._write(text.encode("utf-8"))

    def print_line(self, text=""):
        """Send text followed by LF (triggers print on the printer)."""
        self._write(text.encode("utf-8") + b"\x0a")

    def set_font(self, font=FONT_SMALL, bold=False, underline=False,
                 double_wide=False, double_tall=False):
        """ESC ! - set font attributes."""
        self._font = font
        self._double_wide = double_wide
        byte = font
        if bold:        byte |= 0x08
        if double_tall: byte |= 0x10
        if double_wide: byte |= 0x20
        if underline:   byte |= 0x80
        self._write(b"\x1b\x21" + bytes([byte]))

    def align(self, alignment):
        """ESC a - set text alignment (ALIGN_LEFT / CENTER / RIGHT)."""
        self._write(b"\x1b\x61" + bytes([0x30 + alignment]))

    # -- Convenience ---------------------------------------------------

    def separator(self, char="-"):
        """Print a full-width separator line."""
        self.print_line(char * self.chars_per_line)

    def format_line(self, left, right):
        """Print a line with left-justified and right-justified parts."""
        space = self.chars_per_line - len(left) - len(right)
        self.print_line(left + " " * max(space, 1) + right)

    # -- QR Code -------------------------------------------------------

    def qr_code(self, text, size=6):
        """GS ( k - store and print a QR code (module size 1-16)."""
        data = text.encode("utf-8")
        self._write(b"\x1d\x28\x6b\x03\x00\x31\x43" + bytes([size]))
        self._write(b"\x1d\x28\x6b\x03\x00\x31\x45\x31")
        plen = len(data) + 3
        self._write(
            b"\x1d\x28\x6b" + bytes([plen & 0xFF, plen >> 8])
            + b"\x31\x50\x30" + data
        )
        self._write(b"\x1d\x28\x6b\x03\x00\x31\x51\x30")

    # -- Line spacing --------------------------------------------------

    def set_line_spacing(self, dots):
        """ESC 3 - set line feed advance to n dots."""
        self._write(b"\x1b\x33" + bytes([dots]))

    def reset_line_spacing(self):
        """ESC 2 - reset line spacing to default."""
        self._write(b"\x1b\x32")

    # -- Paper ---------------------------------------------------------

    def feed(self, lines=1):
        """Advance paper. PT-210 uses blank 1px bitmaps for feed."""
        for _ in range(lines):
            self._write(b"\x1d\x76\x30\x30\x01\x00\x01\x00\x00")

    # -- Graphics ------------------------------------------------------

    def print_bitmap(self, data, width_dots, height):
        """GS v 0 0 - print a 1-bit bitmap (MSB = leftmost pixel)."""
        w = (width_dots + 7) // 8
        self._write(
            b"\x1d\x76\x30\x30"
            + bytes([w & 0xFF, w >> 8, height & 0xFF, height >> 8])
            + data
        )

    # -- Control -------------------------------------------------------

    def reset(self):
        """ESC @ - reset printer to default state."""
        self._write(b"\x1b\x40")
        self._font = FONT_SMALL
        self._double_wide = False
