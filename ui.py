"""
ui.py
-----
Tkinter/ttk GUI for the Job Tracker application.

Architecture
------------
* ``JobTrackerApp``     — root window + top-level layout wiring
* ``ToolbarFrame``      — search bar, filter controls, action buttons
* ``TableFrame``        — paginated treeview + pagination controls
* ``StatsBar``          — bottom status / stats bar
* ``ApplicationDialog`` — modal Add / Edit form
* ``ConfirmDialog``     — generic yes/no confirmation modal
* ``theme``             — colour / font constants
"""

from __future__ import annotations

import logging
import sys
import tkinter as tk
import tkinter.filedialog as fd
import tkinter.messagebox as mb
import webbrowser
from datetime import date
from tkinter import ttk
from typing import Callable, Optional

from config import APP_TITLE, APP_VERSION, PAGE_SIZE
from controller import (
    DuplicateApplicationError,
    JobTrackerController,
    ValidationError,
)
from models import ApplicationStatus, JobApplication

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────── #
#  Theme / design tokens                                                       #
# ─────────────────────────────────────────────────────────────────────────── #


class theme:  # noqa: N801  (intentional lower-case namespace)
    BG          = "#0f1117"        # near-black background
    BG2         = "#1a1d27"        # slightly lighter surface
    BG3         = "#232636"        # card / panel bg
    BORDER      = "#2e3248"        # subtle border
    ACCENT      = "#7c6af7"        # violet accent
    ACCENT2     = "#5b53d4"        # darker violet (hover)
    TEXT        = "#e8e8f0"        # primary text
    TEXT2       = "#9395a5"        # secondary / muted text
    TEXT3       = "#5c5e70"        # disabled / placeholder
    SUCCESS     = "#4ade80"        # green
    WARNING     = "#facc15"        # yellow
    DANGER      = "#f87171"        # red
    INFO        = "#60a5fa"        # blue

    STATUS_COLORS = {
        "Applied":      "#60a5fa",
        "Interviewing": "#facc15",
        "Offer":        "#4ade80",
        "Rejected":     "#f87171",
    }

    FONT_FAMILY = "Helvetica Neue" if sys.platform == "darwin" else (
        "DejaVu Sans" if sys.platform.startswith("linux") else "Segoe UI"
    )

    FONT_BODY   = (FONT_FAMILY, 12)
    FONT_SMALL  = (FONT_FAMILY, 11)
    FONT_LABEL  = (FONT_FAMILY, 11, "bold")
    FONT_TITLE  = (FONT_FAMILY, 22, "bold")
    FONT_MONO   = ("Menlo", 11) if sys.platform == "darwin" else (
        ("DejaVu Sans Mono", 11) if sys.platform.startswith("linux") else ("Courier New", 11)
    )
    
    # --- UPDATED BUTTON TOKENS ---
    BUTTON_PRIMARY_BG    = ACCENT
    BUTTON_PRIMARY_HOV   = ACCENT2
    BUTTON_SECONDARY_BG  = "#2e3248"  # Matches border color for a nice slate gray
    BUTTON_SECONDARY_HOV = "#3f445e"  # Slightly lighter gray for hover
    BUTTON_SECONDARY_FG  = "#ffffff"
    BUTTON_DISABLED_BG   = "#1a1d27"
    BUTTON_DISABLED_FG   = "#5c5e70"
    BUTTON_TEXT_FG       = "#111111" if sys.platform == "darwin" else "#ffffff"


# ─────────────────────────────────────────────────────────────────────────── #
#  Styled widget helpers                                                        #
# ─────────────────────────────────────────────────────────────────────────── #

def _btn(
    parent: tk.Widget,
    text: str,
    command: Callable,
    style: str = "Accent.TButton",
    **kw,
) -> ttk.Button:
    b = ttk.Button(parent, text=text, command=command, style=style, **kw)
    return b


def _label(parent: tk.Widget, text: str, style: str = "Body.TLabel", **kw) -> ttk.Label:
    return ttk.Label(parent, text=text, style=style, **kw)


