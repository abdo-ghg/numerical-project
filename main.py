"""
===============================================================
NUMERICAL METHODS SOLVER - STUDENT STARTER TEMPLATE
===============================================================

"""

import tkinter as tk
from tkinter import ttk, messagebox
import math
import sympy as sp
from fixed_point import FixedPointSolver
from bisection import BisectionSolver
from false_position import FalsePositionSolver
from compare_all_methods import compare_all_methods as _compare_all_methods

# ---------------------------------------------------------------
# SECTION 1: MATHEMATICAL EXPRESSION INPUT
# ---------------------------------------------------------------
# The user types an equation as text. SymPy parses the text, then
# lambdify converts it into a normal Python function that accepts x.
# Example: "x**2 - 4" becomes a function f(x).

x_symbol = sp.Symbol("x")

ALLOWED_FUNCTIONS = {
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "exp": sp.exp,
    "log": sp.log,
    "sqrt": sp.sqrt,
    "abs": sp.Abs,
}


def make_function(expression_text):
    """Convert an expression string into a callable Python function."""
    expression_text = expression_text.strip().replace("^", "**")

    if not expression_text:
        raise ValueError("Please enter a mathematical expression.")

    try:
        expression = sp.sympify(
            expression_text,
            locals={"x": x_symbol, **ALLOWED_FUNCTIONS}
        )

        # Reject variables other than x, e.g. y or z.
        if expression.free_symbols - {x_symbol}:
            raise ValueError("Only the variable x is allowed.")

        func = sp.lambdify(x_symbol, expression, modules=["math"])
        func._sympy_expr = expression
        return func

    except Exception as error:
        raise ValueError(f"Invalid expression: {error}") from error


# ---------------------------------------------------------------
# SECTION 2: COMMON HELPER FUNCTIONS
# ---------------------------------------------------------------
# These helpers are shared by the three algorithms.
# Keeping them here avoids repeating the same code.

def safe_evaluate(function, value):
    """
    Evaluate f(value) safely.
    Return a finite number, or None if the expression is undefined.
    """
    try:
        answer = float(function(value))
        if math.isfinite(answer):
            return answer
        return None
    except (ValueError, TypeError, ZeroDivisionError, OverflowError):
        return None


def make_result(root=None, iterations=0, error=None,
                status="Not Run", history=None, message=""):
    """
    Use one consistent result format for every method.
    The GUI reads these keys to display the result.
    """
    return {
        "root": root,
        "iterations": iterations,
        "error": error,
        "status": status,
        "history": history or [],
        "message": message,
    }


# ---------------------------------------------------------------
# SECTION 3: METHOD APPLICABILITY CHECKS - STUDENT TASKS
# ---------------------------------------------------------------
# Students must implement ALL THREE validation functions below.
# The GUI already calls them before running the algorithms.
# Do not delete the functions or change their return format.
#
# Every check must return THREE values:
#     applicable: bool         -> True only when conditions are verified
#     status: str              -> "Applicable", "Not Applicable", or
#                                 "Cannot Verify"
#     message: str             -> explain the decision to the user
#
# If conditions are NOT verified, return False so the solver does
# not execute the method. Never assume that an unverified method works.
#
# Important: A sign change alone does not establish continuity.
# A numerical sample alone cannot prove a function is continuous.
# For Fixed Point, checking g(x0) alone does NOT prove convergence.


def check_bisection(function, a, b):
    """Decide whether Bisection can be used on [a, b]."""
    return BisectionSolver(function, a, b).check_bisection(function, a, b)


def check_false_position(function, a, b):
    """STUDENT TODO: Decide whether False Position can be used.

    Check the bracketing requirements, continuity, endpoint roots,
    and that the formula denominator f(b) - f(a) is nonzero when
    a new approximation is needed.

    Return (bool, status, explanation).
    """
    return FalsePositionSolver(function, a, b).check_false_position(function, a, b)



