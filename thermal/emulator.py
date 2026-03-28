"""PT-210 thermal printer emulator.

Listens for ESC/POS data on a TCP port and renders the output
in a pygame window that simulates thermal paper.

Usage:
    python -m thermal [--port 9100] [--scale 2]
"""

import argparse
import queue
import socket
import threading

import pygame

try:
    import qrcode
except ImportError:
    qrcode = None

# -- PT-210 specs ------------------------------------------------------
PAPER_WIDTH = 384
FONT_SPECS = {
    0: {"char_w": 12, "line_h": 24, "cpl": 32},   # 12x24
    1: {"char_w": 9,  "line_h": 17, "cpl": 42},    # 9x17
}

# -- Palette -----------------------------------------------------------
BG_COLOR      = (45, 45, 48)
PAPER_COLOR   = (250, 248, 243)
TEXT_COLOR     = (26, 26, 26)
PRINTER_COLOR = (55, 55, 58)
SLOT_COLOR    = (25, 25, 28)
SHADOW_COLOR  = (35, 35, 38)
STATUS_COLOR  = (160, 160, 155)


# =====================================================================
# ESC/POS byte-stream parser
# =====================================================================

class ESCPOSParser:
    """Feed raw bytes, get high-level rendering commands."""

    def __init__(self):
        self._buf = bytearray()
        self._pos = 0
        self._qr_size = 6
        self._qr_data = None

    def feed(self, data):
        self._buf.extend(data)
        cmds = []
        while self._pos < len(self._buf):
            b = self._buf[self._pos]
            if b == 0x1B:
                if not self._esc(cmds):
                    break
            elif b == 0x1D:
                if not self._gs(cmds):
                    break
            elif b == 0x0A:
                cmds.append(("newline",))
                self._pos += 1
            elif b == 0x0D:
                self._pos += 1          # ignore CR
            else:
                start = self._pos
                while self._pos < len(self._buf):
                    c = self._buf[self._pos]
                    if c in (0x1B, 0x1D, 0x0A, 0x0D):
                        break
                    self._pos += 1
                cmds.append(("text", bytes(self._buf[start:self._pos])))
        self._buf = self._buf[self._pos:]
        self._pos = 0
        return cmds

    def _ok(self, n):
        return self._pos + n <= len(self._buf)

    # -- ESC commands --------------------------------------------------

    def _esc(self, cmds):
        if not self._ok(2):
            return False
        cmd = self._buf[self._pos + 1]
        if cmd == 0x21:                         # ESC ! font
            if not self._ok(3):
                return False
            a = self._buf[self._pos + 2]
            cmds.append(("font", a & 1, bool(a & 0x08),
                         bool(a & 0x80), bool(a & 0x20), bool(a & 0x10)))
            self._pos += 3
        elif cmd == 0x61:                       # ESC a align
            if not self._ok(3):
                return False
            cmds.append(("align", self._buf[self._pos + 2] - 0x30))
            self._pos += 3
        elif cmd == 0x33:                       # ESC 3 n line spacing
            if not self._ok(3):
                return False
            cmds.append(("line_spacing", self._buf[self._pos + 2]))
            self._pos += 3
        elif cmd == 0x32:                       # ESC 2 reset line spacing
            cmds.append(("line_spacing", None))
            self._pos += 2
        elif cmd == 0x40:                       # ESC @ reset
            cmds.append(("reset",))
            self._pos += 2
        else:
            self._pos += 2
        return True

    # -- GS commands ---------------------------------------------------

    def _gs(self, cmds):
        if not self._ok(2):
            return False
        cmd = self._buf[self._pos + 1]
        if cmd == 0x76:
            return self._gs_bitmap(cmds)
        if cmd == 0x28:
            return self._gs_paren(cmds)
        self._pos += 2
        return True

    def _gs_bitmap(self, cmds):
        if not self._ok(8):
            return False
        if self._buf[self._pos + 2] != 0x30 or self._buf[self._pos + 3] != 0x30:
            self._pos += 4
            return True
        w_bytes = self._buf[self._pos + 4] | (self._buf[self._pos + 5] << 8)
        height  = self._buf[self._pos + 6] | (self._buf[self._pos + 7] << 8)
        total = 8 + w_bytes * height
        if not self._ok(total):
            return False
        data = bytes(self._buf[self._pos + 8:self._pos + total])
        cmds.append(("bitmap", w_bytes * 8, height, data))
        self._pos += total
        return True

    def _gs_paren(self, cmds):
        if not self._ok(3):
            return False
        if self._buf[self._pos + 2] != 0x6B:   # only GS ( k (QR)
            self._pos += 3
            return True
        if not self._ok(5):
            return False
        plen = self._buf[self._pos + 3] | (self._buf[self._pos + 4] << 8)
        total = 5 + plen
        if not self._ok(total):
            return False
        p = self._buf[self._pos + 5:self._pos + total]
        if len(p) >= 2 and p[0] == 0x31:
            if p[1] == 0x43 and len(p) > 2:        # set size
                self._qr_size = p[2]
            elif p[1] == 0x50 and len(p) > 3:      # store data
                self._qr_data = bytes(p[3:])
            elif p[1] == 0x51:                      # print
                if self._qr_data is not None:
                    cmds.append(("qr", self._qr_data, self._qr_size))
                    self._qr_data = None
        self._pos += total
        return True


