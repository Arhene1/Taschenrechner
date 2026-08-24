from __future__ import annotations

import ast
import math
import operator
import re
import tkinter as tk
from dataclasses import dataclass
from typing import Callable

import customtkinter as ctk


# ============================================================
# APP CONFIG
# ============================================================

APP_NAME = "NOVA CALC"
APP_VERSION = "2.0"

WINDOW_WIDTH = 1250
WINDOW_HEIGHT = 800
MIN_WIDTH = 980
MIN_HEIGHT = 650


THEMES = {
    "dark": {
        "bg": "#080C12",
        "panel": "#0E141C",
        "panel_2": "#121B25",
        "card": "#151F2A",
        "card_hover": "#1C2936",
        "display": "#0B1118",
        "border": "#243342",
        "text": "#F5F8FB",
        "muted": "#7E8D9D",
        "cyan": "#16C7F5",
        "cyan_hover": "#0BAEDB",
        "purple": "#8B6CFF",
        "purple_hover": "#7557E8",
        "green": "#36D68A",
        "red": "#FF5B6E",
        "red_hover": "#E7495B",
        "orange": "#FFB454",
        "white": "#FFFFFF",
    },
    "light": {
        "bg": "#EDF2F7",
        "panel": "#FFFFFF",
        "panel_2": "#F5F8FB",
        "card": "#FFFFFF",
        "card_hover": "#EAF0F6",
        "display": "#F8FAFC",
        "border": "#D8E1EA",
        "text": "#15202B",
        "muted": "#6E7D8D",
        "cyan": "#079CC9",
        "cyan_hover": "#0789B1",
        "purple": "#6954D9",
        "purple_hover": "#5843C5",
        "green": "#159A5A",
        "red": "#D83C50",
        "red_hover": "#BF3043",
        "orange": "#D98218",
        "white": "#FFFFFF",
    },
}


# ============================================================
# SAFE MATH ENGINE
# ============================================================

def factorial(value: float) -> float:
    if not math.isfinite(value):
        raise ValueError("Ungültige Zahl")

    if value < 0 or value != int(value):
        raise ValueError("Fakultät benötigt eine positive Ganzzahl")

    if value > 170:
        raise OverflowError("Zahl ist für Fakultät zu groß")

    return float(math.factorial(int(value)))


