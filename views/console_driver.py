"""Sterownik Windows, który oddaje klawisz Escape w terminalu Cursora.

Sam ekran zapasowy (sekwencja 1049) oraz protokół myszy, Kitty i raport
fokusu sprawiają, że Escape nie dochodzi do procesu. Strzałki i Enter
docierają. Po wyłączeniu tych trybów Escape wraca jako zwykły klawisz.
"""

from __future__ import annotations

from textual.drivers.windows_driver import WindowsDriver


class PrimaryBufferWindowsDriver(WindowsDriver):
    """Ten sam sterownik co Textual, tylko bez ekranu zapasowego."""

    def start_application_mode(self) -> None:
        super().start_application_mode()
        # Cursor nie oddaje Escape, gdy włączony jest ekran zapasowy albo
        # protokół myszy / Kitty / fokus. Zostawiamy zwykłe klawisze.
        self.write("\x1b[?1049l")
        self.write("\x1b[?1000l\x1b[?1003l\x1b[?1015l\x1b[?1006l")
        self.write("\x1b[?1004l")
        self.write("\x1b[<u\x1b[>0u")
        self.write("\x1b[?2004l")
        self.flush()

    def stop_application_mode(self) -> None:
        # Gra rysowała się na buforze głównym, więc samo wyjście z ekranu
        # zapasowego nie przywróci wiersza poleceń. Czyścimy widok.
        try:
            self.write("\x1b[2J\x1b[H")
            self.flush()
        except Exception:
            pass
        super().stop_application_mode()
