"""Windows conversation window. All Tcl/Tk calls stay on the main thread."""

from __future__ import annotations

import tkinter as tk
import unicodedata
from tkinter import messagebox, ttk

from iris.desktop_chat import DesktopChat, Notice
from iris.intelligence import MAX_USER_CHARACTERS, ConversationRole
from iris.intelligence.providers import OllamaProvider

INK = "#14283d"
TEAL = "#006d66"
MUTED = "#465e70"
PAPER = "#f1f5f7"
WHITE = "#ffffff"
FONT = "Segoe UI"


def _display(value: str) -> str:
    return "".join(
        ascii(c)[1:-1]
        if c != "\n" and unicodedata.category(c) in {"Cc", "Cf", "Cs"}
        else c
        for c in value
    )


def _style(root: tk.Tk) -> None:
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=(FONT, 10), background=PAPER, foreground=INK)
    style.configure("TLabel", foreground=MUTED)
    style.configure(
        "TButton",
        padding=(12, 6),
        background=WHITE,
        bordercolor="#cad6dc",
        lightcolor=WHITE,
        darkcolor=WHITE,
        focuscolor=TEAL,
    )
    style.map(
        "TButton",
        background=[("active", "#def0ef")],
        foreground=[("disabled", "#748694")],
    )
    style.configure(
        "Send.TButton",
        background=TEAL,
        foreground=WHITE,
        font=(FONT, 11, "bold"),
        lightcolor=TEAL,
        darkcolor=TEAL,
        focuscolor=WHITE,
        bordercolor=TEAL,
    )
    style.map(
        "Send.TButton",
        background=[("disabled", "#627e85"), ("active", "#00534e")],
        foreground=[("disabled", WHITE)],
    )
    style.configure("TCombobox", padding=5, bordercolor="#c0cfd6")
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", WHITE)],
        foreground=[("readonly", INK)],
        selectforeground=[("readonly", INK)],
        selectbackground=[("readonly", "#d9f3ef")],
        bordercolor=[("focus", TEAL)],
    )
    style.configure(
        "TProgressbar", background=TEAL, troughcolor="#dce6ea", borderwidth=0
    )


