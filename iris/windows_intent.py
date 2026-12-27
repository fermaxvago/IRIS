"""Small exact grammar. Unresolved Windows requests never imply execution."""

from dataclasses import dataclass
from enum import Enum, auto


class WindowsIntent(Enum):
    OPEN = auto()
    LIST = auto()
    CLOSE = auto()
    CLARIFY = auto()
    NONE = auto()


@dataclass(frozen=True)
class WindowsCommand:
    intent: WindowsIntent
    application: str | None = None


def recognize_windows(message: str) -> WindowsCommand:
    text = " ".join(message.casefold().split()).rstrip(".")
    targets = {
        "calculadora": "calculator",
        "calculator": "calculator",
        "bloc de notas": "notepad",
        "notepad": "notepad",
    }
    for verb in ("abre", "abrir"):
        for alias, application in targets.items():
            if text in (f"{verb} {alias}", f"{verb} la {alias}", f"{verb} el {alias}"):
                return WindowsCommand(WindowsIntent.OPEN, application)
    if text in ("lista ventanas", "listar ventanas", "muestra las ventanas"):
        return WindowsCommand(WindowsIntent.LIST)
    if text in ("cierra ventana", "cerrar ventana", "cierra una ventana"):
        return WindowsCommand(WindowsIntent.CLOSE)
    words = text.replace("¿", "").replace("¡", "").split()
    if (
        any(
            w.strip("\"'«».,;!?")
            in {
                "abre",
                "abrir",
                "abrís",
                "abres",
                "abran",
                "cierra",
                "cerrar",
                "cierres",
                "cierren",
                "ejecuta",
                "ejecutar",
                "lanza",
                "lanzar",
                "ciérrala",
                "cierrala",
                "ventana",
                "ventanas",
                "calculadora",
                "notepad",
            }
            for w in words
        )
        or "bloc de notas" in text
    ):
        return WindowsCommand(WindowsIntent.CLARIFY)
    return WindowsCommand(WindowsIntent.NONE)