def _entry(parent: tk.Widget, textvariable: tk.StringVar, **kw) -> ttk.Entry:
    return ttk.Entry(parent, textvariable=textvariable, style="Dark.TEntry", **kw)

# ─────────────────────────────────────────────────────────────────────────── #
#  Styled widget helpers                                                        #
# ─────────────────────────────────────────────────────────────────────────── #

def create_modern_button(parent: tk.Widget, text: str, command: Callable, is_primary: bool = False, **kw) -> tk.Button:
    """Creates a modern flat button with hover effects."""
    bg_color = theme.BUTTON_PRIMARY_BG if is_primary else theme.BUTTON_SECONDARY_BG
    hov_color = theme.BUTTON_PRIMARY_HOV if is_primary else theme.BUTTON_SECONDARY_HOV

    style_kw = {
        "font": (theme.FONT_FAMILY, 11, "bold"),
        "padx": 16,
        "pady": 8,
    }
    style_kw.update(kw)

    btn = tk.Button(
        parent, text=text, command=command,
        bg=bg_color, fg=theme.BUTTON_TEXT_FG,
        activebackground=hov_color, activeforeground=theme.BUTTON_TEXT_FG,
        disabledforeground=theme.BUTTON_DISABLED_FG,
        relief="flat", bd=0, highlightthickness=0,
        cursor="hand2", **style_kw
    )
    
    # Add Hover Events
    def on_enter(e):
        if btn['state'] != 'disabled':
            btn.config(bg=hov_color)
            
    def on_leave(e):
        if btn['state'] != 'disabled':
            btn.config(bg=bg_color)

    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    
    return btn


# ─────────────────────────────────────────────────────────────────────────── #
#  ApplicationDialog — Add / Edit modal                                        #
# ─────────────────────────────────────────────────────────────────────────── #