class Window:
    def __init__(self, root: tk.Tk, chat: DesktopChat) -> None:
        self.root = root
        self.chat = chat
        self._timer: str | None = None
        root.title("IRIS · Conversación local")
        _style(root)
        root.configure(background=PAPER)
        unit = root.winfo_fpixels("1p") / (96 / 72)
        root.geometry(
            f"{min(int(840 * unit), root.winfo_screenwidth() - 48)}x{min(int(730 * unit), root.winfo_screenheight() - 92)}"
        )
        root.minsize(int(620 * unit), int(530 * unit))
        root.columnconfigure(0, weight=1)
        root.rowconfigure(2, weight=1)

        header = tk.Frame(root, bg=INK, padx=22, pady=14)
        header.grid(row=0, column=0, sticky="ew")
        mark = tk.Canvas(header, bg=INK, width=36, height=36, highlightthickness=0)
        mark.pack(side="left", padx=(0, 10))
        for radius, color in ((15, "#65d9c8"), (10, INK), (5, WHITE)):
            mark.create_oval(
                18 - radius,
                18 - radius,
                18 + radius,
                18 + radius,
                fill=color,
                outline="",
            )
        tk.Label(header, text="IRIS", bg=INK, fg=WHITE, font=(FONT, 18, "bold")).pack(
            side="left"
        )
        tk.Label(
            header, text="Conversación local", bg=INK, fg="#c9dce9", font=(FONT, 11)
        ).pack(side="left", padx=16)
        self.provider = tk.Label(header, bg=INK, fg="#89ead9", font=(FONT, 10, "bold"))
        self.provider.pack(side="right")

        bar = ttk.Frame(root, padding=(22, 14))
        bar.grid(row=1, column=0, sticky="ew")
        bar.columnconfigure(1, weight=1)
        ttk.Label(bar, text="Modelo", font=(FONT, 10, "bold")).grid(
            row=0, column=0, padx=(0, 10)
        )
        self.model = ttk.Combobox(bar, state="readonly", font=(FONT, 10), width=18)
        self.model.grid(row=0, column=1, sticky="ew")
        self.model.bind("<<ComboboxSelected>>", self._select)
        self.refresh = ttk.Button(bar, text="Actualizar", command=self._refresh)
        self.refresh.grid(row=0, column=2, padx=10)
        self.reset = ttk.Button(bar, text="Reiniciar sesión", command=self._reset)
        self.reset.grid(row=0, column=3)

        card = tk.Frame(
            root, background=WHITE, highlightthickness=1, highlightbackground="#d7e1e6"
        )
        card.grid(row=2, column=0, sticky="nsew", padx=22)
        card.rowconfigure(0, weight=1)
        card.columnconfigure(0, weight=1)
        self.transcript = tk.Text(
            card,
            wrap="word",
            padx=20,
            pady=14,
            relief="flat",
            background=WHITE,
            foreground=INK,
            font=(FONT, 11),
            highlightcolor=TEAL,
            highlightbackground=WHITE,
            highlightthickness=2,
            height=5,
            width=1,
            cursor="arrow",
            exportselection=False,
            takefocus=True,
        )
        self.transcript.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(card, command=self.transcript.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.transcript.configure(yscrollcommand=scroll.set)
        for tag, color in (("user", MUTED), ("assistant", TEAL)):
            self.transcript.tag_configure(
                tag, font=(FONT, 10, "bold"), foreground=color, spacing1=8, spacing3=3
            )
        self.transcript.tag_configure(
            "welcome", font=(FONT, 16, "bold"), foreground=INK, spacing1=24, spacing3=8
        )
        self.transcript.tag_configure("hint", foreground=MUTED, spacing2=4)
        self.transcript.tag_configure(
            "body", spacing2=3, spacing3=10, lmargin1=10, lmargin2=10
        )
        self.progress = ttk.Progressbar(card, length=1)
        self.progress.grid(row=1, column=0, columnspan=2, sticky="ew")

        panel = ttk.Frame(root, padding=(22, 10, 22, 14))
        panel.grid(row=3, column=0, sticky="ew")
        panel.columnconfigure(0, weight=1)
        self.status = ttk.Label(panel, font=(FONT, 10, "bold"), anchor="w")
        self.status.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.status.bind(
            "<Configure>",
            lambda e: self.status.configure(wraplength=max(e.width - 8, 100)),
        )
        self.policy = ttk.Button(panel, command=self._continuity)
        self.policy.grid(row=0, column=1, padx=(10, 0), pady=(0, 8))
        self.editor = tk.Text(
            panel,
            height=3,
            width=1,
            wrap="word",
            font=(FONT, 11),
            background=WHITE,
            foreground=INK,
            relief="flat",
            padx=10,
            pady=8,
            highlightcolor=TEAL,
            highlightbackground="#c0cfd6",
            highlightthickness=2,
            exportselection=False,
        )
        self.editor.grid(row=1, column=0, sticky="nsew")
        self.send = ttk.Button(
            panel, text="Enviar", style="Send.TButton", command=self._send
        )
        self.send.grid(row=1, column=1, sticky="nsew", padx=(10, 0))
        self.counter = ttk.Label(panel)
        self.counter.grid(row=2, column=1, sticky="e", pady=(6, 0))
        ttk.Label(
            panel, text="Intro para enviar  ·  Mayús + Intro para otra línea"
        ).grid(row=2, column=0, sticky="w", pady=(6, 0))
        privacy = ttk.Label(
            panel,
            text="Ollama recibe tu mensaje y los turnos recientes de esta sesión. IRIS no guarda el chat en disco.",
        )
        privacy.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        privacy.bind(
            "<Configure>", lambda e: privacy.configure(wraplength=max(e.width - 8, 100))
        )
        self.editor.bind("<<Modified>>", self._count)
        self.editor.bind("<Return>", self._send)
        self.editor.bind("<Shift-Return>", lambda e: None)
        for box in (self.transcript, self.editor):
            box.bind("<Tab>", self._focus_next)
            box.bind("<Shift-Tab>", self._focus_previous)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self._count()
        self._render()
        self._refresh()

    def _focus_next(self, event: tk.Event[tk.Text]) -> str:
        target = event.widget.tk_focusNext()
        if target is not None:
            target.focus_set()
        return "break"

    def _focus_previous(self, event: tk.Event[tk.Text]) -> str:
        target = event.widget.tk_focusPrev()
        if target is not None:
            target.focus_set()
        return "break"

    def _count(self, event: tk.Event[tk.Text] | None = None) -> None:
        length = len(self.editor.get("1.0", "end-1c"))
        self.counter.configure(
            text=f"{length} / {MAX_USER_CHARACTERS}",
            foreground="#a13529" if length > MAX_USER_CHARACTERS else MUTED,
        )
        self.editor.edit_modified(False)

    def _render(self) -> None:
        box = self.transcript
        box.configure(state="normal")
        box.delete("1.0", "end")
        session = self.chat.session
        if not session or not session.messages:
            box.insert("end", "¿En qué te puedo ayudar?\n", "welcome")
            box.insert(
                "end",
                "Escribe una pregunta para comenzar."
                if session
                else "Selecciona un modelo de Ollama para empezar.",
                "hint",
            )
        else:
            for message in session.messages:
                user = message.role is ConversationRole.USER
                box.insert(
                    "end", "Tú\n" if user else "IRIS\n", "user" if user else "assistant"
                )
                box.insert("end", _display(message.content) + "\n", "body")
        box.configure(state="disabled")
        box.see("end")

    def _update(self, text: str, error: bool = False) -> None:
        session = self.chat.session
        busy = self.chat.busy
        self.provider.configure(text="Ollama  ·  " + self.chat.provider_status)
        self.status.configure(text=text, foreground="#a13529" if error else TEAL)
        self.model.configure(
            values=self.chat.models,
            state="disabled" if busy or not self.chat.models else "readonly",
        )
        self.model.set(session.model_id if session else "Selecciona un modelo")
        self.refresh.configure(state="disabled" if busy else "normal")
        self.reset.configure(state="disabled" if busy or not session else "normal")
        self.policy.configure(
            text="Continuidad: sí"
            if session and session.continuity_enabled
            else "Continuidad: no",
            state="disabled" if busy or not session else "normal",
        )
        self.editor.configure(state="normal" if self.chat.can_send else "disabled")
        self.send.configure(state="normal" if self.chat.can_send else "disabled")

    def _wait(self, sending: bool) -> None:
        self._update(
            "Generando respuesta… Mensaje sin confirmar."
            if sending
            else "Comprobando Ollama…"
        )
        self.progress.configure(mode="indeterminate")
        self.progress.start(16)
        self._timer = self.root.after(60, self._poll, sending)

    def _poll(self, sending: bool) -> None:
        notice = self.chat.poll()
        if notice is None:
            self._timer = self.root.after(60, self._poll, sending)
            return
        self._timer = None
        self.progress.stop()
        self.progress.configure(mode="determinate", value=0)
        if sending and notice.error:
            notice = Notice("Mensaje sin confirmar. " + notice.text, True)
        self._update(notice.text, notice.error)
        if sending and not notice.error:
            self.editor.delete("1.0", "end")
            self._render()
        if self.chat.can_send:
            self.editor.focus_set()
        elif self.chat.models:
            self.model.focus_set()
        else:
            self.refresh.focus_set()

    def _refresh(self) -> None:
        if not self.chat.busy:
            self.chat.refresh()
            self._wait(False)

    def _select(self, event: tk.Event[ttk.Combobox]) -> None:
        selected = self.model.get()
        if self.chat.busy or selected not in self.chat.models:
            return
        previous = self.chat.session
        if previous and previous.model_id == selected:
            return
        if previous and not messagebox.askyesno(
            "Cambiar modelo",
            "El cambio borra la conversación y el borrador. ¿Empezar otra sesión?",
            parent=self.root,
            default="no",
        ):
            self.model.set(previous.model_id)
            return
        self.chat.select(selected)
        self._update("Modelo seleccionado: " + selected)
        self.editor.delete("1.0", "end")
        self._render()
        self.editor.focus_set()

    def _reset(self) -> None:
        if self.chat.busy or not self.chat.session:
            return
        if messagebox.askyesno(
            "Reiniciar sesión",
            "¿Borrar los turnos y el borrador y desactivar la continuidad?",
            parent=self.root,
            default="no",
        ):
            self.chat.reset()
            self.editor.configure(state="normal")
            self.editor.delete("1.0", "end")
            self._render()
            self._update("Sesión reiniciada.")
            self.editor.focus_set()

    def _continuity(self) -> None:
        session = self.chat.session
        if self.chat.busy or session is None:
            return
        enable = not session.continuity_enabled
        if enable and not messagebox.askyesno(
            "Continuidad temporal",
            "Al alcanzar 8 turnos o 6000 caracteres, IRIS podrá retirar los turnos más antiguos del chat y del contexto al confirmar una respuesta. "
            "Solo se aplica a esta sesión. ¿Permitirlo?",
            parent=self.root,
            default="no",
        ):
            self._update("Se conserva el historial. Continuidad desactivada.")
            return
        self.chat.continuity(enable)
        self._update(
            "Continuidad temporal activada." if enable else "Continuidad desactivada."
        )

    def _send(self, event: tk.Event[tk.Text] | None = None) -> str:
        if self.chat.can_send:
            try:
                self.chat.send(self.editor.get("1.0", "end-1c"))
            except ValueError:
                self._update(
                    f"Escribe un mensaje de hasta {MAX_USER_CHARACTERS} caracteres.",
                    True,
                )
            else:
                self._wait(True)
        return "break"

    def close(self) -> None:
        self.chat.close()
        if self._timer is not None:
            self.root.after_cancel(self._timer)
        self.progress.stop()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    Window(root, DesktopChat(OllamaProvider()))
    root.mainloop()


if __name__ == "__main__":
    main()