class SafeEvaluator:
    """
    Sichere AST-Auswertung.
    Es wird niemals beliebiger Python-Code ausgeführt.
    """

    binary_operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.Mod: operator.mod,
        ast.FloorDiv: operator.floordiv,
    }

    unary_operators = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    def __init__(self, angle_mode: str = "DEG"):
        self.angle_mode = angle_mode

    def sin(self, x):
        return (
            math.sin(math.radians(x))
            if self.angle_mode == "DEG"
            else math.sin(x)
        )

    def cos(self, x):
        return (
            math.cos(math.radians(x))
            if self.angle_mode == "DEG"
            else math.cos(x)
        )

    def tan(self, x):
        return (
            math.tan(math.radians(x))
            if self.angle_mode == "DEG"
            else math.tan(x)
        )

    def asin(self, x):
        value = math.asin(x)
        return math.degrees(value) if self.angle_mode == "DEG" else value

    def acos(self, x):
        value = math.acos(x)
        return math.degrees(value) if self.angle_mode == "DEG" else value

    def atan(self, x):
        value = math.atan(x)
        return math.degrees(value) if self.angle_mode == "DEG" else value

    def functions(self):
        return {
            "sin": self.sin,
            "cos": self.cos,
            "tan": self.tan,
            "asin": self.asin,
            "acos": self.acos,
            "atan": self.atan,
            "sqrt": math.sqrt,
            "log": math.log10,
            "ln": math.log,
            "exp": math.exp,
            "abs": abs,
            "factorial": factorial,
        }

    def constants(self):
        return {
            "pi": math.pi,
            "e": math.e,
        }

    def evaluate(self, expression: str) -> float:
        expression = self.normalize(expression)

        if not expression:
            raise ValueError("Kein Ausdruck")

        if len(expression) > 600:
            raise ValueError("Ausdruck ist zu lang")

        try:
            tree = ast.parse(expression, mode="eval")
        except SyntaxError:
            raise ValueError("Ungültiger Ausdruck")

        result = self.visit(tree.body)

        if not math.isfinite(result):
            raise OverflowError("Ergebnis ist zu groß")

        return float(result)

    @staticmethod
    def normalize(expression: str) -> str:
        expression = expression.strip()

        replacements = {
            "×": "*",
            "÷": "/",
            "−": "-",
            "π": "pi",
            "√": "sqrt",
            "^": "**",
            "²": "**2",
            "³": "**3",
        }

        for old, new in replacements.items():
            expression = expression.replace(old, new)

        # Deutsches Dezimalzeichen
        expression = re.sub(
            r"(?<=\d),(?=\d)",
            ".",
            expression,
        )

        # Prozent
        expression = re.sub(
            r"(\d+(?:\.\d+)?)%",
            r"(\1/100)",
            expression,
        )

        # Fakultät
        expression = re.sub(
            r"(\([^()]+\)|\d+(?:\.\d+)?)!",
            r"factorial(\1)",
            expression,
        )

        # Implizite Multiplikation
        expression = re.sub(
            r"(\d|\))(?=(pi|e|sqrt|sin|cos|tan|asin|acos|atan|log|ln|abs|factorial)\b)",
            r"\1*",
            expression,
        )

        expression = re.sub(
            r"(\d|\))(?=\()",
            r"\1*",
            expression,
        )

        return expression

    def visit(self, node):
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool):
                raise ValueError("Ungültiger Wert")

            if isinstance(node.value, (int, float)):
                return float(node.value)

            raise ValueError("Ungültiger Wert")

        if isinstance(node, ast.BinOp):
            operation = self.binary_operators.get(type(node.op))

            if operation is None:
                raise ValueError("Operator nicht erlaubt")

            left = self.visit(node.left)
            right = self.visit(node.right)

            try:
                result = operation(left, right)
            except ZeroDivisionError:
                raise ZeroDivisionError("Division durch 0")
            except OverflowError:
                raise OverflowError("Ergebnis ist zu groß")
            except ValueError:
                raise ValueError("Ungültige mathematische Operation")

            return float(result)

        if isinstance(node, ast.UnaryOp):
            operation = self.unary_operators.get(type(node.op))

            if operation is None:
                raise ValueError("Operator nicht erlaubt")

            return float(operation(self.visit(node.operand)))

        if isinstance(node, ast.Name):
            constants = self.constants()

            if node.id in constants:
                return constants[node.id]

            raise ValueError(f"Unbekannte Variable: {node.id}")

        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name):
                raise ValueError("Funktion nicht erlaubt")

            function = self.functions().get(node.func.id)

            if function is None:
                raise ValueError("Funktion nicht erlaubt")

            if len(node.args) != 1:
                raise ValueError("Funktion benötigt ein Argument")

            if node.keywords:
                raise ValueError("Argumente nicht erlaubt")

            value = self.visit(node.args[0])

            try:
                return float(function(value))
            except ZeroDivisionError:
                raise ZeroDivisionError("Ungültige Division")
            except OverflowError:
                raise OverflowError("Ergebnis ist zu groß")
            except ValueError as exc:
                raise ValueError(str(exc))

        raise ValueError("Ausdruck enthält nicht erlaubte Elemente")


# ============================================================
# HELPERS
# ============================================================

def format_number(value: float) -> str:
    if not math.isfinite(value):
        return "∞"

    if abs(value) < 1e-12:
        value = 0

    if abs(value) >= 1e12 or (
        abs(value) < 1e-9 and value != 0
    ):
        return f"{value:.8e}"

    if float(value).is_integer():
        return f"{int(value):,}".replace(",", ".")

    text = f"{value:.12f}".rstrip("0").rstrip(".")

    if "." in text:
        integer, decimal = text.split(".")

        sign = ""

        if integer.startswith("-"):
            sign = "-"
            integer = integer[1:]

        integer = f"{int(integer):,}".replace(",", ".")

        return f"{sign}{integer},{decimal}"

    return text


@dataclass
class HistoryItem:
    expression: str
    result: str


# ============================================================
# MAIN APPLICATION
# ============================================================

