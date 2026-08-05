from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from textual.app import App, ComposeResult
from textual.containers import Horizontal, ScrollableContainer, Vertical
from textual.screen import ModalScreen
from rich.text import Text
from textual.types import NoSelection
from textual.widgets import (
    Button,
    DataTable,
    Footer,
    Header,
    Input,
    Label,
    MarkdownViewer,
    Select,
    Static,
    Switch,
    TabbedContent,
    TabPane,
    TextArea,
)

USER_MANUAL_PATH = Path(__file__).parent.parent / "USER_MANUAL.md"

from app.db.connection import SessionLocal
from app.crud import crew_crud, job_crud, job_evaluation_crud, revisit_reason_crud
from app.core.project_lookup import get_project_info

# (field_id, display label) for the 10 README evaluation criteria
CRITERIA: list[tuple[str, str]] = [
    ("worksheet_completed", "1. Worksheet filled out properly?"),
    ("sketch_created", "2. Sketch created with corners & control points?"),
    ("adjacent_corners_located", "3. Adjacent corners located?"),
    ("sketch_shows_improvements", "4. Sketch shows all improvements (if needed)?"),
    ("building_measured_closed", "5. Building measured completely and closed?"),
    ("traverse_or_checkpoint_used", "6. Closed traverse or checkpoint used?"),
    ("closing_error_noted", "7. Closing/check-in error noted on sketch?"),
    ("boundary_corners_confirmed", "8. Boundary corners confirmed via distances?"),
    ("north_observed", "9. North observed?"),
    ("sufficient_pictures", "10. Sufficient pictures taken?"),
]

# Maximum allowable linear closing/check-in error, in feet.
MAX_CLOSING_ERROR = 0.05


def _format_closure(value) -> Text | str:
    """Render a closure error value, flagging anything over MAX_CLOSING_ERROR."""
    if value is None:
        return ""
    if value > MAX_CLOSING_ERROR:
        return Text(f"{value} OVER", style="bold red")
    return str(value)


# ── Modal: Add Crew ───────────────────────────────────────────────────────────


class AddCrewModal(ModalScreen):
    CSS = """
    AddCrewModal { align: center middle; }
    #dialog {
        width: 60; height: auto;
        border: tall $primary; background: $surface; padding: 1 2;
    }
    Button { margin: 0 1; }
    #modal-error { color: $error; text-style: bold; }
    """

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label("[bold]Add Crew Member[/bold]")
            yield Label("First Name")
            yield Input(placeholder="First name", id="first-name")
            yield Label("Last Name")
            yield Input(placeholder="Last name", id="last-name")
            yield Label("Employee ID (optional)")
            yield Input(placeholder="Employee ID", id="employee-id")
            yield Static("", id="modal-error")
            with Horizontal():
                yield Button("Save", variant="primary", id="save")
                yield Button("Cancel", id="cancel")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(None)
            return
        first_name = self.query_one("#first-name", Input).value.strip()
        last_name = self.query_one("#last-name", Input).value.strip()
        employee_id = self.query_one("#employee-id", Input).value.strip() or None
        if not first_name or not last_name:
            return
        if employee_id:
            db = SessionLocal()
            try:
                existing = crew_crud.get_crew_by_employee_id(db, employee_id)
            finally:
                db.close()
            if existing:
                self.query_one("#modal-error", Static).update(
                    f"Employee ID '{employee_id}' is already in use."
                )
                return
        self.dismiss(
            {
                "first_name": first_name,
                "last_name": last_name,
                "employee_id": employee_id,
            }
        )


# ── Modal: Add Job ────────────────────────────────────────────────────────────


