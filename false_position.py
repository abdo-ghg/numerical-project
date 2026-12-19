import math
import sympy as sp
from sympy.calculus.util import continuous_domain


class FalsePositionSolver:

    def __init__(self, f_input=None, a=None, b=None, d=4, max_iter=1000):
        self.x = sp.Symbol('x')
        self.f_expr = self._to_expr(f_input)
        self.a = float(a) if a is not None else None
        self.b = float(b) if b is not None else None
        self.d = int(d)
        self.tol = 10 ** (-self.d)
        self.max_iter = max_iter

    def _to_expr(self, value):
        if value is None:
            return None

        if callable(value):
            doc = getattr(value, "__doc__", "") or ""
            if "Expression:" in doc and "Source code:" in doc:
                expr_str = doc.split("Expression:")[1].split("Source code:")[0].strip()
                return sp.sympify(expr_str, locals={"x": self.x})
            try:
                return value(self.x)
            except Exception:
                return None

        if isinstance(value, str):
            text = value.strip().replace("^", "**")
            return sp.sympify(text, locals={"x": self.x}) if text else None

        return value

    def _eval_real(self, expr, val):
        try:
            result = complex(expr.subs(self.x, val).evalf())
            if abs(result.imag) > 1e-9 or not math.isfinite(result.real):
                return None
            return result.real
        except Exception:
            return None

    def check_false_position(self, f_function, a, b):
        """
        Check whether False Position is suitable on [a, b].

        Returns (bool, status, explanation).
        """
        status = ["Cannot Verify", "Not Applicable", "Applicable"]
        f_function = self._to_expr(f_function)

        if f_function is None:
            return False, status[0], "f(x) is missing or could not be analysed."
        if a is None or b is None or not (math.isfinite(a) and math.isfinite(b)):
            return False, status[1], "a and b must be finite numbers."
        if a >= b:
            return False, status[1], "The interval must satisfy a < b."

        fa = self._eval_real(f_function, a)
        fb = self._eval_real(f_function, b)
        if fa is None or fb is None:
            return False, status[1], "f(a) or f(b) is undefined or not a real finite number."

        # Continuity must be justified symbolically, not guessed from samples.
        try:
            interval = sp.Interval(a, b)
            domain = continuous_domain(f_function, self.x, interval)
            continuous = interval.is_subset(domain)
        except Exception:
            return False, status[0], f"Continuity of f on [{a}, {b}] could not be verified."

        if not continuous:
            return False, status[1], (
                f"f is not continuous on [{a}, {b}] "
                f"(undefined or discontinuous inside the interval)."
            )

        # Endpoint root: the algorithm returns it immediately.
        if abs(fa) < 1e-12 or abs(fb) < 1e-12:
            root = a if abs(fa) < 1e-12 else b
            return True, status[2], f"f is continuous on [{a}, {b}] and x = {root} is an endpoint root."

        if fa * fb > 0:
            return False, status[1], (
                f"f(a) = {fa:.6g} and f(b) = {fb:.6g} have the same sign, "
                f"so no sign change is guaranteed (f(a)*f(b) > 0)."
            )

        # Opposite signs guarantee that f(b) - f(a) is nonzero.
        return True, status[2], (
            f"f is continuous on [{a}, {b}] and f(a)*f(b) < 0, so a root exists "
            f"by the Intermediate Value Theorem. Denominator f(b) - f(a) is nonzero."
        )

    def false_position_method(self, f_function, a, b, tolerance, max_iterations):
        history = []
        f_function = self._to_expr(f_function)

        fa = self._eval_real(f_function, a)
        fb = self._eval_real(f_function, b)
        if fa is None or fb is None:
            return {"root": None, "iterations": 0, "error": None, "status": "Failed", "history": history, "message": "f(a) or f(b) is undefined."}

        # Endpoint roots.
        if abs(fa) < 1e-12 or abs(fb) < 1e-12:
            root = a if abs(fa) < 1e-12 else b
            return {"root": round(root, self.d), "iterations": 0, "error": 0.0, "status": "Converged", "history": history, "message": "Endpoint is a root."}

        c_old = a
        error = None
        for i in range(1, max_iterations + 1):
            if fb - fa == 0:
                return {"root": None, "iterations": i - 1, "error": error, "status": "Failed", "history": history, "message": "f(b) - f(a) became zero."}

            c = (a * fb - b * fa) / (fb - fa)
            fc = self._eval_real(f_function, c)
            if fc is None:
                return {"root": None, "iterations": i, "error": error, "status": "Failed", "history": history, "message": f"f(c) is undefined at iteration {i}."}

            error = abs(c - c_old)

            history.append({ "iteration": i, "approximation": round(c, self.d), "error": round(error, self.d + 2)})

            # Error needs a previous approximation, so skip the test on iteration 1.
            if abs(fc) < 1e-12 or (i > 1 and error < tolerance):
                return { "root": round(c, self.d), "iterations": i, "error": round(error, self.d + 2), "status": "Converged", "history": history, "message": "False Position converged successfully."}

            # Keep the subinterval where the sign change remains.
            if fa * fc < 0:
                b, fb = c, fc
            else:
                a, fa = c, fc

            c_old = c

        return { "root": None, "iterations": max_iterations, "error": error, "status": "Did Not Converge", "history": history, "message": "Maximum iterations reached without convergence."}


if __name__ == "__main__":
    s1 = FalsePositionSolver("x**2 - x - 1", 1, 2, 4)
    print("Test 1:", s1.check_false_position(s1.f_expr, s1.a, s1.b))
    res = s1.false_position_method(s1.f_expr, s1.a, s1.b, s1.tol, s1.max_iter)
    print("Root:", res["root"], "| Iterations:", res["iterations"], "| Status:", res["status"])
    for row in res["history"]:
        print(row)

    s2 = FalsePositionSolver("x**2 + 1", 1, 2, 4)
    print("Test 2:", s2.check_false_position(s2.f_expr, s2.a, s2.b))

    s3 = FalsePositionSolver("1/x", -1, 2, 4)
    print("Test 3:", s3.check_false_position(s3.f_expr, s3.a, s3.b))
