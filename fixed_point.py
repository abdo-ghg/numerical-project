import math
import sympy as sp


class FixedPointSolver:

    def __init__(self, f_input=None, x0=None, d=4, g_input=None, max_iter=1000):
        self.x = sp.Symbol('x')
        self.f_expr = self._to_expr(f_input)
        self.g_expr = self._to_expr(g_input)
        self.x0 = float(x0) if x0 is not None else None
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
            return value(self.x)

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

    def check_not_applicable(self, g_expr, x0):
        if g_expr is None or x0 is None or not math.isfinite(x0):
            return False, "g(x) is missing or x0 is not a finite number."
        return True, ""

    def check_fixed_point(self, g_function, x0):
        status = ["Cannot Verify", "Not Applicable", "Applicable"]
        g_function = self._to_expr(g_function)
        is_ok, msg = self.check_not_applicable(g_function, x0)
        if not is_ok:
            return False, status[1], msg

        g0 = self._eval_real(g_function, x0)
        if g0 is None:
            return False, status[1], f"g({x0}) is undefined or not a real finite number."

        try:
            g_prime = sp.diff(g_function, self.x)
        except Exception:
            return False, status[0], "Could not compute g'(x)."

        deriv0 = self._eval_real(g_prime, x0)
        if deriv0 is None:
            return False, status[0], f"Derivative g'({x0}) is undefined or not real."

        k0 = abs(deriv0)
        if k0 >= 1:
            return False, status[1], f"|g'({x0})| = {k0:.4f} >= 1, so Fixed Point is not applicable."
        
        d0 = abs(g0 - x0)
        
        if d0 < 1e-9:
            radii = [0.1, 0.5]
        else:
            base_r = d0 / (1 - k0)
            radii = [1.2 * base_r, 1.5 * base_r, 2.0 * base_r]

        for r in radii:
            L = x0 - r
            R = x0 + r
            step = (R - L) / 50
            valid_interval = True
            max_deriv = 0.0

            for i in range(51):
                pt = L + i * step
                g_pt = self._eval_real(g_function, pt)
                d_pt = self._eval_real(g_prime, pt)

                if g_pt is None or d_pt is None or not (L <= g_pt <= R) or abs(d_pt) >= 1:
                    valid_interval = False
                    break

                max_deriv = max(max_deriv, abs(d_pt))

            if valid_interval:
                return True, status[2], (
                    f"Applicable on [{L:.4f}, {R:.4f}]: g maps it into itself "
                    f"and max |g'(x)| = {max_deriv:.4f} < 1."
                )

        return False, status[0], (
            f"|g'({x0})| = {k0:.4f} < 1, but could not verify a self-mapping "
            f"interval around x0."
        )
        
        # """
        # Check whether Fixed Point is suitable.

        # Check that g(x) is provided and g(x0) is defined and finite.
        # Justify an interval containing x0 such that g maps it into
        # itself and an appropriate convergence criterion holds, e.g.
        # |g'(x)| < 1 throughout that interval (sufficient, not necessary).
        # If the conditions cannot be verified, return "Cannot Verify".

        # Return (bool, status, explanation).
        # """
        # # TODO: Write the Fixed Point applicability check here.
        # raise NotImplementedError("Student task: implement check_fixed_point().")

    def fixed_point_method(self,g_function, x0, tolerance, max_iterations):
        history = []
        x_old = x0
        g_function = self._to_expr(g_function)
        for i in range(1, max_iterations + 1):
            x_new = self._eval_real(g_function, x_old)
            if x_new is None:
                return {"root": None, "iterations": i, "error": None, "status": "Diverged", "history": history, "message": f"Evaluation failed at iteration {i}."}

            error = abs(x_new - x_old)

            history.append({ "iteration": i, "approximation": round(x_new, self.d), "error": round(error, self.d + 2)})

            if error < tolerance:
                return { "root": round(x_new, self.d), "iterations": i, "error": round(error, self.d + 2), "status": "Converged", "history": history, "message": "Fixed Point converged successfully."}

            x_old = x_new

        return { "root": None, "iterations": max_iterations, "error": error, "status": "Did Not Converge", "history": history, "message": "Maximum iterations reached without convergence."}
        
        
        
        # """
        # Implement Fixed Point Iteration.

        # """
        # # TODO: Write the Fixed Point algorithm here.
        # raise NotImplementedError("Student task: implement Fixed Point Iteration.")
    
    
    def generate_g(self, x0=None):
        if x0 is None:
            x0 = self.x0
        if self.f_expr is None or x0 is None:
            return None

        candidates = []
        expanded_f = sp.expand(self.f_expr)
        terms = sp.Add.make_args(expanded_f)
        y = sp.Symbol('y')

        for term in terms:
            if self.x not in term.free_symbols:
                continue

            rest = expanded_f - term
            term_y = term.subs(self.x, y)

            try:
                solutions = sp.solve(sp.Eq(term_y, -rest), y)
                for sol in solutions:
                    if isinstance(sol, sp.Expr) and not sol.has(sp.I):
                        cand = sp.simplify(sol)
                        if cand != self.x and cand not in candidates:
                            candidates.append(cand)
            except Exception:
                continue

        for fallback in (self.x + self.f_expr, self.x - self.f_expr):
            cand = sp.simplify(fallback)
            if cand != self.x and cand not in candidates:
                candidates.append(cand)

        best_g = None
        best_deriv = float('inf')

        for cand in candidates:
            is_valid, status, msg = self.check_fixed_point(cand, x0)
            if is_valid:
                try:
                    g_prime = sp.diff(cand, self.x)
                    deriv_val = self._eval_real(g_prime, x0)
                    if deriv_val is not None and abs(deriv_val) < best_deriv:
                        best_deriv = abs(deriv_val)
                        best_g = cand
                except Exception:
                    continue

        if best_g is not None:
            self.g_expr = best_g
        return best_g
if __name__ == "__main__":
    s1 = FixedPointSolver("x**2 - x - 1", 1.5, 4, "sqrt(x + 1)")
    print("Test 1:", s1.check_fixed_point(s1.g_expr, s1.x0))

    s2 = FixedPointSolver("x**2 - x - 1", 1.5, 4, "x**2 - 1")
    print("Test 2:", s2.check_fixed_point(s2.g_expr, s2.x0))
    res = s1.fixed_point_method(s1.g_expr, s1.x0, 10 ** (-s1.d), s1.max_iter)
    print("Root:", res["root"], "| Iterations:", res["iterations"], "| Status:", res["status"])
    for row in res["history"]:
        print(row)
    
    s3 = FixedPointSolver("x**2 - x - 1", 1.5, 4)
    auto_g = s3.generate_g()
    print("Generated g(x):", auto_g)
    if auto_g is not None:
        print("Check:", s3.check_fixed_point(auto_g, s3.x0))
        res3 = s3.fixed_point_method(auto_g, s3.x0, s3.tol, s3.max_iter)
        print("Root:", res3["root"], "| Iterations:", res3["iterations"])