# =====================================================================
# Paper renderer
# =====================================================================

class PaperRenderer:
    """Turns parser commands into pixels on a virtual paper surface."""

    def __init__(self):
        self.paper = pygame.Surface((PAPER_WIDTH, 4096))
        self.paper.fill(PAPER_COLOR)
        self.y = 0
        self._line_buf = bytearray()
        # font state
        self.font_id = 0
        self.bold = False
        self.underline = False
        self.double_wide = False
        self.double_tall = False
        self.alignment = 0
        self._custom_lh = None
        self._fonts = {}
        self._build_fonts()

    # -- Font helpers --------------------------------------------------

    def _build_fonts(self):
        for fid, spec in FONT_SPECS.items():
            tw = spec["char_w"]
            for bold in (False, True):
                best = pygame.font.SysFont("monospace", 8, bold=bold)
                for sz in range(40, 6, -1):
                    f = pygame.font.SysFont("monospace", sz, bold=bold)
                    if f.size("M")[0] <= tw:
                        best = f
                        break
                self._fonts[(fid, bold)] = best

    def _font(self):
        return self._fonts[(self.font_id, self.bold)]

    def _cpl(self):
        c = FONT_SPECS[self.font_id]["cpl"]
        return c // 2 if self.double_wide else c

    def _lh(self):
        if self._custom_lh is not None:
            return self._custom_lh
        h = FONT_SPECS[self.font_id]["line_h"]
        return h * 2 if self.double_tall else h

    def _grow(self, need_y):
        if need_y <= self.paper.get_height():
            return
        p = pygame.Surface((PAPER_WIDTH, need_y + 2048))
        p.fill(PAPER_COLOR)
        p.blit(self.paper, (0, 0))
        self.paper = p

    # -- Command dispatch ----------------------------------------------

    def process(self, cmds):
        for c in cmds:
            k = c[0]
            if k == "text":
                self._line_buf.extend(c[1])
            elif k == "newline":
                self._flush()
            elif k == "font":
                _, self.font_id, self.bold, self.underline, \
                    self.double_wide, self.double_tall = c
            elif k == "align":
                self.alignment = c[1]
            elif k == "line_spacing":
                self._custom_lh = c[1]
            elif k == "bitmap":
                self._flush()
                self._blit_bitmap(c[1], c[2], c[3])
            elif k == "qr":
                self._flush()
                self._blit_qr(c[1], c[2])
            elif k == "reset":
                self.font_id = self.bold = self.underline = 0
                self.double_wide = self.double_tall = False
                self.alignment = 0
                self._custom_lh = None

    # -- Text ----------------------------------------------------------

    def _flush(self):
        text = self._line_buf.decode("utf-8", errors="replace")
        self._line_buf.clear()
        lh = self._lh()
        if not text:
            self.y += lh
            self._grow(self.y)
            return
        cpl = self._cpl()
        while text:
            chunk, text = text[:cpl], text[cpl:]
            self._draw_line(chunk, lh)

    def _draw_line(self, text, lh):
        self._grow(self.y + lh)
        font = self._font()
        surf = font.render(text, True, TEXT_COLOR)
        if self.double_wide or self.double_tall:
            sw = surf.get_width()  * (2 if self.double_wide else 1)
            sh = surf.get_height() * (2 if self.double_tall else 1)
            surf = pygame.transform.scale(surf, (sw, sh))
        if self.alignment == 1:
            x = (PAPER_WIDTH - surf.get_width()) // 2
        elif self.alignment == 2:
            x = PAPER_WIDTH - surf.get_width()
        else:
            x = 0
        self.paper.blit(surf, (x, self.y))
        if self.underline:
            pygame.draw.line(self.paper, TEXT_COLOR,
                             (x, self.y + lh - 1),
                             (x + surf.get_width(), self.y + lh - 1))
        self.y += lh

    # -- Bitmap --------------------------------------------------------

    def _blit_bitmap(self, width, height, data):
        self._grow(self.y + height)
        wb = (width + 7) // 8
        for row in range(height):
            for cb in range(wb):
                idx = row * wb + cb
                byte = data[idx] if idx < len(data) else 0
                for bit in range(8):
                    if byte & (0x80 >> bit):
                        px = cb * 8 + bit
                        if px < PAPER_WIDTH:
                            self.paper.set_at((px, self.y + row), TEXT_COLOR)
        self.y += height

    # -- QR code -------------------------------------------------------

    def _blit_qr(self, data, mod):
        if qrcode is None:
            self._line_buf.extend(b"[QR: " + data + b"]")
            self._flush()
            return
        qr = qrcode.QRCode(box_size=1, border=0,
                            error_correction=qrcode.constants.ERROR_CORRECT_L)
        qr.add_data(data.decode("utf-8", errors="replace"))
        qr.make(fit=True)
        mat = qr.get_matrix()
        rows, cols = len(mat), len(mat[0]) if mat else 0
        qr_w, qr_h = cols * mod, rows * mod
        self._grow(self.y + qr_h)
        if self.alignment == 1:
            xo = (PAPER_WIDTH - qr_w) // 2
        elif self.alignment == 2:
            xo = PAPER_WIDTH - qr_w
        else:
            xo = 0
        for ri, row in enumerate(mat):
            for ci, cell in enumerate(row):
                if cell:
                    pygame.draw.rect(self.paper, TEXT_COLOR,
                                     (xo + ci * mod, self.y + ri * mod,
                                      mod, mod))
        self.y += qr_h

    # -- Clear ---------------------------------------------------------

    def clear(self):
        self.paper.fill(PAPER_COLOR)
        self.y = 0
        self._line_buf.clear()