# ---------------------------------------------------------------
# SECTION 4: NUMERICAL ALGORITHMS - STUDENT IMPLEMENTATION
# ---------------------------------------------------------------
# The function headers and expected return format are provided.
# Students must write the algorithm steps in the TODO areas.
#
# Every method must return a dictionary containing:
# root, iterations, error, status, history, message.
#
# history is a list. Each item contains:
# iteration, approximation, error.
# The GUI uses this list to display the iteration table.


def bisection_method(function, a, b, tolerance, max_iterations):
    """Run the Bisection Method on [a, b] via BisectionSolver."""
    return BisectionSolver(function, a, b, max_iter=max_iterations).bisection_method(
        function, a, b, tolerance, max_iterations
    )


def false_position_method(function, a, b, tolerance, max_iterations):
    """Run the False Position Method on [a, b] via FalsePositionSolver."""
    d = max(1, round(-math.log10(tolerance))) if 0 < tolerance < 1 else 4
    return FalsePositionSolver(function, a, b, d=d, max_iter=max_iterations).false_position_method(
        function, a, b, tolerance, max_iterations
    )




# ---------------------------------------------------------------
# SECTION 5: MANUAL MODE
# ---------------------------------------------------------------
# Manual mode runs ONLY the method selected by the user.
# First it checks applicability. If the check fails, the algorithm
# is not called.


def solve_selected_method(method_name, data):
    """Validate and run the method selected in Manual Mode."""
    
    if method_name == "Bisection":
        applicable, check_status, check_message = check_bisection(
            data["f"], data["a"], data["b"]
        )
    elif method_name == "False Position":
        applicable, check_status, check_message = check_false_position(
            data["f"], data["a"], data["b"]
        )
    elif method_name == "Fixed Point":
        solver = FixedPointSolver( data["f"], data["x0"], data["d"], data["g"], data["max_iterations"])
        if solver.g_expr is None:
            solver.generate_g()
        applicable, check_status, check_message = solver.check_fixed_point(solver.g_expr, solver.x0)
        if data["g"] is None and solver.g_expr is not None:
            check_message = f"Auto-generated g(x) = {solver.g_expr} | {check_message}"
    else:
        raise ValueError(f"Unknown method: {method_name}")

    # Do not execute an algorithm when its preliminary check fails.
    if not applicable:
        result = make_result(status="Not Run", message=check_message)
        result.update(method=method_name, applicability=check_status)
        return result

    # Call the student's implementation for the selected method.
    if method_name == "Bisection":
        result = bisection_method(
            data["f"], data["a"], data["b"],
            data["tolerance"], data["max_iterations"]
        )
    elif method_name == "False Position":
        result = false_position_method(
            data["f"], data["a"], data["b"],
            data["tolerance"], data["max_iterations"]
        )
    elif method_name == "Fixed Point":
        result = solver.fixed_point_method( solver.g_expr, solver.x0, data["tolerance"], data["max_iterations"])
        # result = fixed_point_method(data["g"], data["x0"], data["tolerance"], data["max_iterations"])
    else:
        raise ValueError(f"Unknown method: {method_name}")

    result["method"] = method_name
    result["applicability"] = check_status
    # result["message"] = check_message
    return result


# ---------------------------------------------------------------
# SECTION 6: AUTOMATIC MODE - STUDENT IMPLEMENTATION
# ---------------------------------------------------------------
# This function is called when the user clicks "Compare All Methods".
# Students must:
#   1. Check all three methods before running any of them.
#   2. Run only methods whose checks pass.
#   3. Keep methods that fail to converge out of the "best" decision.
#   4. Compare successful methods using the same d-derived tolerance.
#   5. Recommend the successful method with the fewest iterations.
#   6. Explain why each method was run or skipped.
#
# If no method converges, clearly report that no suitable solution
# was obtained.


def compare_all_methods(data):
    """Run automatic validation, execution, comparison, and recommendation."""
    return _compare_all_methods(data)