class AddJobModal(ModalScreen):
    CSS = """
    AddJobModal { align: center middle; }
    #dialog {
        width: 60; height: auto;
        border: tall $primary; background: $surface; padding: 1 2;
    }
    Button { margin: 0 1; }
    #lookup-client {
        background: $surface;
        color: green;
        border: solid $primary;
        width: 12;
    }
    #job-number {
        width: 1fr;
    }
    #modal-error { color: $error; text-style: bold; }
    """

    def compose(self) -> ComposeResult:
        yield Label("[bold]Add Job[/bold]")
        yield Label("Job Number (Project Number)")
        with Horizontal():
            yield Input(placeholder="e.g. 26229", id="job-number")
            yield Button("🔍 Lookup", id="lookup-client")
        yield Label(
            "[cyan](Click Lookup to auto-fill Client Name & Description)[/cyan]"
        )
        yield Label("Work Date (YYYY-MM-DD)")
        yield Input(value=str(date.today()), id="work-date")
        yield Label("Client Name (optional)")
        yield Input(placeholder="Client name", id="client-name")
        yield Label("Job Description/Type")
        yield TextArea(id="job-type", language="text")
        yield Static("", id="modal-error")
        with Horizontal():
            yield Button("Save", variant="primary", id="save")
            yield Button("Cancel", id="cancel")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "lookup-client":
            project_number = self.query_one("#job-number", Input).value.strip()
            if project_number:
                try:
                    info = get_project_info(project_number)
                    if info:
                        self.query_one("#client-name", Input).value = info[
                            "client_name"
                        ]
                        self.query_one("#job-type", TextArea).text = info["description"]
                        self.query_one("#client-name", Input).focus()
                    else:
                        self.query_one("#client-name", Input).value = (
                            f"Not found: {project_number}"
                        )
                except Exception as e:
                    self.query_one("#client-name", Input).value = f"Error: {str(e)}"
            return
        if event.button.id == "cancel":
            self.dismiss(None)
            return
        job_number = self.query_one("#job-number", Input).value.strip()
        work_date_str = self.query_one("#work-date", Input).value.strip()
        client_name = self.query_one("#client-name", Input).value.strip() or None
        job_type = self.query_one("#job-type", TextArea).text.strip() or None
        error = self.query_one("#modal-error", Static)
        if not job_number or not work_date_str:
            return
        try:
            work_date = date.fromisoformat(work_date_str)
        except ValueError:
            error.update(f"'{work_date_str}' isn't a valid date - use YYYY-MM-DD.")
            return
        db = SessionLocal()
        try:
            existing = job_crud.get_job_by_number(db, job_number)
        finally:
            db.close()
        if existing:
            error.update(f"Job Number '{job_number}' already exists.")
            return
        self.dismiss(
            {
                "job_number": job_number,
                "work_date": work_date,
                "client_name": client_name,
                "job_type": job_type,
            }
        )


# ── Modal: Edit Crew ──────────────────────────────────────────────────────────


class EditCrewModal(ModalScreen):
    CSS = """
    EditCrewModal { align: center middle; }
    #dialog {
        width: 60; height: auto;
        border: tall $primary; background: $surface; padding: 1 2;
    }
    Button { margin: 0 1; }
    #modal-error { color: $error; text-style: bold; }
    """

    def __init__(self, crew_id: int, crew_data: dict) -> None:
        super().__init__()
        self.crew_id = crew_id
        self.crew_data = crew_data

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label("[bold]Edit Crew Member[/bold]")
            yield Label("First Name")
            yield Input(value=self.crew_data["first_name"], id="first-name")
            yield Label("Last Name")
            yield Input(value=self.crew_data["last_name"], id="last-name")
            yield Label("Employee ID (optional)")
            yield Input(
                value=self.crew_data.get("employee_id") or "",
                placeholder="Employee ID",
                id="employee-id",
            )
            yield Static("", id="modal-error")
            with Horizontal():
                yield Button("Save", variant="primary", id="save")
                yield Button("Cancel", id="cancel")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(None)
            return
        first_name = self.query_one("#first-name", Input).value.strip()
        last_name = self.query_one("#last-name", Input).value.strip()
        employee_id = self.query_one("#employee-id", Input).value.strip() or None
        if not first_name or not last_name:
            return
        if employee_id:
            db = SessionLocal()
            try:
                existing = crew_crud.get_crew_by_employee_id(db, employee_id)
            finally:
                db.close()
            if existing and existing.id != self.crew_id:
                self.query_one("#modal-error", Static).update(
                    f"Employee ID '{employee_id}' is already in use."
                )
                return
        self.dismiss(
            {
                "crew_id": self.crew_id,
                "first_name": first_name,
                "last_name": last_name,
                "employee_id": employee_id,
            }
            )


# ── Modal: Edit Job ───────────────────────────────────────────────────────────


