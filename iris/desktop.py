"""Windows conversation window. All Tcl/Tk calls stay on the main thread."""

from __future__ import annotations

import tkinter as tk
import unicodedata
from tkinter import messagebox, ttk

from iris.capabilities import SystemResourceObservation
from iris.capabilities.windows_actions import WindowReference
from iris.desktop_chat import DesktopChat, Notice, ResourcePhase
from iris.intelligence import (
    MAX_USER_CHARACTERS,
    ContextDisclosureProposal,
    ConversationRole,
    ModelUnavailableError,
)
from iris.intelligence.providers import OllamaProvider
from iris.intelligence.resource_intent import ResourceIntent
from iris.windows_intent import WindowsIntent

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


def _reading_text(reading: SystemResourceObservation) -> str:
    def metric(name: str, value: float | None, unit: str) -> str:
        if name in reading.invalid_fields:
            return "dato inválido"
        return "no disponible" if value is None else f"{value} {unit}"

    return (
        f"CPU  {metric('cpu_percent', reading.cpu_percent, '%')}     "
        f"RAM usada  {metric('ram_used_gb', reading.ram_used_gb, 'GiB')}     "
        f"Total  {metric('ram_total_gb', reading.ram_total_gb, 'GiB')}\n"
        f"system.status  ·  {'Completa' if reading.complete else 'Parcial'}  ·  "
        f"{reading.captured_at.isoformat()} UTC"
    )


def _disclosure_dialog(root: tk.Tk, proposal: ContextDisclosureProposal) -> bool:
    """Keep the destination and consent controls outside the scrollable data."""
    dialog = tk.Toplevel(root)
    dialog.title("Explicar la lectura local")
    dialog.transient(root)
    frame = ttk.Frame(dialog, padding=16)
    frame.pack(fill="both", expand=True)
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(1, weight=1)
    ttk.Label(
        frame,
        text=f"Enviar una vez a {proposal.provider_id}  ·  {proposal.model_id}",
        font=(FONT, 11, "bold"),
        wraplength=500,
    ).grid(row=0, column=0, sticky="w")
    view = tk.Text(
        frame, width=62, height=15, font=(FONT, 10), wrap="char", padx=10, pady=8
    )
    view.grid(row=1, column=0, sticky="nsew", pady=10)
    scroll = ttk.Scrollbar(frame, command=view.yview)
    scroll.grid(row=1, column=1, sticky="ns", pady=10)
    view.configure(yscrollcommand=scroll.set)
    view.insert("end", "Pregunta y datos exactos de este turno\n\n")
    view.insert("end", proposal.content + proposal.payload.section)
    if proposal.window.history:
        view.insert("end", "\n\nHistorial que también recibirá el modelo\n")
        for message in proposal.window.history:
            view.insert(
                "end", f"\n{message.role.value} · {_display(message.content)}\n"
            )
    view.configure(state="disabled")
    ttk.Label(
        frame,
        text="La respuesta puede repetir datos de la lectura en el historial temporal.",
        wraplength=500,
    ).grid(row=2, column=0, sticky="w")
    actions = ttk.Frame(frame)
    actions.grid(row=3, column=0, sticky="e", pady=(12, 0))
    approved = False

    def approve() -> None:
        nonlocal approved
        approved = True
        dialog.destroy()

    deny = ttk.Button(actions, text="No enviar", command=dialog.destroy)
    deny.pack(side="left", padx=10)
    ttk.Button(
        actions, text="Autorizar envío", command=approve, style="Send.TButton"
    ).pack(side="left")
    dialog.bind("<Escape>", lambda event: dialog.destroy())
    dialog.grab_set()
    deny.focus_set()
    root.wait_window(dialog)
    return approved