# ---------------------------------------------------------------
# SECTION 7: GUI APPLICATION
# ---------------------------------------------------------------
# The GUI is supplied to students. It collects inputs, calls the
# functions above, and displays the results. Students do not need
# to write the GUI unless the instructor asks for modifications.


class NumericalMethodsApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Intelligent Numerical Methods Solver")
        self.geometry("1120x760")
        self.minsize(950, 650)
        self._row_results = {}
        self._build_gui()

    def _build_gui(self):
        """Create and arrange all visible GUI elements."""

        main = ttk.Frame(self, padding=15)
        main.pack(fill="both", expand=True)

        ttk.Label(
            main, text="Numerical Methods Solver",
            font=("Segoe UI", 22, "bold")
        ).pack(anchor="w")

        ttk.Label(
            main,
            text="Bisection  |  False Position  |  Fixed Point Iteration"
        ).pack(anchor="w", pady=(0, 12))

        # Input fields.
        input_frame = ttk.LabelFrame(main, text="Problem Inputs", padding=12)
        input_frame.pack(fill="x")

        self.input_vars = {
            "f(x) = 0": tk.StringVar(value=""),
            "g(x)": tk.StringVar(value=""),
            "a": tk.StringVar(value=""),
            "b": tk.StringVar(value=""),
            "x0": tk.StringVar(value=""),
            "d": tk.StringVar(value=""),
        }

        layout = [
            ("f(x) = 0", "f(x) = 0", 0, 0, 2),
            ("g(x) for Fixed Point", "g(x)", 0, 2, 2),
            ("a", "a", 1, 0, 1),
            ("b", "b", 1, 1, 1),
            ("Initial guess x0", "x0", 1, 2, 1),
            ("d (Decimal Places)", "d", 1, 3, 1),
        ]

        for label, key, row, col, span in layout:
            field = ttk.Frame(input_frame)
            field.grid(row=row, column=col, columnspan=span,
                       sticky="ew", padx=5, pady=5)
            ttk.Label(field, text=label).pack(anchor="w")
            ttk.Entry(field, textvariable=self.input_vars[key]).pack(fill="x")

        for col in range(5):
            input_frame.columnconfigure(col, weight=1)

        # Method selection and action buttons.
        action_frame = ttk.LabelFrame(main, text="Solving Mode", padding=12)
        action_frame.pack(fill="x", pady=10)

        self.method_var = tk.StringVar(value="Bisection")

        ttk.Label(action_frame, text="Select method:").pack(side="left", padx=5)
        ttk.Combobox(
            action_frame, textvariable=self.method_var,
            values=["Bisection", "False Position", "Fixed Point"],
            state="readonly", width=18
        ).pack(side="left", padx=5)

        ttk.Button(
            action_frame, text="Check & Solve Selected Method",
            command=self._manual_clicked
        ).pack(side="left", padx=6)

        ttk.Button(
            action_frame, text="Compare All Methods",
            command=self._compare_clicked
        ).pack(side="left", padx=6)

        ttk.Button(
            action_frame, text="Clear Results",
            command=self._clear
        ).pack(side="left", padx=6)

        self.status_var = tk.StringVar(
            value="Enter the problem data and choose a solving mode."
        )
        ttk.Label(main, textvariable=self.status_var, wraplength=1050).pack(
            anchor="w", pady=5
        )

        # Main results table: one row for each method executed/checked.
        result_frame = ttk.LabelFrame(main, text="Method Results", padding=10)
        result_frame.pack(fill="both", expand=True)

        columns = ("method", "applicability", "root",
                   "iterations", "error", "status")
        self.result_table = ttk.Treeview(
            result_frame, columns=columns, show="headings", height=6
        )

        header_names = {
            "method": "Method",
            "applicability": "Applicability",
            "root": "Approximate Root",
            "iterations": "Iterations",
            "error": "Approx. Error",
            "status": "Execution Status",
        }
        column_widths = {
            "method": 145, "applicability": 155, "root": 165,
            "iterations": 90, "error": 140, "status": 175,
        }

        for col in columns:
            self.result_table.heading(col, text=header_names[col])
            self.result_table.column(
                col, width=column_widths[col], anchor="center"
            )
        self.result_table.pack(fill="x")
        self.result_table.bind("<<TreeviewSelect>>", self._on_result_selected)

        # Explanation messages and iteration history.
        bottom = ttk.Frame(result_frame)
        bottom.pack(fill="both", expand=True, pady=(10, 0))

        message_frame = ttk.LabelFrame(
            bottom, text="Validation / Recommendation", padding=8
        )
        message_frame.pack(side="left", fill="both", expand=True, padx=(0, 5))

        self.message_box = tk.Text(message_frame, height=10, wrap="word")
        self.message_box.pack(fill="both", expand=True)

        self.history_frame = ttk.LabelFrame(
            bottom, text="Iteration Details", padding=8
        )
        self.history_frame.pack(side="left", fill="both", expand=True, padx=(5, 0))

        self.history_table = ttk.Treeview(
            self.history_frame,
            columns=("iteration", "approximation", "error"),
            show="headings", height=10
        )
        for col, title, width in [
            ("iteration", "Iteration", 80),
            ("approximation", "Approximation", 170),
            ("error", "Approx. Error", 150),
        ]:
            self.history_table.heading(col, text=title)
            self.history_table.column(col, width=width, anchor="center")
        self.history_table.pack(fill="both", expand=True)

    def _read_inputs(self, mode="manual"):
        """Read only the fields required by the selected method.

        d is the number of requested decimal places. The program converts
        it to a stopping threshold of 10**(-d) internally. A safety limit
        of 1000 iterations is kept internally, not shown in the GUI.
        """
        method = self.method_var.get() if mode == "manual" else "Compare All"
        needs_bracket = method in ("Bisection", "False Position", "Compare All")
        needs_fixed = method in ("Fixed Point", "Compare All")

        def read_number(key):
            raw = self.input_vars[key].get().strip()
            if not raw:
                raise ValueError(f"Please enter {key}.")
            try:
                value = float(raw)
            except ValueError as error:
                raise ValueError(f"{key} must be a number.") from error
            if not math.isfinite(value):
                raise ValueError(f"{key} must be finite.")
            return value

        # All inputs start blank. Require f(x) for bracket-based methods;
        # g(x) and x0 are needed for Fixed Point only.
        f_text = self.input_vars["f(x) = 0"].get().strip()
        g_text = self.input_vars["g(x)"].get().strip()
        if needs_bracket and not f_text:
            raise ValueError("Please enter f(x) = 0.")
        if needs_fixed and not g_text and not f_text:
            raise ValueError("Please enter g(x) or f(x) = 0 for Fixed Point.")
        f_function = make_function(f_text) if f_text else None
        g_function = make_function(g_text) if g_text else None

        a = read_number("a") if needs_bracket else None
        b = read_number("b") if needs_bracket else None
        x0 = read_number("x0") if needs_fixed else None

        d_text = self.input_vars["d"].get().strip()
        if not d_text:
            raise ValueError("Please enter d (Decimal Places).")
        try:
            d = int(d_text)
        except ValueError as error:
            raise ValueError("d must be a whole number.") from error
        if not 1 <= d <= 12:
            raise ValueError("d must be between 1 and 12.")

        # Keep the algorithm signatures unchanged for the students.
        tolerance = 10 ** (-d)
        max_iterations = 1000  # Internal safety limit, not a GUI input.
        return {
            "f": f_function, "g": g_function,
            "a": a, "b": b, "x0": x0,
            "d": d, "tolerance": tolerance,
            "max_iterations": max_iterations,
        }

    def _manual_clicked(self):
        """Event handler for the Manual button."""
        try:
            data = self._read_inputs()
            result = solve_selected_method(self.method_var.get(), data)
            self._display_results([result], result.get("message", ""))
        except NotImplementedError as error:
            messagebox.showinfo("Student Implementation Needed", str(error))
        except Exception as error:
            messagebox.showerror("Input Error", str(error))

    def _compare_clicked(self):
        """Event handler for the Automatic Comparison button."""
        try:
            data = self._read_inputs(mode="compare")
            results, explanation = compare_all_methods(data)
            self._display_results(results, explanation)
        except NotImplementedError as error:
            messagebox.showinfo("Student Implementation Needed", str(error))
        except Exception as error:
            messagebox.showerror("Input Error", str(error))

    def _show_history(self, result):
        """Populate the Iteration Details table for the given method result."""
        for item in self.history_table.get_children():
            self.history_table.delete(item)

        if not result:
            self.history_frame.config(text="Iteration Details")
            return

        method_name = result.get("method", "")
        self.history_frame.config(
            text=f"Iteration Details — {method_name}" if method_name else "Iteration Details"
        )
        for row in result.get("history", []):
            self.history_table.insert(
                "", "end",
                values=(
                    row.get("iteration", "—"),
                    row.get("approximation", "—"),
                    row.get("error", "—"),
                )
            )

    def _on_result_selected(self, _event=None):
        """Update Iteration Details when the user selects a row in Method Results."""
        selection = self.result_table.selection()
        if not selection:
            return
        result = self._row_results.get(selection[0])
        if result is not None:
            self._show_history(result)

    def _display_results(self, results, explanation):
        """Clear old output and display new result rows and iteration history."""

        for table in (self.result_table, self.history_table):
            for item in table.get_children():
                table.delete(item)
        self._row_results = {}

        self.message_box.delete("1.0", "end")
        self.message_box.insert("1.0", explanation or "No additional messages.")

        row_items = []
        for result in results:
            status = result.get("status", "")
            root_val = result.get("root")
            iters_val = result.get("iterations")
            err_val = result.get("error")

            item_id = self.result_table.insert(
                "", "end",
                values=(
                    result.get("method", ""),
                    result.get("applicability", ""),
                    "—" if root_val is None else root_val,
                    "—" if (iters_val is None or status == "Not Run") else iters_val,
                    "—" if err_val is None else err_val,
                    status,
                )
            )
            self._row_results[item_id] = result
            row_items.append((item_id, result))

        # Display history for the best (recommended) converged method by default;
        # users can click any row in Method Results to view its iteration table.
        converged = [
            (item_id, r) for item_id, r in row_items
            if r.get("status") == "Converged"
        ]
        if converged:
            default_item, default_result = min(
                converged,
                key=lambda pair: (
                    pair[1].get("iterations") if pair[1].get("iterations") is not None else float("inf"),
                    pair[1].get("error") if pair[1].get("error") is not None else float("inf"),
                ),
            )
        else:
            with_history = [
                (item_id, r) for item_id, r in row_items if r.get("history")
            ]
            default_item, default_result = with_history[0] if with_history else (None, None)

        if default_item is not None:
            self.result_table.selection_set(default_item)
            self._show_history(default_result)
        else:
            self._show_history(None)

        if len(results) > 1:
            self.status_var.set(
                "Results updated. Click any method row to inspect its iteration details."
            )
        else:
            self.status_var.set("Results updated. See the tables and explanation.")

    def _clear(self):
        """Remove previous results and messages from the screen."""
        for table in (self.result_table, self.history_table):
            for item in table.get_children():
                table.delete(item)
        self._row_results = {}
        self.history_frame.config(text="Iteration Details")

        self.message_box.delete("1.0", "end")
        self.status_var.set("Results cleared.")


# ---------------------------------------------------------------
# SECTION 8: PROGRAM START
# ---------------------------------------------------------------
# This condition makes sure the GUI opens only when main.py is run
# directly, and not if another Python file imports it.

if __name__ == "__main__":
    app = NumericalMethodsApp()
    app.mainloop()