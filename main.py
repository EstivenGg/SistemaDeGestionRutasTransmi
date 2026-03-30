import io
import sys


def _configurar_consola():
    """Fuerza UTF-8 en stdout/stdin para compatibilidad con Windows."""
    if sys.platform == "win32":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
        sys.stdin  = io.TextIOWrapper(sys.stdin.buffer,  encoding="utf-8", errors="replace")


def main():
    _configurar_consola()

    from knowledge_base import BaseDeConocimiento
    from pathfinder import SistemaRutas
    from ui import ejecutar_menu

    base    = BaseDeConocimiento()
    sistema = SistemaRutas(base)
    ejecutar_menu(base, sistema)


if __name__ == "__main__":
    main()