class ApplicationDialog(tk.Toplevel):
    """Modal form for creating or editing a JobApplication."""

    def __init__(
        self,
        parent: tk.Widget,
        controller: JobTrackerController,
        app: Optional[JobApplication] = None,
        on_success: Optional[Callable] = None,
    ) -> None:
        super().__init__(parent)
        self._ctrl = controller
        self._existing = app
        self._on_success = on_success
        self._editing = app is not None

        title = "Edit Application" if self._editing else "Add Application"
        self.title(title)
        self.configure(bg=theme.BG)
        self.resizable(False, False)
        self.grab_set()           # modal
        self.focus_set()

        self._build()
        self._populate()
        self._center()

    # ── Layout ────────────────────────────────────────────────────────── #

    def _build(self) -> None:
        pad = {"padx": 24, "pady": 6}

        # ── Header ────────────────────────────────────────────────────── #
        hdr = tk.Frame(self, bg=theme.BG3, padx=24, pady=16)
        hdr.pack(fill="x")
        icon = "✏️" if self._editing else "➕"
        tk.Label(
            hdr, text=f"{icon}  {'Edit' if self._editing else 'Add'} Application",
            bg=theme.BG3, fg=theme.TEXT,
            font=(theme.FONT_FAMILY, 15, "bold"),
        ).pack(anchor="w")

        # ── Form body ─────────────────────────────────────────────────── #
        body = tk.Frame(self, bg=theme.BG, padx=4, pady=4)
        body.pack(fill="both", expand=True)

        self._vars: dict[str, tk.StringVar] = {
            "company_name": tk.StringVar(),
            "job_title":    tk.StringVar(),
            "location":     tk.StringVar(),
            "job_link":     tk.StringVar(),
            "status":       tk.StringVar(value=ApplicationStatus.APPLIED.value),
            "date_applied": tk.StringVar(value=date.today().isoformat()),
            "notes":        tk.StringVar(),
        }

        field_cfg = [
            ("Company Name *", "company_name", "entry"),
            ("Job Title *",    "job_title",    "entry"),
            ("Location",       "location",     "entry"),
            ("Job Link (URL)", "job_link",     "entry"),
            ("Status *",       "status",       "combo"),
            ("Date Applied *", "date_applied", "entry"),
        ]

        for row_idx, (label, key, widget_type) in enumerate(field_cfg):
            tk.Label(
                body, text=label, bg=theme.BG, fg=theme.TEXT2,
                font=theme.FONT_LABEL, anchor="w",
            ).grid(row=row_idx, column=0, sticky="w", **pad)

            if widget_type == "entry":
                w = tk.Entry(
                    body, textvariable=self._vars[key],
                    bg=theme.BG3, fg=theme.TEXT, insertbackground=theme.TEXT,
                    relief="flat", bd=0,
                    font=theme.FONT_BODY, highlightthickness=1,
                    highlightbackground=theme.BORDER,
                    highlightcolor=theme.ACCENT,
                )
                w.grid(row=row_idx, column=1, sticky="ew", **pad)
            else:
                w = ttk.Combobox(
                    body, textvariable=self._vars[key],
                    values=ApplicationStatus.values(),
                    state="readonly", font=theme.FONT_BODY,
                )
                w.grid(row=row_idx, column=1, sticky="ew", **pad)

        # Notes (multi-line)
        notes_row = len(field_cfg)
        tk.Label(
            body, text="Notes", bg=theme.BG, fg=theme.TEXT2,
            font=theme.FONT_LABEL, anchor="nw",
        ).grid(row=notes_row, column=0, sticky="nw", **pad)

        self._notes_text = tk.Text(
            body, height=4, width=40,
            bg=theme.BG3, fg=theme.TEXT, insertbackground=theme.TEXT,
            relief="flat", bd=0, font=theme.FONT_BODY,
            highlightthickness=1,
            highlightbackground=theme.BORDER,
            highlightcolor=theme.ACCENT,
            wrap="word",
        )
        self._notes_text.grid(row=notes_row, column=1, sticky="ew", **pad)
        body.columnconfigure(1, weight=1)

        # ── Error label ───────────────────────────────────────────────── #
        self._error_var = tk.StringVar()
        self._error_lbl = tk.Label(
            body, textvariable=self._error_var,
            bg=theme.BG, fg=theme.DANGER,
            font=theme.FONT_SMALL, wraplength=380, justify="left",
        )
        self._error_lbl.grid(row=notes_row + 1, column=0, columnspan=2, sticky="w", padx=24, pady=4)

        # ── Action row ────────────────────────────────────────────────── #
        # ── Action row ────────────────────────────────────────────────── #
        actions = tk.Frame(self, bg=theme.BG, pady=12)
        actions.pack(fill="x")
        
        cancel_btn = create_modern_button(
            actions, text="Cancel", command=self.destroy, is_primary=False
        )
        cancel_btn.pack(side="right", padx=(4, 24))
        
        save_lbl = "Save Changes" if self._editing else "Add Application"
        save_btn = create_modern_button(
            actions, text=save_lbl, command=self._submit, is_primary=True
        )
        save_btn.pack(side="right", padx=4)

    def _populate(self) -> None:
        """Pre-fill form fields when editing an existing record."""
        if not self._existing:
            return
        a = self._existing
        self._vars["company_name"].set(a.company_name)
        self._vars["job_title"].set(a.job_title)
        self._vars["location"].set(a.location)
        self._vars["job_link"].set(a.job_link)
        self._vars["status"].set(a.status)
        self._vars["date_applied"].set(a.date_applied)
        self._notes_text.insert("1.0", a.notes)

    def _center(self) -> None:
        self.update_idletasks()
        pw = self.master.winfo_rootx() + self.master.winfo_width() // 2
        ph = self.master.winfo_rooty() + self.master.winfo_height() // 2
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"+{pw - w // 2}+{ph - h // 2}")

    # ── Submit ────────────────────────────────────────────────────────── #

    def _submit(self) -> None:
        self._error_var.set("")
        notes = self._notes_text.get("1.0", "end-1c")

        if self._editing and self._existing:
            app = JobApplication(
                id=self._existing.id,
                company_name=self._vars["company_name"].get(),
                job_title=self._vars["job_title"].get(),
                location=self._vars["location"].get(),
                job_link=self._vars["job_link"].get(),
                status=self._vars["status"].get(),
                date_applied=self._vars["date_applied"].get(),
                notes=notes,
            )
            try:
                self._ctrl.update(app)
            except (ValidationError, DuplicateApplicationError, ValueError) as exc:
                self._error_var.set(str(exc))
                return
        else:
            app = JobApplication(
                company_name=self._vars["company_name"].get(),
                job_title=self._vars["job_title"].get(),
                location=self._vars["location"].get(),
                job_link=self._vars["job_link"].get(),
                status=self._vars["status"].get(),
                date_applied=self._vars["date_applied"].get(),
                notes=notes,
            )
            try:
                self._ctrl.add(app)
            except (ValidationError, DuplicateApplicationError) as exc:
                self._error_var.set(str(exc))
                return

        if self._on_success:
            self._on_success()
        self.destroy()