# =====================================================================
# TCP server (threaded)
# =====================================================================

def _tcp_server(host, port, q, status):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((host, port))
    srv.listen(5)
    status["listening"] = True

    def handle(conn):
        status["clients"] = status.get("clients", 0) + 1
        try:
            while True:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                q.put(chunk)
        finally:
            conn.close()
            status["clients"] = max(0, status.get("clients", 1) - 1)

    while True:
        try:
            conn, _ = srv.accept()
            threading.Thread(target=handle, args=(conn,), daemon=True).start()
        except OSError:
            break


# =====================================================================
# Main loop
# =====================================================================

def main():
    ap = argparse.ArgumentParser(description="PT-210 thermal printer emulator")
    ap.add_argument("--port", type=int, default=9100)
    ap.add_argument("--scale", type=int, default=2, choices=[1, 2, 3])
    args = ap.parse_args()

    S = args.scale
    MARGIN = 28
    PRINTER_H = 36
    STATUS_H = 28
    PW = PAPER_WIDTH * S
    WIN_W = PW + MARGIN * 2
    WIN_H = 820
    P_TOP = PRINTER_H + 8
    P_BOT = WIN_H - STATUS_H - 8
    P_VIS = P_BOT - P_TOP

    pygame.init()
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    pygame.display.set_caption(f"PT-210  \u2014  :{args.port}")
    clock = pygame.time.Clock()

    parser = ESCPOSParser()
    renderer = PaperRenderer()
    data_q = queue.Queue()
    status = {"listening": False, "clients": 0}

    threading.Thread(target=_tcp_server,
                     args=("0.0.0.0", args.port, data_q, status),
                     daemon=True).start()

    scroll = 0
    auto_scroll = True
    sfont = pygame.font.SysFont("monospace", 13)
    running = True

    while running:
        # -- events ----------------------------------------------------
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif ev.key == pygame.K_c:
                    renderer.clear()
                    scroll = 0
                    auto_scroll = True
            elif ev.type == pygame.MOUSEWHEEL:
                scroll -= ev.y * 20
                auto_scroll = False

        # -- incoming data ---------------------------------------------
        got = False
        while not data_q.empty():
            cmds = parser.feed(data_q.get_nowait())
            renderer.process(cmds)
            got = True

        max_sc = max(0, renderer.y - P_VIS // S)
        if got and auto_scroll:
            scroll = max_sc
        scroll = max(0, min(scroll, max_sc))
        if scroll >= max_sc:
            auto_scroll = True

        # -- draw ------------------------------------------------------
        screen.fill(BG_COLOR)

        # printer body + slot
        pygame.draw.rect(screen, PRINTER_COLOR, (0, 0, WIN_W, PRINTER_H))
        pygame.draw.rect(screen, SLOT_COLOR,
                         (MARGIN - 2, PRINTER_H - 4, PW + 4, 6))

        # paper shadow
        pygame.draw.rect(screen, SHADOW_COLOR,
                         (MARGIN + PW, P_TOP, 4, P_VIS))
        pygame.draw.rect(screen, SHADOW_COLOR,
                         (MARGIN, P_BOT, PW + 4, 4))

        # paper content
        vis_h = P_VIS // S
        src_y = max(0, scroll)
        src_h = min(vis_h, renderer.paper.get_height() - src_y)
        if src_h > 0:
            clip = renderer.paper.subsurface((0, src_y, PAPER_WIDTH, src_h))
            scaled = pygame.transform.scale(clip, (PW, src_h * S))
            screen.blit(scaled, (MARGIN, P_TOP))
            drawn = src_h * S
        else:
            drawn = 0
        if drawn < P_VIS:
            pygame.draw.rect(screen, PAPER_COLOR,
                             (MARGIN, P_TOP + drawn, PW, P_VIS - drawn))

        # status bar
        sy = WIN_H - STATUS_H
        pygame.draw.line(screen, SHADOW_COLOR, (0, sy), (WIN_W, sy))
        nc = status.get("clients", 0)
        txt = (f"PT-210  |  :{args.port}  |  "
               f"{'Listening' if not nc else f'{nc} connected'}"
               f"   C=clear  Q=quit")
        screen.blit(sfont.render(txt, True, STATUS_COLOR), (10, sy + 7))

        pygame.display.flip()
        clock.tick(30)

    pygame.quit()


if __name__ == "__main__":
    main()