class EditJobModal(ModalScreen):
    CSS = """
    EditJobModal { align: center middle; }
    #dialog {
        width: 60; height: auto;
        border: tall $primary; background: $surface; padding: 1 2;
    }
    Button { margin: 0 1; }
    #lookup-client {
        background: lightblue;
        color: $text;
        border: solid $primary;
        width: 12;
    }
    #job-number {
        width: 1fr;
    }
    #modal-error { color: $error; text-style: bold; }
    """

    def __init__(self, job_id: int, job_data: dict) -> None:
        super().__init__()
        self.job_id = job_id
        self.job_data = job_data

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label("[bold]Edit Job[/bold]")
            yield Label("Job Number (Project Number)")
            with Horizontal():
                yield Input(value=self.job_data["job_number"], id="job-number")
                yield Button("🔍 Lookup", id="lookup-client")
            yield Label(
                "[cyan](Click Lookup to auto-fill Client Name & Description)[/cyan]"
            )
            yield Label("Work Date (YYYY-MM-DD)")
            yield Input(value=str(self.job_data["work_date"]), id="work-date")
            yield Label("Client Name (optional)")
            yield Input(
                value=self.job_data.get("client_name") or "",
                placeholder="Client name",
                id="client-name",
            )
            yield Label("Job Description/Type")
            yield TextArea(id="job-type", language="text")
            yield Static("", id="modal-error")
            with Horizontal():
                yield Button("Save", variant="primary", id="save")
                yield Button("Cancel", id="cancel")

    def on_mount(self) -> None:
        """Initialize TextArea with existing job type."""
        self.query_one("#job-type", TextArea).text = self.job_data.get("job_type") or ""

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "lookup-client":
            project_number = self.query_one("#job-number", Input).value.strip()
            if project_number:
                try:
                    info = get_project_info(project_number)
                    if info:
                        self.query_one("#client-name", Input).value = info[
                            "client_name"
                        ]
                        self.query_one("#job-type", TextArea).text = info["description"]
                        self.query_one("#client-name", Input).focus()
                    else:
                        self.query_one("#client-name", Input).value = (
                            f"Not found: {project_number}"
                        )
                except Exception as e:
                    self.query_one("#client-name", Input).value = f"Error: {str(e)}"
            return
        if event.button.id == "cancel":
            self.dismiss(None)
            return
        job_number = self.query_one("#job-number", Input).value.strip()
        work_date_str = self.query_one("#work-date", Input).value.strip()
        client_name = self.query_one("#client-name", Input).value.strip() or None
        job_type = self.query_one("#job-type", TextArea).text.strip() or None
        error = self.query_one("#modal-error", Static)
        if not job_number or not work_date_str:
            return
        try:
            work_date = date.fromisoformat(work_date_str)
        except ValueError:
            error.update(f"'{work_date_str}' isn't a valid date - use YYYY-MM-DD.")
            return
        db = SessionLocal()
        try:
            existing = job_crud.get_job_by_number(db, job_number)
        finally:
            db.close()
        if existing and existing.id != self.job_id:
            error.update(f"Job Number '{job_number}' already exists.")
            return
        self.dismiss(
            {
                "job_id": self.job_id,
                "job_number": job_number,
                "work_date": work_date,
                "client_name": client_name,
                "job_type": job_type,
            }
        )


# ── Modal: Help ───────────────────────────────────────────────────────────────