# ─────────────────────────────────────────────────────────────────────────── #
#  ToolbarFrame                                                                 #
# ─────────────────────────────────────────────────────────────────────────── #

class ToolbarFrame(tk.Frame):
    """Search bar, filter controls, and CRUD action buttons."""

    def __init__(
        self,
        parent: tk.Widget,
        on_search: Callable[[str, str, str, bool], None],
        on_add: Callable,
        on_edit: Callable,
        on_delete: Callable,
        on_refresh: Callable,
        on_export: Callable,
    ) -> None:
        super().__init__(parent, bg=theme.BG2, padx=12, pady=10)
        self._on_search = on_search
        self._query_var = tk.StringVar()
        self._status_var = tk.StringVar(value="All")
        self._sort_var = tk.StringVar(value="date_applied")
        self._asc_var = tk.BooleanVar(value=False)

        self._build(on_add, on_edit, on_delete, on_refresh, on_export)

        # Trigger search on any filter change
        for var in (self._query_var, self._status_var, self._sort_var, self._asc_var):
            var.trace_add("write", lambda *_: self._fire())

    def _build(self, on_add, on_edit, on_delete, on_refresh, on_export) -> None:
        # ── Row 1: search + filters ────────────────────────────────────── #
        row1 = tk.Frame(self, bg=theme.BG2)
        row1.pack(fill="x", pady=(0, 8))

        # Search icon label
        tk.Label(row1, text="🔍", bg=theme.BG2, fg=theme.TEXT2, font=(theme.FONT_FAMILY, 13)).pack(side="left", padx=(0, 4))

        search_frame = tk.Frame(row1, bg=theme.BG3, highlightbackground=theme.BORDER, highlightthickness=1)
        search_frame.pack(side="left", fill="x", expand=True)
        search_entry = tk.Entry(
            search_frame, textvariable=self._query_var,
            bg=theme.BG3, fg=theme.TEXT, insertbackground=theme.TEXT,
            relief="flat", bd=6, font=theme.FONT_BODY,
            highlightthickness=0,
        )
        search_entry.pack(fill="x", expand=True)
        search_entry.insert(0, "")

        # Placeholder behaviour
        def _on_focus_in(e):
            if search_entry.get() == "Search by company, role, or location…":
                search_entry.delete(0, "end")
                search_entry.config(fg=theme.TEXT)

        def _on_focus_out(e):
            if not search_entry.get():
                search_entry.insert(0, "Search by company, role, or location…")
                search_entry.config(fg=theme.TEXT3)

        search_entry.insert(0, "Search by company, role, or location…")
        search_entry.config(fg=theme.TEXT3)
        search_entry.bind("<FocusIn>", _on_focus_in)
        search_entry.bind("<FocusOut>", _on_focus_out)

        # Status filter
        tk.Label(row1, text="Status:", bg=theme.BG2, fg=theme.TEXT2, font=theme.FONT_SMALL).pack(side="left", padx=(12, 4))
        status_cb = ttk.Combobox(
            row1, textvariable=self._status_var,
            values=["All"] + ApplicationStatus.values(),
            state="readonly", width=13, font=theme.FONT_SMALL,
        )
        status_cb.pack(side="left")

        # Sort
        tk.Label(row1, text="Sort:", bg=theme.BG2, fg=theme.TEXT2, font=theme.FONT_SMALL).pack(side="left", padx=(12, 4))
        sort_cb = ttk.Combobox(
            row1, textvariable=self._sort_var,
            values=["date_applied", "company_name"],
            state="readonly", width=13, font=theme.FONT_SMALL,
        )
        sort_cb.pack(side="left")

        asc_chk = tk.Checkbutton(
            row1, text="Asc", variable=self._asc_var,
            bg=theme.BG2, fg=theme.TEXT2,
            activebackground=theme.BG2, activeforeground=theme.TEXT,
            selectcolor=theme.BG3, relief="flat",
            font=theme.FONT_SMALL,
        )
        asc_chk.pack(side="left", padx=6)

        # ── Row 2: action buttons ──────────────────────────────────────── #
        # ── Row 2: action buttons ──────────────────────────────────────── #
        row2 = tk.Frame(self, bg=theme.BG2)
        row2.pack(fill="x", pady=(8, 0)) # Added a tiny bit of top padding here for breathing room

        # Using our new global helper
        create_modern_button(row2, "＋  Add",    on_add,    is_primary=True).pack(side="left", padx=(0, 6))
        create_modern_button(row2, "✏️  Edit",   on_edit,   is_primary=False).pack(side="left", padx=(0, 6))
        create_modern_button(row2, "🗑  Delete", on_delete, is_primary=False).pack(side="left", padx=(0, 6))
        create_modern_button(row2, "↻  Refresh", on_refresh, is_primary=False).pack(side="left", padx=(0, 6))
        create_modern_button(row2, "⬇  Export", on_export,  is_primary=False).pack(side="right")

    def _fire(self) -> None:
        raw_q = self._query_var.get()
        if raw_q == "Search by company, role, or location…":
            raw_q = ""
        self._on_search(raw_q, self._status_var.get(), self._sort_var.get(), self._asc_var.get())

    def get_query(self) -> str:
        q = self._query_var.get()
        return "" if q == "Search by company, role, or location…" else q

    def get_status(self) -> str:
        return self._status_var.get()

    def get_sort(self) -> tuple[str, bool]:
        return self._sort_var.get(), self._asc_var.get()


