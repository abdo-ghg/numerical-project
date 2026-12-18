import math
import sympy as sp


ALLOWED_FUNCTIONS = {
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "exp": sp.exp,
    "log": sp.log,
    "sqrt": sp.sqrt,
    "abs": sp.Abs,
    "Abs": sp.Abs,
}


class BisectionSolver:

    def __init__(self, f_input=None, a=None, b=None, d=4, max_iter=1000):
        self.x = sp.Symbol("x")
        self.f_expr = self._to_expr(f_input)
        self.f_func = self._to_callable(f_input, self.f_expr)
        self.a = a
        self.b = b
        self.d = int(d)
        self.tol = 10 ** (-self.d)
        self.max_iter = int(max_iter)

    def _to_expr(self, value):
        """Extract a SymPy expression from an Expr, string, or lambdified function."""
        if isinstance(value, sp.Expr):
            return value
        if isinstance(getattr(value, "_sympy_expr", None), sp.Expr):
            return value._sympy_expr

        if isinstance(value, str):
            text = value.strip().replace("^", "**")
            try:
                return sp.sympify(text, locals={"x": self.x, **ALLOWED_FUNCTIONS}) if text else None
            except Exception:
                return None

        if callable(value):
            doc = getattr(value, "__doc__", "") or ""
            if "Expression:" in doc and "Source code:" in doc:
                expr_str = doc.split("Expression:")[1].split("Source code:")[0].strip()
                try:
                    return sp.sympify(expr_str, locals={"x": self.x, **ALLOWED_FUNCTIONS})
                except Exception:
                    return None
            try:
                candidate = value(self.x)
                return candidate if isinstance(candidate, sp.Expr) else None
            except Exception:
                return None

        return None

    def _to_callable(self, value, expr=None):
        if callable(value):
            return value
        return sp.lambdify(self.x, expr, modules=["math"]) if expr is not None else None

    @staticmethod
    def _safe_eval(func, val):
        try:
            ans = float(func(val))
            return ans if math.isfinite(ans) else None
        except (ValueError, TypeError, ZeroDivisionError, OverflowError):
            return None

    def _verify_continuity(self, expr, a, b):
        """Symbolically check if expr is continuous on [a, b]."""
        if expr is None:
            return "Cannot Verify", f"Cannot verify continuity on [{a}, {b}] without a symbolic expression."

        try:
            interval = sp.Interval(sp.Rational(str(a)), sp.Rational(str(b)))
            domain = sp.calculus.util.continuous_domain(expr, self.x, interval)
            if domain == interval:
                return "Continuous", f"f(x) = {expr} is continuous on [{a}, {b}]."

            missing = sp.Complement(interval, domain)
            if missing.has(sp.ConditionSet, sp.ImageSet, sp.Complement):
                return "Cannot Verify", f"Could not verify continuity of f(x) = {expr} on [{a}, {b}]."
            return "Discontinuous", f"f(x) = {expr} is not continuous on [{a}, {b}] (discontinuity at {missing})."
        except Exception:
            return "Cannot Verify", f"Could not verify continuity of f(x) = {expr} on [{a}, {b}]."

    def check_bisection(self, function=None, a=None, b=None):
        """Check whether Bisection is applicable on [a, b]."""
        target = self.f_func if function is None else function
        a = self.a if a is None else a
        b = self.b if b is None else b

        expr = self._to_expr(target)
        func = self._to_callable(target, expr)
        if func is None:
            return False, "Not Applicable", "Function f(x) is missing or not callable."

        # 1. Validate finite endpoints with a < b
        if isinstance(a, bool) or isinstance(b, bool):
            return False, "Not Applicable", "Endpoints a and b must be valid finite numbers."
        try:
            a, b = float(a), float(b)
        except (TypeError, ValueError):
            return False, "Not Applicable", "Endpoints a and b must be valid finite numbers."
        if not (math.isfinite(a) and math.isfinite(b)) or a >= b:
            return False, "Not Applicable", f"Invalid interval [{a}, {b}]: require finite numbers with a < b."

        # 2. Validate f(a) and f(b) are defined and finite
        fa, fb = self._safe_eval(func, a), self._safe_eval(func, b)
        if fa is None or fb is None:
            return False, "Not Applicable", f"f(x) is undefined or not finite at an endpoint of [{a}, {b}]."

        # 3. Check endpoint root or sign change
        endpoint_root = (fa == 0.0) or (fb == 0.0)
        if not endpoint_root and (fa < 0.0) == (fb < 0.0):
            return (
                False,
                "Not Applicable",
                f"No sign change on [{a}, {b}]: f({a}) = {fa:.6g} and f({b}) = {fb:.6g} have the same sign.",
            )

        # 4. Verify continuity symbolically on [a, b]
        state, cont_msg = self._verify_continuity(expr, a, b)
        if state == "Discontinuous":
            return False, "Not Applicable", cont_msg
        if state != "Continuous":
            return False, "Cannot Verify", cont_msg

        if endpoint_root:
            which = f"a = {a}" if fa == 0.0 else f"b = {b}"
            return True, "Applicable", f"{cont_msg} Endpoint {which} is already an exact root."

        return (
            True,
            "Applicable",
            f"{cont_msg} Sign change verified: f({a}) = {fa:.6g}, f({b}) = {fb:.6g}.",
        )

    def bisection_method(self, function=None, a=None, b=None, tolerance=None, max_iterations=None):
        """Run the Bisection Method on [a, b] and return the standard result dictionary."""
        target = self.f_func if function is None else function
        a = float(self.a if a is None else a)
        b = float(self.b if b is None else b)
        tolerance = self.tol if tolerance is None else tolerance
        max_iterations = int(self.max_iter if max_iterations is None else max_iterations)

        func = self._to_callable(target, self._to_expr(target))
        fa, fb = self._safe_eval(func, a), self._safe_eval(func, b)
        if func is None or fa is None or fb is None:
            return {"root": None, "iterations": 0, "error": None, "status": "Failed", "history": [], "message": "Endpoint evaluation failed."}

        d = max(1, round(-math.log10(tolerance))) if 0 < tolerance < 1 else 4
        decimals = min(12, d + 2)

        # Handle exact endpoint roots immediately
        if fa == 0.0 or fb == 0.0:
            root = round(a if fa == 0.0 else b, decimals)
            return {
                "root": root,
                "iterations": 0,
                "error": 0.0,
                "status": "Converged",
                "history": [{"iteration": 0, "approximation": root, "error": 0.0}],
                "message": f"Endpoint x = {root} is already an exact root.",
            }

        if (fa < 0.0) == (fb < 0.0):
            return {"root": None, "iterations": 0, "error": None, "status": "Failed", "history": [], "message": f"No sign change on [{a}, {b}]."}

        history = []
        c, error = (a + b) / 2.0, abs(b - a) / 2.0

        for i in range(1, max_iterations + 1):
            c = (a + b) / 2.0
            fc = self._safe_eval(func, c)
            if fc is None:
                return {"root": None, "iterations": i, "error": None, "status": "Failed", "history": history, "message": f"Evaluation failed at x = {c} (iteration {i})."}

            error = abs(b - a) / 2.0
            approx = round(c, decimals)

            if fc == 0.0:
                history.append({"iteration": i, "approximation": approx, "error": 0.0})
                return {"root": approx, "iterations": i, "error": 0.0, "status": "Converged", "history": history, "message": f"Exact root found at x = {approx} in {i} iteration(s)."}

            err_val = round(error, min(14, decimals + 2))
            history.append({"iteration": i, "approximation": approx, "error": err_val})

            if error < tolerance:
                return {
                    "root": approx,
                    "iterations": i,
                    "error": err_val,
                    "status": "Converged",
                    "history": history,
                    "message": f"Bisection converged to x = {approx} in {i} iteration(s).",
                }

            if (fa < 0.0) != (fc < 0.0):
                b, fb = c, fc
            else:
                a, fa = c, fc

        return {
            "root": round(c, decimals),
            "iterations": max_iterations,
            "error": round(error, min(14, decimals + 2)),
            "status": "Did Not Converge",
            "history": history,
            "message": f"Maximum iterations ({max_iterations}) reached without convergence.",
        }


if __name__ == "__main__":
    s1 = BisectionSolver("x**2 - x - 1", 1, 2, d=4)
    print("Test 1 (Valid):", s1.check_bisection())
    res1 = s1.bisection_method()
    print("Root:", res1["root"], "| Iterations:", res1["iterations"], "| Status:", res1["status"])

    s2 = BisectionSolver("1/(x - 1.5)", 1, 2, d=4)
    print("Test 2 (Discontinuous):", s2.check_bisection())

    s3 = BisectionSolver("1/(cos(x) - x)", 0, 1, d=4)
    print("Test 3 (Cannot Verify):", s3.check_bisection())