def _select_window_dialog(
    root: tk.Tk, rows: tuple[WindowReference, ...]
) -> WindowReference | None:
    dialog = tk.Toplevel(root)
    dialog.title("Seleccionar una ventana para cerrar")
    dialog.transient(root)
    selected = None
    frame = ttk.Frame(dialog, padding=16)
    frame.pack(fill="both", expand=True)
    ttk.Label(
        frame,
        text="Solo Calculadora y Bloc de notas verificados. Referencias temporales.",
    ).pack()
    listing = tk.Listbox(
        frame, width=70, height=min(12, max(3, len(rows))), exportselection=False
    )
    listing.pack(fill="both", expand=True, pady=10)
    for row in rows:
        listing.insert(
            "end",
            f"{row.number} · {row.identity.application} · {_display(row.identity.title)}",
        )

    def choose() -> None:
        nonlocal selected
        indexes = listing.curselection()  # type: ignore[no-untyped-call]
        if len(indexes) == 1:
            selected = rows[indexes[0]]
            dialog.destroy()

    ttk.Button(frame, text="Seleccionar", command=choose).pack(side="right")
    ttk.Button(frame, text="Cancelar", command=dialog.destroy).pack(side="right")
    dialog.bind("<Escape>", lambda e: dialog.destroy())
    dialog.grab_set()
    listing.focus_set()
    root.wait_window(dialog)
    return selected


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
        self.local = ttk.Frame(card, padding=10)
        self.local.grid(row=2, column=0, columnspan=2, sticky="ew")
        self.local.columnconfigure(0, weight=1)
        self.metrics = ttk.Label(self.local, foreground=INK)
        self.metrics.grid(row=0, column=0, sticky="ew")
        self.metrics.bind(
            "<Configure>",
            lambda e: self.metrics.configure(wraplength=max(e.width - 8, 100)),
        )
        self.explain = ttk.Button(
            self.local, text="Pedir explicación…", command=self._explain
        )
        self.explain.grid(row=0, column=1, padx=(8, 0))
        self.local.grid_remove()
        self.window_list = ttk.Label(card, foreground=INK, wraplength=650)
        self.window_list.grid(row=3, column=0, columnspan=2, sticky="ew", padx=10)
        self.window_list.grid_remove()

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
            text="El chat envía a Ollama tu mensaje y turnos recientes. La consulta local de CPU y RAM requiere permiso y se comparte solo con otra aprobación.",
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
        self._enable_send()

    def _enable_send(self) -> None:
        enabled = not self.chat.busy and (
            self.chat.can_send or bool(self.editor.get("1.0", "end-1c").strip())
        )
        self.send.configure(state="normal" if enabled else "disabled")

    def _render(self) -> None:
        box = self.transcript
        box.configure(state="normal")
        box.delete("1.0", "end")
        session = self.chat.session
        if not session or not session.messages:
            box.insert("end", "¿En qué te puedo ayudar?\n", "welcome")
            box.insert(
                "end",
                "Prueba «Revisa mi CPU y RAM» para una lectura local sin modelo. "
                "Para conversar, selecciona un modelo de Ollama.",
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
        self.reset.configure(
            state="disabled"
            if busy or not (session or self.chat.reading or self.chat.window_rows)
            else "normal"
        )
        self.policy.configure(
            text="Continuidad: sí"
            if session and session.continuity_enabled
            else "Continuidad: no",
            state="disabled" if busy or not session else "normal",
        )
        self.editor.configure(state="disabled" if busy else "normal")
        self._enable_send()
        if self.chat.window_rows:
            self.window_list.configure(
                text="Ventanas locales · referencias válidas durante 120 s\n"
                + "\n".join(
                    f"{r.number} · {r.identity.application} · {_display(r.identity.title)}"
                    for r in self.chat.window_rows
                )
            )
            self.window_list.grid()
        else:
            self.window_list.grid_remove()
        if self.chat.reading:
            self.metrics.configure(text=_reading_text(self.chat.reading))
            self.local.grid()
            if self.chat.phase is ResourcePhase.COMPLETE and self.chat.can_send:
                self.explain.grid()
            else:
                self.explain.grid_remove()
        else:
            self.metrics.configure(text="")
            self.local.grid_remove()

    def _wait(self, sending: bool) -> None:
        self._update(
            "Operación local de Windows en curso…"
            if self.chat._local_running is not None
            else "Consultando CPU y RAM…"
            if self.chat.phase is ResourcePhase.OBSERVING
            else "Generando explicación…"
            if self.chat.phase is ResourcePhase.EXPLAINING
            else "Generando respuesta… Mensaje sin confirmar."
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
        if notice.windows is not None:
            text = notice.text
            if notice.windows.limited:
                text += " Lista limitada por tiempo o cantidad."
            if notice.windows.operation == "window.list" and not notice.windows.windows:
                text += " No hay ventanas verificadas disponibles."
            self._update(text, notice.error)
            self.editor.delete("1.0", "end")
            self.editor.focus_set()
            return
        if notice.phase is ResourcePhase.EXPLANATION_FAILED:
            notice = Notice("Explicación sin confirmar. " + notice.text, True)
        elif notice.phase is ResourcePhase.EXPLAINED:
            notice = Notice("Explicación del modelo. " + notice.text)
            self._render()
        elif sending and notice.error and notice.phase is None:
            notice = Notice("Mensaje sin confirmar. " + notice.text, True)
        self._update(notice.text, notice.error)
        if sending and not notice.error:
            self.editor.delete("1.0", "end")
            self._render()
        if self.chat.can_send or not self.chat.models:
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
        if self.chat.busy or not (
            self.chat.session or self.chat.reading or self.chat.window_rows
        ):
            return
        if messagebox.askyesno(
            "Reiniciar sesión",
            "¿Borrar los turnos, la lectura y el borrador y desactivar la continuidad?",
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
        if not self.chat.busy and not self.chat.closed:
            try:
                message = self.editor.get("1.0", "end-1c")
                intent = self.chat.send(message)
            except ModelUnavailableError:
                self._update(
                    "Selecciona un modelo para conversar. Puedes pedir «Revisa mi CPU y RAM» sin modelo.",
                    True,
                )
            except ValueError:
                self._update(
                    f"Escribe un mensaje de hasta {MAX_USER_CHARACTERS} caracteres.",
                    True,
                )
            else:
                if isinstance(intent, WindowsIntent):
                    self._windows_request(intent)
                    return "break"
                if intent in (
                    ResourceIntent.AMBIGUOUS,
                    ResourceIntent.CLARIFY_LOCAL_RESOURCE,
                ):
                    self._update(
                        "¿Quieres una medición local? Escribe «Revisa mi CPU y RAM» o reformula tu pregunta."
                    )
                    return "break"
                if intent is ResourceIntent.MATCH:
                    self._update("Esperando permiso para una lectura local.")
                    approved = messagebox.askyesno(
                        "Consulta local de CPU y RAM",
                        "¿Permites una sola lectura de CPU y RAM de este equipo?\n\n"
                        "system.status consulta el estado general del equipo en modo de solo lectura. "
                        "IRIS mostrará CPU, RAM y hora de captura. No se enviará nada a Ollama.",
                        parent=self.root,
                        default="no",
                    )
                    if self.chat.closed:
                        return "break"
                    self.chat.observation_consent(approved)
                    if self.chat.phase is ResourcePhase.OBSERVATION_FAILED:
                        self._update("No se pudo iniciar la consulta local.", True)
                        return "break"
                    if self.chat.phase is ResourcePhase.DENIED:
                        self._update(
                            "Consulta denegada. No se realizó ninguna lectura."
                        )
                        return "break"
                self._wait(True)
        return "break"

    def _windows_request(self, intent: WindowsIntent) -> None:
        if intent is WindowsIntent.CLARIFY:
            self._update(
                "Solicitud sin ejecutar. Usa «Abre calculadora», «Abre bloc de notas», «Lista ventanas» o «Cierra ventana»."
            )
            return
        if intent is WindowsIntent.OPEN:
            self._wait(False)
            return
        if intent is WindowsIntent.LIST:
            self._update("Esperando permiso para enumerar ventanas.")
            approved = messagebox.askyesno(
                "Lista local de ventanas",
                "¿Permites observar una vez hasta 20 ventanas verificadas de Calculadora y Bloc de notas? "
                "Los títulos se mostrarán localmente y no se enviarán al modelo.",
                parent=self.root,
                default="no",
            )
        else:
            if not self.chat.window_rows:
                self.chat.action_consent(False)
                self._update(
                    "Primero solicita «Lista ventanas» y autoriza la observación."
                )
                return
            self._update("Selecciona una única ventana.")
            selected = _select_window_dialog(self.root, self.chat.window_rows)
            if self.chat.closed:
                return
            if selected is None:
                notice = self.chat.action_consent(False)
                assert notice is not None
                self._update(notice.text)
                return
            try:
                self.chat.select_window(selected)
            except ValueError:
                self.chat.windows_actions.deny()
                self._update("La selección caducó. Solicita otra lista.", True)
                return
            approved = messagebox.askyesno(
                "Cerrar una ventana",
                f"¿Solicitar el cierre normal de la ventana {selected.number} de {selected.identity.application}?\n"
                f"{_display(selected.identity.title)}\n\n"
                "La aplicación decide si debe guardar. IRIS no descartará ni confirmará diálogos. "
                "La identidad se volverá a comprobar antes del envío.",
                parent=self.root,
                default="no",
            )
        if self.chat.closed:
            return
        notice = self.chat.action_consent(approved)
        if notice is not None:
            self._update(notice.text, notice.error)
        else:
            self._wait(False)

    def _explain(self) -> None:
        if self.chat.busy or self.chat.phase is not ResourcePhase.COMPLETE:
            return
        try:
            proposal = self.chat.preview()
        except Exception:
            self._update(
                "No se puede preparar el envío. Revisa el límite de contexto y la vigencia de la lectura.",
                True,
            )
            return
        self._update("Esperando autorización para enviar la lectura.")
        if _display(proposal.content) != proposal.content:
            self.chat.disclosure_consent(proposal, False)
            self._update(
                "La pregunta contiene caracteres que impiden mostrar el envío exacto.",
                True,
            )
            return
        approved = _disclosure_dialog(self.root, proposal)
        if self.chat.closed:
            return
        try:
            self.chat.disclosure_consent(proposal, approved)
        except ValueError:
            self._update("La propuesta ya no corresponde a la sesión.", True)
            return
        if not approved:
            self._update("Envío rechazado. La lectura permanece local.")
        else:
            self._wait(False)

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