# ─────────────────────────────────────────────────────────────────────────── #
#  TableFrame                                                                   #
# ─────────────────────────────────────────────────────────────────────────── #

COLUMNS = ("company_name", "job_title", "location", "status", "date_applied", "notes")
COL_HEADERS = {
    "company_name": "Company",
    "job_title":    "Role",
    "location":     "Location",
    "status":       "Status",
    "date_applied": "Applied",
    "notes":        "Notes",
}
COL_WIDTHS = {
    "company_name": 180,
    "job_title":    200,
    "location":     130,
    "status":        90,
    "date_applied":  90,
    "notes":        220,
}


class TableFrame(tk.Frame):
    """Paginated Treeview for displaying job applications."""

    def __init__(self, parent: tk.Widget, on_double_click: Callable) -> None:
        super().__init__(parent, bg=theme.BG)
        self._page = 0
        self._total = 0
        self._data: list[JobApplication] = []
        self._selected_id: Optional[str] = None
        self._on_double_click = on_double_click
        self._build()

    def _build(self) -> None:
        # ── Treeview + scrollbars ─────────────────────────────────────── #
        tree_frame = tk.Frame(self, bg=theme.BG)
        tree_frame.pack(fill="both", expand=True)

        vsb = ttk.Scrollbar(tree_frame, orient="vertical")
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal")

        self._tree = ttk.Treeview(
            tree_frame,
            columns=COLUMNS,
            show="headings",
            selectmode="browse",
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set,
            style="Dark.Treeview",
        )
        vsb.config(command=self._tree.yview)
        hsb.config(command=self._tree.xview)

        for col in COLUMNS:
            self._tree.heading(col, text=COL_HEADERS[col], anchor="w")
            self._tree.column(col, width=COL_WIDTHS[col], minwidth=60, anchor="w")

        self._tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)

        self._tree.bind("<<TreeviewSelect>>", self._on_select)
        self._tree.bind("<Double-1>", lambda _: self._on_double_click())
        self._tree.bind("<Return>", lambda _: self._on_double_click())

        # ── Pagination bar ────────────────────────────────────────────── #
        self._pager = tk.Frame(self, bg=theme.BG2, pady=6)
        self._pager.pack(fill="x")
        
        self._prev_btn = create_modern_button(self._pager, "◀  Prev", self._prev_page, is_primary=False, font=theme.FONT_SMALL, padx=10, pady=4)
        self._prev_btn.pack(side="left", padx=12)
        
        self._page_lbl = tk.Label(self._pager, text="", bg=theme.BG2, fg=theme.TEXT2, font=theme.FONT_SMALL)
        self._page_lbl.pack(side="left")
        
        self._next_btn = create_modern_button(self._pager, "Next  ▶", self._next_page, is_primary=False, font=theme.FONT_SMALL, padx=10, pady=4)
        self._next_btn.pack(side="left", padx=12)
        
        self._count_lbl = tk.Label(self._pager, text="", bg=theme.BG2, fg=theme.TEXT2, font=theme.FONT_SMALL)
        self._count_lbl.pack(side="right", padx=12)

    def load(self, records: list[JobApplication]) -> None:
        """Replace the current dataset and redraw."""
        self._data = records
        self._total = len(records)
        self._page = 0
        self._refresh_view()

    def _refresh_view(self) -> None:
        # Clear existing rows
        for item in self._tree.get_children():
            self._tree.delete(item)

        start = self._page * PAGE_SIZE
        end = start + PAGE_SIZE
        page_data = self._data[start:end]

        for app in page_data:
            tag = app.status.lower().replace(" ", "_")
            values = (
                app.company_name,
                app.job_title,
                app.location,
                app.status,
                app.date_applied,
                app.notes[:80] + ("…" if len(app.notes) > 80 else ""),
            )
            self._tree.insert("", "end", iid=app.id, values=values, tags=(tag,))

        # Status tag colours
        for status, color in theme.STATUS_COLORS.items():
            tag = status.lower().replace(" ", "_")
            self._tree.tag_configure(tag, foreground=color)

        # Restore selection
        if self._selected_id and self._tree.exists(self._selected_id):
            self._tree.selection_set(self._selected_id)
            self._tree.see(self._selected_id)
        else:
            self._selected_id = None

        total_pages = max(1, (self._total + PAGE_SIZE - 1) // PAGE_SIZE)
        self._page_lbl.config(text=f"Page {self._page + 1} of {total_pages}")
        self._count_lbl.config(text=f"{self._total} application{'s' if self._total != 1 else ''}")
        self._prev_btn.config(state="normal" if self._page > 0 else "disabled")
        self._next_btn.config(state="normal" if end < self._total else "disabled")

        # Handle disabled states visually
        if self._page > 0:
            self._prev_btn.config(
                state="normal",
                bg=theme.BUTTON_SECONDARY_BG,
                fg=theme.BUTTON_TEXT_FG,
                activeforeground=theme.BUTTON_TEXT_FG,
                cursor="hand2",
            )
        else:
            self._prev_btn.config(
                state="disabled",
                bg=theme.BUTTON_DISABLED_BG,
                disabledforeground=theme.BUTTON_DISABLED_FG,
                cursor="arrow",
            )
            
        if end < self._total:
            self._next_btn.config(
                state="normal",
                bg=theme.BUTTON_SECONDARY_BG,
                fg=theme.BUTTON_TEXT_FG,
                activeforeground=theme.BUTTON_TEXT_FG,
                cursor="hand2",
            )
        else:
            self._next_btn.config(
                state="disabled",
                bg=theme.BUTTON_DISABLED_BG,
                disabledforeground=theme.BUTTON_DISABLED_FG,
                cursor="arrow",
            )

    def _on_select(self, _event) -> None:
        sel = self._tree.selection()
        self._selected_id = sel[0] if sel else None

    def get_selected_id(self) -> Optional[str]:
        sel = self._tree.selection()
        return sel[0] if sel else None

    def _prev_page(self) -> None:
        if self._page > 0:
            self._page -= 1
            self._refresh_view()

    def _next_page(self) -> None:
        if (self._page + 1) * PAGE_SIZE < self._total:
            self._page += 1
            self._refresh_view()


# ─────────────────────────────────────────────────────────────────────────── #
#  StatsBar                                                                     #
# ─────────────────────────────────────────────────────────────────────────── #

class StatsBar(tk.Frame):
    """Bottom bar showing application status counts."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg=theme.BG3, padx=16, pady=8)
        self._labels: dict[str, tk.Label] = {}
        self._build()

    def _build(self) -> None:
        for status in ApplicationStatus.values():
            color = theme.STATUS_COLORS.get(status, theme.TEXT2)
            dot = tk.Label(self, text="●", bg=theme.BG3, fg=color, font=(theme.FONT_FAMILY, 9))
            dot.pack(side="left", padx=(0, 2))
            lbl = tk.Label(self, text=f"{status}: 0", bg=theme.BG3, fg=theme.TEXT2, font=theme.FONT_SMALL)
            lbl.pack(side="left", padx=(0, 16))
            self._labels[status] = lbl

        self._file_lbl = tk.Label(self, text="", bg=theme.BG3, fg=theme.TEXT3, font=theme.FONT_SMALL)
        self._file_lbl.pack(side="right")

    def update_stats(self, counts: dict[str, int], csv_path: str = "") -> None:
        for status, count in counts.items():
            if status in self._labels:
                self._labels[status].config(text=f"{status}: {count}")
        if csv_path:
            self._file_lbl.config(text=f"📁  {csv_path}")


# ─────────────────────────────────────────────────────────────────────────── #
#  JobTrackerApp — root window                                                  #
# ─────────────────────────────────────────────────────────────────────────── #

class JobTrackerApp(tk.Tk):
    """Main application window."""

    def __init__(self, controller: JobTrackerController, csv_path: str) -> None:
        super().__init__()
        self._ctrl = controller
        self._csv_path = csv_path

        self.title(f"{APP_TITLE}  v{APP_VERSION}")
        self.configure(bg=theme.BG)
        self.minsize(960, 600)
        self.geometry("1200x700")

        self._apply_styles()
        self._build()
        self._refresh()

    # ── ttk style sheet ───────────────────────────────────────────────── #

    def _apply_styles(self) -> None:
        s = ttk.Style(self)
        s.theme_use("clam")

        bg, bg2, bg3 = theme.BG, theme.BG2, theme.BG3
        txt, txt2 = theme.TEXT, theme.TEXT2
        acc, brd = theme.ACCENT, theme.BORDER

        # Treeview
        s.configure("Dark.Treeview",
                     background=bg2, foreground=txt,
                     fieldbackground=bg2,
                     rowheight=32, borderwidth=0,
                     relief="flat",
                     font=theme.FONT_BODY)
        s.configure("Dark.Treeview.Heading",
                     background=bg3, foreground=txt2,
                     relief="flat", borderwidth=0,
                     font=theme.FONT_LABEL)
        s.map("Dark.Treeview",
              background=[("selected", acc)],
              foreground=[("selected", "white")])
        s.map("Dark.Treeview.Heading",
              background=[("active", brd)])

        # Combobox
        s.configure("TCombobox",
                     fieldbackground=bg3, background=bg3,
                     foreground=txt, selectbackground=acc,
                     arrowcolor=txt2, bordercolor=brd,
                     lightcolor=bg3, darkcolor=bg3,
                     relief="flat")
        s.map("TCombobox",
              fieldbackground=[("readonly", bg3)],
              foreground=[("readonly", txt)])
        self.option_add("*TCombobox*Listbox.background", bg3)
        self.option_add("*TCombobox*Listbox.foreground", txt)
        self.option_add("*TCombobox*Listbox.selectBackground", acc)
        self.option_add("*TCombobox*Listbox.font", theme.FONT_BODY)

        # Scrollbars
        s.configure("Vertical.TScrollbar",
                     background=bg3, troughcolor=bg2, arrowcolor=txt2,
                     bordercolor=bg2, darkcolor=bg3, lightcolor=bg3)
        s.configure("Horizontal.TScrollbar",
                     background=bg3, troughcolor=bg2, arrowcolor=txt2,
                     bordercolor=bg2, darkcolor=bg3, lightcolor=bg3)

    # ── Layout ────────────────────────────────────────────────────────── #

    def _build(self) -> None:
        # Header
        hdr = tk.Frame(self, bg=theme.BG3, padx=20, pady=14)
        hdr.pack(fill="x")

        tk.Label(
            hdr, text="📋  Job Tracker",
            bg=theme.BG3, fg=theme.TEXT,
            font=(theme.FONT_FAMILY, 18, "bold"),
        ).pack(side="left")

        tk.Label(
            hdr, text=f"v{APP_VERSION}",
            bg=theme.BG3, fg=theme.TEXT3,
            font=theme.FONT_SMALL,
        ).pack(side="left", padx=8, pady=4)

        # Separator
        tk.Frame(self, bg=theme.BORDER, height=1).pack(fill="x")

        # Toolbar
        self._toolbar = ToolbarFrame(
            self,
            on_search=self._on_search,
            on_add=self._on_add,
            on_edit=self._on_edit,
            on_delete=self._on_delete,
            on_refresh=self._on_refresh,
            on_export=self._on_export,
        )
        self._toolbar.pack(fill="x")

        tk.Frame(self, bg=theme.BORDER, height=1).pack(fill="x")

        # Table
        self._table = TableFrame(self, on_double_click=self._on_edit)
        self._table.pack(fill="both", expand=True)

        tk.Frame(self, bg=theme.BORDER, height=1).pack(fill="x")

        # Stats bar
        self._stats = StatsBar(self)
        self._stats.pack(fill="x", side="bottom")

    # ── Event handlers ────────────────────────────────────────────────── #

    def _refresh(self) -> None:
        """Reload data using current search/filter state and update the table."""
        q = self._toolbar.get_query()
        status = self._toolbar.get_status()
        sort_by, sort_asc = self._toolbar.get_sort()
        results = self._ctrl.search(q, status, sort_by, sort_asc)
        self._table.load(results)
        self._stats.update_stats(self._ctrl.status_counts(), self._csv_path)

    def _on_search(self, query: str, status: str, sort_by: str, asc: bool) -> None:
        results = self._ctrl.search(query, status, sort_by, asc)
        self._table.load(results)
        self._stats.update_stats(self._ctrl.status_counts(), self._csv_path)

    def _on_add(self) -> None:
        ApplicationDialog(self, self._ctrl, on_success=self._refresh)

    def _on_edit(self) -> None:
        app_id = self._table.get_selected_id()
        if not app_id:
            mb.showinfo("No Selection", "Please select an application to edit.", parent=self)
            return
        app = self._ctrl.get_by_id(app_id)
        if not app:
            mb.showerror("Error", "Application not found.", parent=self)
            return
        ApplicationDialog(self, self._ctrl, app=app, on_success=self._refresh)

    def _on_delete(self) -> None:
        app_id = self._table.get_selected_id()
        if not app_id:
            mb.showinfo("No Selection", "Please select an application to delete.", parent=self)
            return
        app = self._ctrl.get_by_id(app_id)
        if not app:
            return
        confirmed = mb.askyesno(
            "Confirm Delete",
            f"Permanently delete the application for\n\n"
            f"  '{app.job_title}' at '{app.company_name}'?\n\n"
            f"This cannot be undone (a CSV backup will be created).",
            icon="warning",
            parent=self,
        )
        if confirmed:
            try:
                self._ctrl.delete(app_id)
                self._refresh()
            except Exception as exc:
                mb.showerror("Delete Failed", str(exc), parent=self)

    def _on_refresh(self) -> None:
        self._ctrl.refresh()
        self._refresh()

    def _on_export(self) -> None:
        filepath = fd.asksaveasfilename(
            parent=self,
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Export Filtered Results",
        )
        if not filepath:
            return
        try:
            q = self._toolbar.get_query()
            status = self._toolbar.get_status()
            sort_by, sort_asc = self._toolbar.get_sort()
            count = self._ctrl.export_filtered(filepath, q, status, sort_by, sort_asc)
            mb.showinfo("Export Complete", f"Exported {count} records to:\n{filepath}", parent=self)
        except Exception as exc:
            mb.showerror("Export Failed", str(exc), parent=self)
