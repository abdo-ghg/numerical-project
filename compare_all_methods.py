"""
Automatic Comparison Module ("Compare All Methods")
===================================================
Checks applicability of Bisection, False Position, and Fixed Point Iteration
before running any algorithm, executes only applicable methods under the same
tolerance, compares converged results, and recommends the fastest method.
"""

import math
from bisection import BisectionSolver
from false_position import FalsePositionSolver
from fixed_point import FixedPointSolver


def _make_result(root=None, iterations=0, error=None,
                 status="Not Run", history=None, message=""):
    """Build a standard solver result dictionary matching main.py's format."""
    return {
        "root": root,
        "iterations": iterations,
        "error": error,
        "status": status,
        "history": history or [],
        "message": message,
    }


def _check_all_methods(data, d, max_iterations):
    """Phase 1: Check applicability of all three methods before running any."""
    checks = []

    # 1) Bisection check
    try:
        bisection_solver = BisectionSolver(
            data.get("f"), data.get("a"), data.get("b"),
            d=d, max_iter=max_iterations,
        )
        applicable, status_text, msg = bisection_solver.check_bisection(
            data.get("f"), data.get("a"), data.get("b")
        )
    except Exception as err:
        bisection_solver = None
        applicable, status_text, msg = False, "Cannot Verify", f"Check error: {err}"

    checks.append({
        "method": "Bisection",
        "applicable": bool(applicable) and bisection_solver is not None,
        "status_text": status_text,
        "message": msg,
        "solver": bisection_solver,
    })

    # 2) False Position check
    try:
        false_pos_solver = FalsePositionSolver(
            data.get("f"), data.get("a"), data.get("b"),
            d=d, max_iter=max_iterations,
        )
        applicable, status_text, msg = false_pos_solver.check_false_position(
            data.get("f"), data.get("a"), data.get("b")
        )
    except Exception as err:
        false_pos_solver = None
        applicable, status_text, msg = False, "Cannot Verify", f"Check error: {err}"

    checks.append({
        "method": "False Position",
        "applicable": bool(applicable) and false_pos_solver is not None,
        "status_text": status_text,
        "message": msg,
        "solver": false_pos_solver,
    })

    # 3) Fixed Point check
    try:
        fixed_point_solver = FixedPointSolver(
            data.get("f"), data.get("x0"), d,
            data.get("g"), max_iterations,
        )
        if fixed_point_solver.g_expr is None:
            fixed_point_solver.generate_g()

        if fixed_point_solver.g_expr is None:
            applicable, status_text, msg = (
                False,
                "Not Applicable",
                "Fixed Point requires g(x), and none could be generated from f(x).",
            )
        else:
            applicable, status_text, msg = fixed_point_solver.check_fixed_point(
                fixed_point_solver.g_expr, fixed_point_solver.x0
            )
            if data.get("g") is None:
                msg = f"Auto-generated g(x) = {fixed_point_solver.g_expr} | {msg}"
    except Exception as err:
        fixed_point_solver = None
        applicable, status_text, msg = False, "Cannot Verify", f"Check error: {err}"

    checks.append({
        "method": "Fixed Point",
        "applicable": bool(applicable) and fixed_point_solver is not None,
        "status_text": status_text,
        "message": msg,
        "solver": fixed_point_solver,
    })

    return checks


def _execute_method(check, data, tolerance, max_iterations):
    """Run a single method whose applicability check passed."""
    method = check["method"]
    solver = check["solver"]

    if method == "Bisection":
        return solver.bisection_method(
            data.get("f"), data.get("a"), data.get("b"),
            tolerance, max_iterations,
        )
    if method == "False Position":
        return solver.false_position_method(
            data.get("f"), data.get("a"), data.get("b"),
            tolerance, max_iterations,
        )
    if method == "Fixed Point":
        return solver.fixed_point_method(
            solver.g_expr, solver.x0,
            tolerance, max_iterations,
        )
    raise ValueError(f"Unknown method: {method}")


def _rank_key(result):
    """Sort converged methods by fewest iterations, then smallest error."""
    iters = result.get("iterations")
    err = result.get("error")
    return (
        iters if iters is not None else float("inf"),
        err if err is not None else float("inf"),
    )