class NovaCalculator(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.theme_name = "dark"
        self.colors = THEMES[self.theme_name]

        self.expression = ""
        self.result = ""
        self.error = False

        self.memory = 0.0
        self.angle_mode = "DEG"
        self.scientific = False

        self.history: list[HistoryItem] = []

        self.evaluator = SafeEvaluator(self.angle_mode)

        self.fullscreen = False

        self.title("NOVA CALC — Modern Scientific Calculator")
        self.geometry(
            f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}"
        )
        self.minsize(
            MIN_WIDTH,
            MIN_HEIGHT,
        )

        self.configure(
            fg_color=self.colors["bg"]
        )

        self.center_window()

        self.build_interface()
        self.bind_keyboard()

    # ========================================================
    # WINDOW
    # ========================================================

    def center_window(self):
        self.update_idletasks()

        width = WINDOW_WIDTH
        height = WINDOW_HEIGHT

        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()

        x = (screen_width - width) // 2
        y = (screen_height - height) // 2

        self.geometry(
            f"{width}x{height}+{x}+{y}"
        )

    # ========================================================
    # COMPLETE UI
    # ========================================================

    def build_interface(self):

        for widget in self.winfo_children():
            widget.destroy()

        # Root layout
        self.grid_columnconfigure(
            0,
            weight=1,
        )

        self.grid_rowconfigure(
            1,
            weight=1,
        )

        self.create_topbar()

        content = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )

        content.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=22,
            pady=(0, 18),
        )

        content.grid_columnconfigure(
            0,
            weight=4,
        )

        content.grid_columnconfigure(
            1,
            weight=2,
            minsize=320,
        )

        content.grid_rowconfigure(
            0,
            weight=1,
        )

        self.create_calculator_panel(
            content
        )

        self.create_history_panel(
            content
        )

        self.create_statusbar()

    # ========================================================
    # TOP BAR
    # ========================================================

    def create_topbar(self):

        self.topbar = ctk.CTkFrame(
            self,
            height=78,
            corner_radius=0,
            fg_color=self.colors["panel"],
        )

        self.topbar.grid(
            row=0,
            column=0,
            sticky="ew",
        )

        self.topbar.grid_columnconfigure(
            1,
            weight=1,
        )

        # Logo
        logo_frame = ctk.CTkFrame(
            self.topbar,
            fg_color="transparent",
        )

        logo_frame.grid(
            row=0,
            column=0,
            padx=24,
            pady=14,
        )

        ctk.CTkLabel(
            logo_frame,
            text="NOVA",
            font=("Segoe UI", 23, "bold"),
            text_color=self.colors["cyan"],
        ).pack(side="left")

        ctk.CTkLabel(
            logo_frame,
            text=" CALC",
            font=("Segoe UI", 23, "bold"),
            text_color=self.colors["text"],
        ).pack(side="left")

        # Center title
        ctk.CTkLabel(
            self.topbar,
            text="MODERN SCIENTIFIC CALCULATOR",
            font=("Segoe UI", 11, "bold"),
            text_color=self.colors["muted"],
        ).grid(
            row=0,
            column=1,
        )

        controls = ctk.CTkFrame(
            self.topbar,
            fg_color="transparent",
        )

        controls.grid(
            row=0,
            column=2,
            padx=20,
        )

        # Scientific toggle
        self.scientific_switch = ctk.CTkSwitch(
            controls,
            text="Scientific",
            command=self.toggle_scientific,
            progress_color=self.colors["cyan"],
            button_color=self.colors["white"],
            font=("Segoe UI", 10),
        )

        self.scientific_switch.pack(
            side="left",
            padx=8,
        )

        # Theme
        self.theme_button = ctk.CTkButton(
            controls,
            text="☼",
            width=42,
            height=38,
            corner_radius=12,
            fg_color=self.colors["card"],
            hover_color=self.colors["card_hover"],
            text_color=self.colors["text"],
            font=("Segoe UI", 19),
            command=self.toggle_theme,
        )

        self.theme_button.pack(
            side="left",
            padx=5,
        )

        # Fullscreen
        self.fullscreen_button = ctk.CTkButton(
            controls,
            text="⛶",
            width=42,
            height=38,
            corner_radius=12,
            fg_color=self.colors["card"],
            hover_color=self.colors["card_hover"],
            text_color=self.colors["text"],
            font=("Segoe UI", 19),
            command=self.toggle_fullscreen,
        )

        self.fullscreen_button.pack(
            side="left",
            padx=5,
        )

    # ========================================================
    # CALCULATOR PANEL
    # ========================================================

    def create_calculator_panel(
        self,
        parent,
    ):

        self.calculator_panel = ctk.CTkFrame(
            parent,
            fg_color=self.colors["panel"],
            corner_radius=24,
            border_width=1,
            border_color=self.colors["border"],
        )

        self.calculator_panel.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 10),
        )

        self.calculator_panel.grid_rowconfigure(
            1,
            weight=1,
        )

        self.calculator_panel.grid_columnconfigure(
            0,
            weight=1,
        )

        self.create_display()

        self.create_scientific_panel()

        self.create_button_panel()

    # ========================================================
    # DISPLAY
    # ========================================================

    def create_display(self):

        self.display = ctk.CTkFrame(
            self.calculator_panel,
            fg_color=self.colors["display"],
            corner_radius=20,
            border_width=1,
            border_color=self.colors["border"],
        )

        self.display.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=16,
            pady=16,
        )

        self.display.grid_columnconfigure(
            0,
            weight=1,
        )

        # Display top
        top = ctk.CTkFrame(
            self.display,
            fg_color="transparent",
        )

        top.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=20,
            pady=(16, 0),
        )

        top.grid_columnconfigure(
            0,
            weight=1,
        )

        self.memory_label = ctk.CTkLabel(
            top,
            text="",
            font=("Segoe UI", 10, "bold"),
            text_color=self.colors["green"],
        )

        self.memory_label.grid(
            row=0,
            column=0,
            sticky="w",
        )

        self.angle_button = ctk.CTkButton(
            top,
            text="DEG",
            width=52,
            height=28,
            corner_radius=9,
            fg_color=self.colors["card"],
            hover_color=self.colors["card_hover"],
            text_color=self.colors["cyan"],
            font=("Segoe UI", 9, "bold"),
            command=self.toggle_angle,
        )

        self.angle_button.grid(
            row=0,
            column=1,
            sticky="e",
        )

        # Expression
        self.expression_label = ctk.CTkLabel(
            self.display,
            text="",
            anchor="e",
            font=("Segoe UI", 18),
            text_color=self.colors["muted"],
        )

        self.expression_label.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=25,
            pady=(22, 0),
        )

        # Result
        self.result_label = ctk.CTkLabel(
            self.display,
            text="0",
            anchor="e",
            font=("Segoe UI", 48, "bold"),
            text_color=self.colors["text"],
        )

        self.result_label.grid(
            row=2,
            column=0,
            sticky="ew",
            padx=25,
            pady=(0, 18),
        )

        # Display actions
        actions = ctk.CTkFrame(
            self.display,
            fg_color="transparent",
        )

        actions.grid(
            row=3,
            column=0,
            sticky="ew",
            padx=18,
            pady=(0, 16),
        )

        actions.grid_columnconfigure(
            0,
            weight=1,
        )
        actions.grid_columnconfigure(
            1,
            weight=1,
        )
        actions.grid_columnconfigure(
            2,
            weight=1,
        )
        actions.grid_columnconfigure(
            3,
            weight=1,
        )

        self.small_action(
            actions,
            "AC",
            0,
            self.clear_all,
            danger=True,
        )

        self.small_action(
            actions,
            "CE",
            1,
            self.clear_entry,
        )

        self.small_action(
            actions,
            "⌫",
            2,
            self.backspace,
        )

        self.small_action(
            actions,
            "COPY",
            3,
            self.copy_result,
        )

    # ========================================================
    # SCIENTIFIC PANEL
    # ========================================================

    def create_scientific_panel(self):

        self.scientific_panel = ctk.CTkFrame(
            self.calculator_panel,
            fg_color=self.colors["panel_2"],
            corner_radius=18,
        )

        self.scientific_panel.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=16,
            pady=(0, 10),
        )

        self.scientific_panel.grid_columnconfigure(
            tuple(range(6)),
            weight=1,
        )

        scientific_buttons = [
            ("sin", "sin("),
            ("cos", "cos("),
            ("tan", "tan("),
            ("asin", "asin("),
            ("acos", "acos("),
            ("atan", "atan("),

            ("√", "sqrt("),
            ("x²", "²"),
            ("xʸ", "^"),
            ("log", "log("),
            ("ln", "ln("),
            ("EXP", "exp("),

            ("π", "π"),
            ("e", "e"),
            ("|x|", "abs("),
            ("n!", "!"),
            ("(", "("),
            (")", ")"),
        ]

        self.scientific_buttons = []

        for index, (label, value) in enumerate(
            scientific_buttons
        ):
            row = index // 6
            col = index % 6

            button = ctk.CTkButton(
                self.scientific_panel,
                text=label,
                height=36,
                corner_radius=10,
                fg_color=self.colors["card"],
                hover_color=self.colors["card_hover"],
                text_color=self.colors["purple"],
                font=("Segoe UI", 11, "bold"),
                command=lambda v=value:
                self.add_text(v),
            )

            button.grid(
                row=row,
                column=col,
                sticky="ew",
                padx=3,
                pady=3,
            )

            self.scientific_buttons.append(
                button
            )

    # ========================================================
    # MAIN KEYPAD
    # ========================================================

    def create_button_panel(self):

        self.button_panel = ctk.CTkFrame(
            self.calculator_panel,
            fg_color="transparent",
        )

        self.button_panel.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=16,
            pady=(0, 16),
        )

        self.button_panel.grid_columnconfigure(
            tuple(range(5)),
            weight=1,
        )

        for row in range(6):
            self.button_panel.grid_rowconfigure(
                row,
                weight=1,
            )

        buttons = [
            ("MC", self.memory_clear, "memory"),
            ("MR", self.memory_recall, "memory"),
            ("M+", self.memory_add, "memory"),
            ("M−", self.memory_subtract, "memory"),
            ("÷", lambda: self.add_text("÷"), "operator"),

            ("7", lambda: self.add_text("7"), "number"),
            ("8", lambda: self.add_text("8"), "number"),
            ("9", lambda: self.add_text("9"), "number"),
            ("%", lambda: self.add_text("%"), "operator"),
            ("×", lambda: self.add_text("×"), "operator"),

            ("4", lambda: self.add_text("4"), "number"),
            ("5", lambda: self.add_text("5"), "number"),
            ("6", lambda: self.add_text("6"), "number"),
            ("±", self.toggle_sign, "operator"),
            ("−", lambda: self.add_text("−"), "operator"),

            ("1", lambda: self.add_text("1"), "number"),
            ("2", lambda: self.add_text("2"), "number"),
            ("3", lambda: self.add_text("3"), "number"),
            (",", lambda: self.add_text(","), "number"),
            ("+", lambda: self.add_text("+"), "operator"),

            ("0", lambda: self.add_text("0"), "number"),
            (".", lambda: self.add_text("."), "number"),
            ("(", lambda: self.add_text("("), "function"),
            (")", lambda: self.add_text(")"), "function"),
            ("=", self.calculate, "equals"),

            ("⌫", self.backspace, "danger"),
            ("CLEAR", self.clear_all, "danger"),
            ("PASTE", self.paste_clipboard, "memory"),
            ("HISTORY", self.focus_history, "memory"),
            ("ENTER", self.calculate, "equals"),
        ]

        for index, (label, command, kind) in enumerate(
            buttons
        ):

            row = index // 5
            col = index % 5

            colors = self.button_colors(kind)

            button = ctk.CTkButton(
                self.button_panel,
                text=label,
                command=command,
                height=52,
                corner_radius=14,
                fg_color=colors[0],
                hover_color=colors[1],
                text_color=colors[2],
                font=(
                    "Segoe UI",
                    13,
                    "bold",
                ),
            )

            button.grid(
                row=row,
                column=col,
                sticky="nsew",
                padx=4,
                pady=4,
            )

    # ========================================================
    # HISTORY PANEL
    # ========================================================

    def create_history_panel(
        self,
        parent,
    ):

        self.history_panel = ctk.CTkFrame(
            parent,
            fg_color=self.colors["panel"],
            corner_radius=24,
            border_width=1,
            border_color=self.colors["border"],
        )

        self.history_panel.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(10, 0),
        )

        self.history_panel.grid_rowconfigure(
            2,
            weight=1,
        )

        self.history_panel.grid_columnconfigure(
            0,
            weight=1,
        )

        # Header
        header = ctk.CTkFrame(
            self.history_panel,
            fg_color="transparent",
        )

        header.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=20,
            pady=(20, 10),
        )

        header.grid_columnconfigure(
            0,
            weight=1,
        )

        ctk.CTkLabel(
            header,
            text="VERLAUF",
            font=("Segoe UI", 18, "bold"),
            text_color=self.colors["text"],
        ).grid(
            row=0,
            column=0,
            sticky="w",
        )

        self.history_count = ctk.CTkLabel(
            header,
            text="0",
            width=30,
            height=25,
            corner_radius=8,
            fg_color=self.colors["card"],
            text_color=self.colors["muted"],
            font=("Segoe UI", 9, "bold"),
        )

        self.history_count.grid(
            row=0,
            column=1,
            padx=8,
        )

        clear = ctk.CTkButton(
            header,
            text="⌫",
            width=35,
            height=30,
            corner_radius=9,
            fg_color=self.colors["card"],
            hover_color=self.colors["red_hover"],
            text_color=self.colors["muted"],
            command=self.clear_history,
        )

        clear.grid(
            row=0,
            column=2,
        )

        # Search
        self.search_var = tk.StringVar()

        self.search_entry = ctk.CTkEntry(
            self.history_panel,
            height=38,
            corner_radius=11,
            placeholder_text="Verlauf durchsuchen...",
            textvariable=self.search_var,
            fg_color=self.colors["display"],
            border_color=self.colors["border"],
            text_color=self.colors["text"],
            placeholder_text_color=self.colors["muted"],
        )

        self.search_entry.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=20,
            pady=5,
        )

        self.search_var.trace_add(
            "write",
            lambda *_:
            self.refresh_history(),
        )

        # Scroll
        self.history_scroll = ctk.CTkScrollableFrame(
            self.history_panel,
            fg_color="transparent",
            scrollbar_button_color=self.colors["border"],
            scrollbar_button_hover_color=self.colors["cyan"],
        )

        self.history_scroll.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=10,
            pady=10,
        )

        self.refresh_history()

    # ========================================================
    # STATUS BAR
    # ========================================================

    def create_statusbar(self):

        self.statusbar = ctk.CTkFrame(
            self,
            height=34,
            corner_radius=0,
            fg_color=self.colors["panel"],
        )

        self.statusbar.grid(
            row=2,
            column=0,
            sticky="ew",
        )

        self.statusbar.grid_columnconfigure(
            1,
            weight=1,
        )

        ctk.CTkLabel(
            self.statusbar,
            text="● READY",
            font=("Segoe UI", 9, "bold"),
            text_color=self.colors["green"],
        ).grid(
            row=0,
            column=0,
            padx=22,
        )

        self.status_text = ctk.CTkLabel(
            self.statusbar,
            text="Keyboard Ready",
            font=("Segoe UI", 9),
            text_color=self.colors["muted"],
        )

        self.status_text.grid(
            row=0,
            column=1,
            sticky="w",
        )

        ctk.CTkLabel(
            self.statusbar,
            text=f"NOVA CALC v{APP_VERSION}",
            font=("Segoe UI", 9),
            text_color=self.colors["muted"],
        ).grid(
            row=0,
            column=2,
            padx=22,
        )

    # ========================================================
    # BUTTON HELPERS
    # ========================================================

    def button_colors(self, kind):

        if kind == "number":
            return (
                self.colors["card"],
                self.colors["card_hover"],
                self.colors["text"],
            )

        if kind == "operator":
            return (
                self.colors["cyan"],
                self.colors["cyan_hover"],
                self.colors["white"],
            )

        if kind == "function":
            return (
                self.colors["card"],
                self.colors["card_hover"],
                self.colors["purple"],
            )

        if kind == "memory":
            return (
                self.colors["panel_2"],
                self.colors["card_hover"],
                self.colors["orange"],
            )

        if kind == "danger":
            return (
                self.colors["red"],
                self.colors["red_hover"],
                self.colors["white"],
            )

        return (
            self.colors["purple"],
            self.colors["purple_hover"],
            self.colors["white"],
        )

    def small_action(
        self,
        parent,
        text,
        column,
        command,
        danger=False,
    ):

        button = ctk.CTkButton(
            parent,
            text=text,
            command=command,
            height=34,
            corner_radius=9,
            fg_color=(
                self.colors["red"]
                if danger
                else self.colors["card"]
            ),
            hover_color=(
                self.colors["red_hover"]
                if danger
                else self.colors["card_hover"]
            ),
            text_color=self.colors["white"]
            if danger
            else self.colors["text"],
            font=("Segoe UI", 9, "bold"),
        )

        button.grid(
            row=0,
            column=column,
            sticky="ew",
            padx=3,
        )

    # ========================================================
    # INPUT
    # ========================================================

    def add_text(self, value):

        if self.error:
            self.clear_all()

        self.expression += value

        self.update_display()

    def clear_all(self):

        self.expression = ""
        self.result = ""
        self.error = False

        self.expression_label.configure(
            text=""
        )

        self.result_label.configure(
            text="0",
            text_color=self.colors["text"],
        )

        self.status(
            "Bereit"
        )

    def clear_entry(self):

        self.expression = ""
        self.error = False

        self.update_display()

    def backspace(self):

        if self.error:
            self.clear_all()
            return

        self.expression = self.expression[:-1]

        self.update_display()

    def toggle_sign(self):

        if not self.expression:
            self.expression = "-"

        elif self.expression.startswith("-(") and self.expression.endswith(")"):
            self.expression = self.expression[2:-1]

        else:
            self.expression = (
                f"-({self.expression})"
            )

        self.update_display()

    def update_display(self):

        self.expression_label.configure(
            text=self.expression
        )

        if self.expression:
            self.result_label.configure(
                text="",
                text_color=self.colors["text"],
            )
        elif not self.result:
            self.result_label.configure(
                text="0"
            )

    # ========================================================
    # CALCULATE
    # ========================================================

    def calculate(self):

        if not self.expression:
            return

        original = self.expression

        try:
            self.evaluator.angle_mode = (
                self.angle_mode
            )

            value = self.evaluator.evaluate(
                self.expression
            )

            result = format_number(value)

            self.result = result
            self.error = False

            self.result_label.configure(
                text=result,
                text_color=self.colors["green"],
            )

            self.expression_label.configure(
                text=original
            )

            self.history.insert(
                0,
                HistoryItem(
                    original,
                    result,
                ),
            )

            self.refresh_history()

            self.status(
                "Berechnung erfolgreich"
            )

            self.after(
                500,
                lambda:
                self.result_label.configure(
                    text_color=self.colors["text"]
                ),
            )

            # Ergebnis intern für weitere Operationen
            self.expression = str(value)

        except ZeroDivisionError as exc:
            self.show_error(
                str(exc)
            )

        except OverflowError as exc:
            self.show_error(
                str(exc)
            )

        except ValueError as exc:
            self.show_error(
                str(exc)
            )

        except Exception:
            self.show_error(
                "Ungültiger Ausdruck"
            )

    def show_error(self, message):

        self.error = True

        self.result_label.configure(
            text="ERROR",
            text_color=self.colors["red"],
        )

        self.expression_label.configure(
            text=message,
            text_color=self.colors["red"],
        )

        self.status(
            f"Fehler: {message}"
        )

    # ========================================================
    # MEMORY
    # ========================================================

    def current_value(self):

        if self.expression:
            self.evaluator.angle_mode = (
                self.angle_mode
            )

            return self.evaluator.evaluate(
                self.expression
            )

        if self.result:
            clean = (
                self.result
                .replace(".", "")
                .replace(",", ".")
            )

            return float(clean)

        return 0.0

    def memory_add(self):

        try:
            self.memory += self.current_value()
            self.update_memory()
            self.status("M+ gespeichert")
        except Exception:
            self.show_error(
                "Kein gültiger Wert"
            )

    def memory_subtract(self):

        try:
            self.memory -= self.current_value()
            self.update_memory()
            self.status("M− gespeichert")
        except Exception:
            self.show_error(
                "Kein gültiger Wert"
            )

    def memory_recall(self):

        self.expression += str(
            self.memory
        )

        self.update_display()

        self.status(
            "Speicherwert abgerufen"
        )

    def memory_clear(self):

        self.memory = 0.0
        self.update_memory()

        self.status(
            "Speicher gelöscht"
        )

    def update_memory(self):

        if self.memory == 0:
            self.memory_label.configure(
                text=""
            )
        else:
            self.memory_label.configure(
                text=f"M  {format_number(self.memory)}"
            )

    # ========================================================
    # HISTORY
    # ========================================================

    def refresh_history(self):

        if not hasattr(
            self,
            "history_scroll",
        ):
            return

        for widget in (
            self.history_scroll.winfo_children()
        ):
            widget.destroy()

        search = (
            self.search_var.get().lower()
            if hasattr(self, "search_var")
            else ""
        )

        items = [
            item
            for item in self.history
            if search in item.expression.lower()
            or search in item.result.lower()
        ]

        if hasattr(
            self,
            "history_count",
        ):
            self.history_count.configure(
                text=str(len(self.history))
            )

        if not items:

            ctk.CTkLabel(
                self.history_scroll,
                text=(
                    "Keine Berechnungen"
                    if self.history
                    else "Noch keine Berechnungen"
                ),
                text_color=self.colors["muted"],
                font=("Segoe UI", 11),
            ).pack(
                pady=50
            )

            return

        for item in items:

            card = ctk.CTkFrame(
                self.history_scroll,
                fg_color=self.colors["card"],
                corner_radius=14,
            )

            card.pack(
                fill="x",
                padx=3,
                pady=5,
            )

            expression = ctk.CTkLabel(
                card,
                text=item.expression,
                anchor="e",
                justify="right",
                text_color=self.colors["muted"],
                font=("Segoe UI", 10),
            )

            expression.pack(
                fill="x",
                padx=13,
                pady=(10, 2),
            )

            result = ctk.CTkLabel(
                card,
                text=f"= {item.result}",
                anchor="e",
                justify="right",
                text_color=self.colors["text"],
                font=("Segoe UI", 15, "bold"),
            )

            result.pack(
                fill="x",
                padx=13,
                pady=(0, 10),
            )

            for widget in (
                card,
                expression,
                result,
            ):

                widget.bind(
                    "<Button-1>",
                    lambda event,
                    exp=item.expression:
                    self.load_history(exp),
                )

    def load_history(
        self,
        expression,
    ):

        self.expression = expression
        self.error = False

        self.expression_label.configure(
            text=expression
        )

        self.result_label.configure(
            text=""
        )

        self.status(
            "Berechnung aus Verlauf geladen"
        )

    def clear_history(self):

        self.history.clear()

        self.refresh_history()

        self.status(
            "Verlauf gelöscht"
        )

    def focus_history(self):

        self.search_entry.focus_set()

    # ========================================================
    # CLIPBOARD
    # ========================================================

    def copy_result(self):

        value = self.result

        if not value:
            value = self.result_label.cget(
                "text"
            )

        if value:
            self.clipboard_clear()
            self.clipboard_append(value)

            self.status(
                "Ergebnis kopiert"
            )

    def paste_clipboard(self):

        try:
            value = self.clipboard_get()

            self.expression += value

            self.update_display()

            self.status(
                "Aus Zwischenablage eingefügt"
            )

        except tk.TclError:
            self.status(
                "Zwischenablage ist leer"
            )

    # ========================================================
    # MODES
    # ========================================================

    def toggle_scientific(self):

        self.scientific = bool(
            self.scientific_switch.get()
        )

        if self.scientific:

            self.scientific_panel.grid()

            self.status(
                "Scientific Mode aktiviert"
            )

        else:

            self.scientific_panel.grid_remove()

            self.status(
                "Standard Mode aktiviert"
            )

    def toggle_angle(self):

        self.angle_mode = (
            "RAD"
            if self.angle_mode == "DEG"
            else "DEG"
        )

        self.evaluator.angle_mode = (
            self.angle_mode
        )

        self.angle_button.configure(
            text=self.angle_mode
        )

        self.status(
            f"Winkelmodus: {self.angle_mode}"
        )

    # ========================================================
    # THEME
    # ========================================================

    def toggle_theme(self):

        self.theme_name = (
            "light"
            if self.theme_name == "dark"
            else "dark"
        )

        self.colors = THEMES[
            self.theme_name
        ]

        ctk.set_appearance_mode(
            "Light"
            if self.theme_name == "light"
            else "Dark"
        )

        self.build_interface()

        self.status(
            "Theme geändert"
        )

    # ========================================================
    # FULLSCREEN
    # ========================================================

    def toggle_fullscreen(self):

        self.fullscreen = not self.fullscreen

        self.attributes(
            "-fullscreen",
            self.fullscreen,
        )

    # ========================================================
    # STATUS
    # ========================================================

    def status(self, text):

        if hasattr(
            self,
            "status_text",
        ):
            self.status_text.configure(
                text=text
            )

    # ========================================================
    # KEYBOARD
    # ========================================================

    def bind_keyboard(self):

        self.bind(
            "<Return>",
            lambda event:
            self.calculate(),
        )

        self.bind(
            "<KP_Enter>",
            lambda event:
            self.calculate(),
        )

        self.bind(
            "<BackSpace>",
            lambda event:
            self.backspace(),
        )

        self.bind(
            "<Escape>",
            lambda event:
            self.clear_all(),
        )

        self.bind(
            "<F11>",
            lambda event:
            self.toggle_fullscreen(),
        )

        self.bind(
            "<Control-c>",
            lambda event:
            self.copy_result(),
        )

        self.bind(
            "<Control-v>",
            lambda event:
            self.paste_clipboard(),
        )

        for digit in "0123456789":

            self.bind(
                digit,
                lambda event,
                value=digit:
                self.add_text(value),
            )

        for key in "+-*/().":

            self.bind(
                key,
                lambda event,
                value=key:
                self.add_text(value),
            )

        self.bind(
            ",",
            lambda event:
            self.add_text(","),
        )


# ============================================================
# START
# ============================================================

if __name__ == "__main__":

    ctk.set_appearance_mode(
        "Dark"
    )

    ctk.set_default_color_theme(
        "blue"
    )

    app = NovaCalculator()

    app.mainloop()