class HelpModal(ModalScreen):
    CSS = """
    HelpModal { align: center middle; }
    #help-dialog {
        width: 90%; height: 90%;
        border: tall $primary; background: $surface; padding: 1 2;
    }
    #help-dialog MarkdownViewer { height: 1fr; }
    #help-close { margin-top: 1; }
    """
    BINDINGS = [("escape", "close_help", "Close")]

    def compose(self) -> ComposeResult:
        with Vertical(id="help-dialog"):
            yield MarkdownViewer(self._load_manual(), show_table_of_contents=True)
            yield Button("Close", variant="primary", id="help-close")

    @staticmethod
    def _load_manual() -> str:
        if USER_MANUAL_PATH.exists():
            return USER_MANUAL_PATH.read_text(encoding="utf-8")
        return (
            "# User Manual\n\n"
            "The user manual hasn't been written yet - check back once "
            f"`{USER_MANUAL_PATH.name}` has been added to the project."
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "help-close":
            self.dismiss()

    def action_close_help(self) -> None:
        self.dismiss()


# ── Main App ──────────────────────────────────────────────────────────────────


class CrewGageApp(App):
    TITLE = "CrewGage – Crew Performance Tracker"
    BINDINGS = [
        ("ctrl+r", "refresh_all", "Refresh"),
        ("q", "quit", "Quit"),
    ]
    CSS = """
    Screen { background: $surface; }
    TabbedContent { height: 1fr; }
    TabPane { padding: 0 1; }
    DataTable { height: 1fr; min-height: 8; }
    .toolbar { height: 3; dock: bottom; }
    .row { height: 3; margin: 0; }
    .lbl { width: 40; height: 3; content-align: left middle; }
    .criteria-row .lbl { width: 1fr; }
    .na-label { width: 6; content-align: right middle; }
    Switch { width: 12; }
    #eval-scroll { height: 1fr; }
    #eval-table { height: 12; min-height: 8; }
    #report-week { width: 20; }
    #eval-toolbar Button { min-width: 14; height: 1; border: none; }
    #eval-status { height: 1; color: $error; text-style: bold; }
    #top-bar { height: 1; align: right middle; }
    #btn-help { min-width: 10; height: 1; border: none; }
    """

    def __init__(self) -> None:
        super().__init__()
        self._editing_eval_id: int | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(id="top-bar"):
            yield Button("Help", id="btn-help")
        with TabbedContent():

            # ── Crew ─────────────────────────────────────────────────────
            with TabPane("Crew", id="crew-pane"):
                yield DataTable(id="crew-table", cursor_type="row")
                with Horizontal(classes="toolbar"):
                    yield Button("+ Add Crew", variant="primary", id="btn-add-crew")
                    yield Button("Edit Selected", id="btn-edit-crew")
                    yield Button(
                        "Deactivate Selected", variant="warning", id="btn-deactivate"
                    )

            # ── Jobs ─────────────────────────────────────────────────────
            with TabPane("Jobs", id="jobs-pane"):
                yield DataTable(id="jobs-table", cursor_type="row")
                with Horizontal(classes="toolbar"):
                    yield Button("+ Add Job", variant="primary", id="btn-add-job")
                    yield Button("Edit Selected", id="btn-edit-job")
                    yield Button("Toggle Profitable", id="btn-toggle-profit")
                    yield Button(
                        "Delete Selected", variant="error", id="btn-delete-job"
                    )

            # ── Evaluate ─────────────────────────────────────────────────
            with TabPane("Evaluate", id="eval-pane"):
                with ScrollableContainer(id="eval-scroll"):
                    with Horizontal(classes="row"):
                        yield Label("Job Number:", classes="lbl")
                        yield Input(placeholder="e.g. 24-001", id="eval-job")
                    with Horizontal(classes="row"):
                        yield Label("Crew Member:", classes="lbl")
                        yield Select([], id="eval-crew", prompt="Select crew member")
                    with Horizontal(classes="row"):
                        yield Label("Eval Date:", classes="lbl")
                        yield Input(value=str(date.today()), id="eval-date")
                    with Horizontal(classes="row"):
                        yield Label("Revisit Reason (if revisit):", classes="lbl")
                        yield Select([], id="eval-revisit", prompt="None – first visit")
                    with Horizontal(classes="row"):
                        yield Label("Mode:", classes="lbl")
                        yield Static("New evaluation", id="eval-mode")
                    yield Static("─" * 72)
                    for field_id, label_text in CRITERIA:
                        with Horizontal(classes="row criteria-row"):
                            yield Label(label_text, classes="lbl")
                            yield Switch(id=f"sw-{field_id}")
                            yield Label("N/A", classes="na-label")
                            yield Switch(id=f"na-{field_id}")
                        if field_id == "closing_error_noted":
                            with Horizontal(classes="row"):
                                yield Label("Highest Closing Error (ft):", classes="lbl")
                                yield Input(
                                    placeholder="e.g. 0.08",
                                    type="number",
                                    id="eval-closing-error",
                                )
                    yield Static("─" * 72)
                    with Horizontal(classes="row"):
                        yield Label("Comments:", classes="lbl")
                        yield Input(
                            placeholder="Optional review comments", id="eval-comments"
                        )
                    yield Static("", id="eval-status")
                    with Horizontal(classes="toolbar", id="eval-toolbar"):
                        yield Button("Load Evaluations", id="btn-load-evals")
                        yield Button("Edit Selected", id="btn-edit-eval")
                        yield Button(
                            "Delete Selected", variant="error", id="btn-delete-eval"
                        )
                        yield Button(
                            "Submit Evaluation", variant="primary", id="btn-submit-eval"
                        )
                        yield Button("Clear", id="btn-clear-eval")
                    yield DataTable(id="eval-table", cursor_type="row")

            # ── Reports ──────────────────────────────────────────────────
            with TabPane("Reports", id="reports-pane"):
                with Horizontal(classes="row"):
                    yield Label("Week starting (YYYY-MM-DD):", classes="lbl")
                    yield Input(value=str(self._monday()), id="report-week")
                    yield Button("Load", variant="primary", id="btn-load-report")
                yield DataTable(id="report-table", cursor_type="row")

        yield Footer()

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _monday(ref: date | None = None) -> date:
        d = ref or date.today()
        return d - timedelta(days=d.weekday())

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def on_mount(self) -> None:
        self._reload_crew()
        self._reload_jobs()
        self._populate_eval_selects()
        self._reload_report(self._monday())

    # ── Data loaders ──────────────────────────────────────────────────────────

    def _reload_crew(self) -> None:
        t = self.query_one("#crew-table", DataTable)
        t.clear(columns=True)
        t.add_columns("ID", "First Name", "Last Name", "Employee ID", "Active")
        db = SessionLocal()
        try:
            for c in crew_crud.get_all_crew(db, active_only=False):
                t.add_row(
                    str(c.id),
                    c.first_name,
                    c.last_name,
                    c.employee_id or "",
                    "Yes" if c.is_active else "No",
                    key=str(c.id),
                )
        finally:
            db.close()

    def _reload_jobs(self) -> None:
        t = self.query_one("#jobs-table", DataTable)
        t.clear(columns=True)
        t.add_columns("ID", "Job Number", "Date", "Client", "Type", "Profitable")
        db = SessionLocal()
        try:
            for j in job_crud.get_jobs(db):
                profit = (
                    "Yes"
                    if j.is_profitable is True
                    else "No" if j.is_profitable is False else "?"
                )
                t.add_row(
                    str(j.id),
                    j.job_number,
                    str(j.work_date),
                    j.client_name or "",
                    j.job_type or "",
                    profit,
                    key=str(j.id),
                )
        finally:
            db.close()

    def _populate_eval_selects(self) -> None:
        db = SessionLocal()
        try:
            crew = crew_crud.get_all_crew(db, active_only=True)
            self.query_one("#eval-crew", Select).set_options(
                [(f"{c.first_name} {c.last_name}", c.id) for c in crew]
            )
            reasons = revisit_reason_crud.get_all_revisit_reasons(db)
            self.query_one("#eval-revisit", Select).set_options(
                [("None – first visit", 0)] + [(r.name, r.id) for r in reasons]
            )
        finally:
            db.close()

    def _ensure_eval_select_options(self, db, crew_id: int, revisit_reason_id: int | None) -> None:
        """Make sure the Evaluate tab's dropdowns can display crew_id/revisit_reason_id
        even if that crew member has since been deactivated, or the revisit reason has
        since been deleted — otherwise setting Select.value below would raise
        InvalidSelectValueError and crash the app."""
        crew_select = self.query_one("#eval-crew", Select)
        active_crew = crew_crud.get_all_crew(db, active_only=True)
        crew_options = [(f"{c.first_name} {c.last_name}", c.id) for c in active_crew]
        if crew_id not in {value for _, value in crew_options}:
            crew = crew_crud.get_crew(db, crew_id)
            label = f"{crew.first_name} {crew.last_name} (inactive)" if crew else f"Unknown crew #{crew_id}"
            crew_options.append((label, crew_id))
        crew_select.set_options(crew_options)

        revisit_select = self.query_one("#eval-revisit", Select)
        reasons = revisit_reason_crud.get_all_revisit_reasons(db)
        revisit_options = [("None – first visit", 0)] + [(r.name, r.id) for r in reasons]
        if revisit_reason_id and revisit_reason_id not in {v for _, v in revisit_options}:
            revisit_options.append((f"Deleted reason #{revisit_reason_id}", revisit_reason_id))
        revisit_select.set_options(revisit_options)

    def _reload_report(self, week_start: date) -> None:
        t = self.query_one("#report-table", DataTable)
        t.clear(columns=True)
        t.add_columns(
            "Crew Member",
            "Jobs",
            "Avg Score",
            "Worksheet",
            "Sketch",
            "Adj Corners",
            "Improvements",
            "Bldg Closed",
            "Traverse",
            "Closing Err",
            "Avg Closure (ft)",
            "Boundary",
            "North",
            "Pictures",
        )
        db = SessionLocal()
        try:
            evals = job_evaluation_crud.get_weekly_evaluations(db, week_start)
            crew_map: dict[int, list] = {}
            for e in evals:
                crew_map.setdefault(e.crew_id, []).append(e)
            for crew_id, es in crew_map.items():
                c = crew_crud.get_crew(db, crew_id)
                name = f"{c.first_name} {c.last_name}" if c else str(crew_id)
                avg = round(sum(e.score for e in es) / len(es), 1)

                def pct(field: str, rows: list = es) -> str:
                    vals = [
                        getattr(e, field) for e in rows if getattr(e, field) is not None
                    ]
                    return (
                        f"{round(sum(vals) / len(vals) * 100)}%"
                        if len(vals) > 0
                        else "N/A"
                    )

                closure_vals = [
                    e.closing_error_value for e in es if e.closing_error_value is not None
                ]
                avg_closure = (
                    _format_closure(round(sum(closure_vals) / len(closure_vals), 3))
                    if closure_vals
                    else "N/A"
                )

                t.add_row(
                    name,
                    str(len(es)),
                    f"{avg}%",
                    pct("worksheet_completed"),
                    pct("sketch_created"),
                    pct("adjacent_corners_located"),
                    pct("sketch_shows_improvements"),
                    pct("building_measured_closed"),
                    pct("traverse_or_checkpoint_used"),
                    pct("closing_error_noted"),
                    avg_closure,
                    pct("boundary_corners_confirmed"),
                    pct("north_observed"),
                    pct("sufficient_pictures"),
                )
        finally:
            db.close()

    # ── Button handler ────────────────────────────────────────────────────────

    def on_button_pressed(self, event: Button.Pressed) -> None:
        match event.button.id:
            case "btn-add-crew":
                self.push_screen(AddCrewModal(), self._save_crew)
            case "btn-edit-crew":
                self._edit_crew()
            case "btn-deactivate":
                self._deactivate_crew()
            case "btn-add-job":
                self.push_screen(AddJobModal(), self._save_job)
            case "btn-edit-job":
                self._edit_job()
            case "btn-toggle-profit":
                self._toggle_profit()
            case "btn-delete-job":
                self._delete_job()
            case "btn-submit-eval":
                self._submit_eval()
            case "btn-load-evals":
                self._load_evaluations()
            case "btn-edit-eval":
                self._edit_selected_evaluation()
            case "btn-delete-eval":
                self._delete_selected_evaluation()
            case "btn-clear-eval":
                self._clear_eval()
            case "btn-load-report":
                week_str = self.query_one("#report-week", Input).value.strip()
                try:
                    self._reload_report(date.fromisoformat(week_str))
                except ValueError:
                    pass
            case "btn-help":
                self.push_screen(HelpModal())

    # ── Crew actions ──────────────────────────────────────────────────────────

    def _save_crew(self, result: dict | None) -> None:
        if result:
            db = SessionLocal()
            try:
                crew_crud.create_crew(db, **result)
            finally:
                db.close()
            self._reload_crew()
            self._populate_eval_selects()

    def _deactivate_crew(self) -> None:
        t = self.query_one("#crew-table", DataTable)
        if t.cursor_row >= 0:
            crew_id = int(t.get_row_at(t.cursor_row)[0])
            db = SessionLocal()
            try:
                crew_crud.deactivate_crew(db, crew_id)
            finally:
                db.close()
            self._reload_crew()

    def _edit_crew(self) -> None:
        t = self.query_one("#crew-table", DataTable)
        if t.cursor_row >= 0:
            crew_id = int(t.get_row_at(t.cursor_row)[0])
            db = SessionLocal()
            try:
                crew = crew_crud.get_crew(db, crew_id)
                if crew:
                    crew_data = {
                        "first_name": crew.first_name,
                        "last_name": crew.last_name,
                        "employee_id": crew.employee_id,
                    }
                    self.push_screen(
                        EditCrewModal(crew_id, crew_data), self._update_crew_callback
                    )
            finally:
                db.close()

    def _update_crew_callback(self, result: dict | None) -> None:
        if result:
            db = SessionLocal()
            try:
                crew_crud.update_crew(
                    db,
                    result["crew_id"],
                    first_name=result["first_name"],
                    last_name=result["last_name"],
                    employee_id=result["employee_id"],
                )
            finally:
                db.close()
            self._reload_crew()
            self._populate_eval_selects()

    # ── Job actions ───────────────────────────────────────────────────────────

    def _save_job(self, result: dict | None) -> None:
        if result:
            db = SessionLocal()
            try:
                job_crud.create_job(db, **result)
            finally:
                db.close()
            self._reload_jobs()

    def _toggle_profit(self) -> None:
        t = self.query_one("#jobs-table", DataTable)
        if t.cursor_row >= 0:
            job_id = int(t.get_row_at(t.cursor_row)[0])
            db = SessionLocal()
            try:
                job = job_crud.get_job(db, job_id)
                if job:
                    new_val = (
                        not job.is_profitable if job.is_profitable is not None else True
                    )
                    job_crud.update_job(db, job_id, is_profitable=new_val)
            finally:
                db.close()
            self._reload_jobs()

    def _edit_job(self) -> None:
        t = self.query_one("#jobs-table", DataTable)
        if t.cursor_row >= 0:
            job_id = int(t.get_row_at(t.cursor_row)[0])
            db = SessionLocal()
            try:
                job = job_crud.get_job(db, job_id)
                if job:
                    job_data = {
                        "job_number": job.job_number,
                        "work_date": job.work_date,
                        "client_name": job.client_name,
                        "job_type": job.job_type,
                    }
                    self.push_screen(
                        EditJobModal(job_id, job_data), self._update_job_callback
                    )
            finally:
                db.close()

    def _update_job_callback(self, result: dict | None) -> None:
        if result:
            db = SessionLocal()
            try:
                job_crud.update_job(
                    db,
                    result["job_id"],
                    job_number=result["job_number"],
                    work_date=result["work_date"],
                    client_name=result["client_name"],
                    job_type=result["job_type"],
                )
            finally:
                db.close()
            self._reload_jobs()

    def _delete_job(self) -> None:
        t = self.query_one("#jobs-table", DataTable)
        if t.cursor_row >= 0:
            job_id = int(t.get_row_at(t.cursor_row)[0])
            db = SessionLocal()
            try:
                job_crud.delete_job(db, job_id)
            finally:
                db.close()
            self._reload_jobs()

    # ── Evaluation actions ────────────────────────────────────────────────────

    def _set_eval_mode(self, eval_id: int | None) -> None:
        self._editing_eval_id = eval_id
        submit_btn = self.query_one("#btn-submit-eval", Button)
        mode = self.query_one("#eval-mode", Static)
        if eval_id is None:
            submit_btn.label = "Submit Evaluation"
            mode.update("New evaluation")
        else:
            submit_btn.label = "Update Evaluation"
            mode.update(f"Editing evaluation #{eval_id}")

    def _load_evaluations(self) -> None:
        t = self.query_one("#eval-table", DataTable)
        t.clear(columns=True)
        t.add_columns(
            "Eval ID", "Date", "Crew", "Score", "Closure (ft)", "Revisit", "Comments"
        )
        t.scroll_visible(animate=False)

        job_number = self.query_one("#eval-job", Input).value.strip()
        if not job_number:
            return

        db = SessionLocal()
        try:
            job = job_crud.get_job_by_number(db, job_number)
            if not job:
                return
            evaluations = job_evaluation_crud.get_evaluations_by_job(db, job.id)
            for ev in evaluations:
                crew = crew_crud.get_crew(db, ev.crew_id)
                crew_name = (
                    f"{crew.first_name} {crew.last_name}" if crew else str(ev.crew_id)
                )
                revisit = "None"
                if ev.revisit_reason_id:
                    reason = revisit_reason_crud.get_revisit_reason(
                        db, ev.revisit_reason_id
                    )
                    if reason:
                        revisit = reason.name
                t.add_row(
                    str(ev.id),
                    str(ev.eval_date),
                    crew_name,
                    f"{ev.score}%",
                    _format_closure(ev.closing_error_value),
                    revisit,
                    ev.review_comments or "",
                    key=str(ev.id),
                )
        finally:
            db.close()

    def _edit_selected_evaluation(self) -> None:
        t = self.query_one("#eval-table", DataTable)
        if t.cursor_row < 0:
            return

        eval_id = int(t.get_row_at(t.cursor_row)[0])
        db = SessionLocal()
        try:
            ev = job_evaluation_crud.get_evaluation(db, eval_id)
            if not ev:
                return

            job = job_crud.get_job(db, ev.job_id)
            self.query_one("#eval-job", Input).value = job.job_number if job else ""
            self.query_one("#eval-date", Input).value = str(ev.eval_date)
            self._ensure_eval_select_options(db, ev.crew_id, ev.revisit_reason_id)
            self.query_one("#eval-crew", Select).value = ev.crew_id
            self.query_one("#eval-revisit", Select).value = ev.revisit_reason_id or 0
            self.query_one("#eval-comments", Input).value = ev.review_comments or ""
            self.query_one("#eval-closing-error", Input).value = (
                str(ev.closing_error_value) if ev.closing_error_value is not None else ""
            )

            for field, _ in CRITERIA:
                value = getattr(ev, field)
                is_na = value is None
                self.query_one(f"#na-{field}", Switch).value = is_na
                self.query_one(f"#sw-{field}", Switch).value = (
                    bool(value) if not is_na else False
                )
        finally:
            db.close()

        self._set_eval_mode(eval_id)

    def _delete_selected_evaluation(self) -> None:
        t = self.query_one("#eval-table", DataTable)
        if t.cursor_row < 0:
            return

        eval_id = int(t.get_row_at(t.cursor_row)[0])
        db = SessionLocal()
        try:
            job_evaluation_crud.delete_evaluation(db, eval_id)
        finally:
            db.close()

        if self._editing_eval_id == eval_id:
            self._clear_eval()
        self._load_evaluations()

    def _submit_eval(self) -> None:
        status = self.query_one("#eval-status", Static)
        job_number = self.query_one("#eval-job", Input).value.strip()
        crew_val = self.query_one("#eval-crew", Select).value
        eval_date_str = self.query_one("#eval-date", Input).value.strip()
        revisit_val = self.query_one("#eval-revisit", Select).value

        if not job_number:
            status.update("Enter a Job Number before submitting.")
            return
        if isinstance(crew_val, NoSelection):
            status.update("Select a Crew Member before submitting.")
            return

        try:
            eval_date = date.fromisoformat(eval_date_str)
        except ValueError:
            eval_date = date.today()

        revisit_reason_id: int | None = None
        if not isinstance(revisit_val, NoSelection) and int(revisit_val) != 0:
            revisit_reason_id = int(revisit_val)

        comments = self.query_one("#eval-comments", Input).value.strip() or None
        closing_error_str = self.query_one("#eval-closing-error", Input).value.strip()
        try:
            closing_error_value = float(closing_error_str) if closing_error_str else None
        except ValueError:
            status.update(
                f"'{closing_error_str}' isn't a valid closing error value - use a number."
            )
            return

        criteria: dict[str, bool | None] = {}
        for field, _ in CRITERIA:
            is_na = self.query_one(f"#na-{field}", Switch).value
            if is_na:
                criteria[field] = None
            else:
                criteria[field] = self.query_one(f"#sw-{field}", Switch).value

        db = SessionLocal()
        try:
            job = job_crud.get_job_by_number(db, job_number)
            if not job:
                status.update(
                    f"Job '{job_number}' not found - add it in the Jobs tab first."
                )
                return
            if self._editing_eval_id is None:
                job_evaluation_crud.create_evaluation(
                    db,
                    job_id=job.id,
                    crew_id=int(crew_val),
                    eval_date=eval_date,
                    revisit_reason_id=revisit_reason_id,
                    review_comments=comments,
                    closing_error_value=closing_error_value,
                    **criteria,
                )
            else:
                job_evaluation_crud.update_evaluation(
                    db,
                    self._editing_eval_id,
                    job_id=job.id,
                    crew_id=int(crew_val),
                    eval_date=eval_date,
                    revisit_reason_id=revisit_reason_id,
                    review_comments=comments,
                    closing_error_value=closing_error_value,
                    **criteria,
                )
        finally:
            db.close()
        self._clear_eval()
        self._load_evaluations()

    def _clear_eval(self) -> None:
        self.query_one("#eval-status", Static).update("")
        self.query_one("#eval-job", Input).value = ""
        self.query_one("#eval-date", Input).value = str(date.today())
        self.query_one("#eval-comments", Input).value = ""
        self.query_one("#eval-closing-error", Input).value = ""
        self.query_one("#eval-revisit", Select).value = 0
        for field, _ in CRITERIA:
            self.query_one(f"#sw-{field}", Switch).value = False
            self.query_one(f"#na-{field}", Switch).value = False
        self._set_eval_mode(None)

    def on_switch_changed(self, event: Switch.Changed) -> None:
        switch_id = event.switch.id or ""
        if switch_id.startswith("na-") and event.value:
            field = switch_id[3:]
            self.query_one(f"#sw-{field}", Switch).value = False
        elif switch_id.startswith("sw-") and event.value:
            field = switch_id[3:]
            self.query_one(f"#na-{field}", Switch).value = False

    # ── App actions ───────────────────────────────────────────────────────────

    def action_refresh_all(self) -> None:
        self._reload_crew()
        self._reload_jobs()
        self._populate_eval_selects()


def run() -> None:
    CrewGageApp().run()