def compare_all_methods(data):
    """
    Automatic mode:
      1. Check applicability of all three methods before running any.
      2. Execute only methods whose checks pass, using the same d-derived tolerance.
      3. Exclude non-converged methods from the recommendation.
      4. Recommend the converged method with the fewest iterations.
      5. Explain why each method was run or skipped.

    Returns:
        (results, explanation)
    """
    if data.get("d") is not None:
        d = int(data["d"])
        tolerance = data.get("tolerance")
        if tolerance is None:
            tolerance = 10 ** (-d)
    elif data.get("tolerance") is not None:
        tolerance = float(data["tolerance"])
        d = max(1, round(-math.log10(tolerance))) if 0 < tolerance < 1 else 4
    else:
        d = 4
        tolerance = 10 ** (-d)

    max_iterations = int(data.get("max_iterations", 1000))

    # --- PHASE 1: CHECK ALL THREE METHODS FIRST ---------------------------
    checks = _check_all_methods(data, d, max_iterations)

    # --- PHASE 2: RUN ONLY APPLICABLE METHODS -----------------------------
    results = []
    lines = [
        f"Automatic Comparison (d = {d}, tolerance = 1e-{d}).",
        "",
    ]

    for check in checks:
        method = check["method"]
        status_text = check["status_text"]
        check_msg = check["message"]

        if not check["applicable"]:
            r = _make_result(status="Not Run", message=check_msg)
            r["method"] = method
            r["applicability"] = status_text
            results.append(r)
            lines.append(f"{method}: Skipped ({status_text}) — {check_msg}")
            continue

        try:
            r = _execute_method(check, data, tolerance, max_iterations)
        except Exception as err:
            fail_status = "Diverged" if method == "Fixed Point" else "Failed"
            r = _make_result(status=fail_status, message=f"Execution error: {err}")

        r["method"] = method
        r["applicability"] = status_text
        exec_status = r.get("status", "Unknown")
        exec_msg = r.get("message", "")

        if not exec_msg:
            r["message"] = check_msg

        results.append(r)

        if exec_status == "Converged":
            lines.append(
                f"{method}: Executed ({status_text}) — {check_msg} "
                f"Result: Converged to {r.get('root')} in "
                f"{r.get('iterations')} iteration(s) (error ≈ {r.get('error')})."
            )
        else:
            detail = f" {exec_msg}" if exec_msg else ""
            lines.append(
                f"{method}: Executed ({status_text}) — {check_msg} "
                f"Result: {exec_status} after {r.get('iterations', '—')} "
                f"iteration(s).{detail}"
            )

    # --- PHASE 3: COMPARE CONVERGED METHODS & RECOMMEND -------------------
    converged = [r for r in results if r.get("status") == "Converged"]

    lines.append("")
    if not converged:
        lines.append(
            "Recommendation: No method successfully converged. No suitable "
            "solution was obtained — please review the inputs (interval [a, b], "
            "g(x), initial guess x0, and decimal places d)."
        )
    else:
        ranked = sorted(converged, key=_rank_key)
        best = ranked[0]
        min_iters = best.get("iterations")
        tied_on_iters = [r for r in ranked if r.get("iterations") == min_iters]

        if len(tied_on_iters) > 1 and all(
            r.get("error") == best.get("error") for r in tied_on_iters
        ):
            tied_names = " and ".join(r["method"] for r in tied_on_iters)
            lines.append(
                f"Recommended method: {tied_names} (tied — "
                f"root ≈ {best['root']}, iterations = {best['iterations']}, "
                f"error ≈ {best['error']})."
            )
            others = [r for r in ranked if r not in tied_on_iters]
        else:
            lines.append(
                f"Recommended method: {best['method']} "
                f"(root ≈ {best['root']}, iterations = {best['iterations']}, "
                f"error ≈ {best['error']})."
            )
            others = ranked[1:]

        if others:
            other_summary = ", ".join(
                f"{r['method']} ({r['iterations']} it., error ≈ {r['error']})"
                for r in others
            )
            lines.append(f"Other converged methods: {other_summary}.")

        lines.append(
            f"Selection criterion: fewest iterations to reach tolerance 1e-{d}."
        )

    return results, "\n".join(lines)


if __name__ == "__main__":
    sample = {
        "f": "x**2 - x - 1",
        "g": "sqrt(x + 1)",
        "a": 1.0,
        "b": 2.0,
        "x0": 1.5,
        "d": 4,
        "tolerance": 1e-4,
        "max_iterations": 1000,
    }
    res_list, summary = compare_all_methods(sample)
    print(summary)
    print("\nTable rows:")
    for item in res_list:
        print(
            f"  {item['method']:15} | {item['applicability']:14} | "
            f"root={item['root']} | it={item['iterations']} | "
            f"err={item['error']} | {item['status']}"
        )
