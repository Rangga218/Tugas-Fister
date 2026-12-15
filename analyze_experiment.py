"""Pengolahan data eksperimen Arduino (CSV) beserta regresi linear dan ketidakpastian GUM."""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

from motor_model import rpm_to_rad_s


def linear_regression(x: list[float], y: list[float]) -> dict[str, float]:
    """Regresi linear kuadrat terkecil y = m*x + c beserta ketidakpastian gradien."""
    n = len(x)
    if n < 3:
        raise ValueError("Minimal diperlukan 3 titik data untuk regresi linear.")
    x_mean = sum(x) / n
    y_mean = sum(y) / n
    s_xx = sum((xi - x_mean) ** 2 for xi in x)
    s_xy = sum((xi - x_mean) * (yi - y_mean) for xi, yi in zip(x, y))
    slope = s_xy / s_xx
    intercept = y_mean - slope * x_mean

    residuals = [yi - (slope * xi + intercept) for xi, yi in zip(x, y)]
    sse = sum(r ** 2 for r in residuals)
    s_y = math.sqrt(sse / (n - 2))
    u_slope = s_y / math.sqrt(s_xx)
    u_intercept = s_y * math.sqrt(1.0 / n + (x_mean ** 2) / s_xx)

    ss_tot = sum((yi - y_mean) ** 2 for yi in y)
    r2 = 1.0 - (sse / ss_tot) if ss_tot > 0 else 1.0
    return {
        "slope": slope,
        "u_slope": u_slope,
        "intercept": intercept,
        "u_intercept": u_intercept,
        "s_y": s_y,
        "r2": r2,
    }


def analyze_csv(
    csv_path: Path,
    ra_ohm: float,
    u_ra_ohm: float,
    u_va_v: float,
    u_ia_a: float,
) -> dict[str, object]:
    """Kelompokkan pembacaan berulang per level PWM, hitung Eb dan ketidakpastian gabungan."""
    groups: dict[str, list[dict[str, float]]] = {}
    with csv_path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            key = row["duty_pct"].strip()
            groups.setdefault(key, []).append(
                {
                    "va": float(row["va_volt"]),
                    "ia": float(row["ia_amp"]),
                    "rpm": float(row["rpm"]),
                }
            )

    summary_rows: list[dict[str, float]] = []
    omega_list: list[float] = []
    eb_list: list[float] = []

    for duty_str, items in sorted(groups.items(), key=lambda kv: float(kv[0])):
        n = len(items)
        va_mean = sum(it["va"] for it in items) / n
        ia_mean = sum(it["ia"] for it in items) / n
        om_vals = [rpm_to_rad_s(it["rpm"]) for it in items]
        om_mean = sum(om_vals) / n

        # Ketidakpastian tipe A (standar deviasi rata-rata)
        u_a_om = (
            math.sqrt(sum((v - om_mean) ** 2 for v in om_vals) / (n * (n - 1)))
            if n > 1
            else 0.0
        )
        u_a_va = (
            math.sqrt(
                sum((it["va"] - va_mean) ** 2 for it in items) / (n * (n - 1))
            )
            if n > 1
            else 0.0
        )
        u_a_ia = (
            math.sqrt(
                sum((it["ia"] - ia_mean) ** 2 for it in items) / (n * (n - 1))
            )
            if n > 1
            else 0.0
        )

        # Ketidakpastian tipe B (instrumen) & perambatan galat Eb = Va - Ia * Ra
        u_va_tot = math.hypot(u_a_va, u_va_v)
        u_ia_tot = math.hypot(u_a_ia, u_ia_a)
        eb_mean = va_mean - ia_mean * ra_ohm
        u_eb = math.sqrt(
            u_va_tot ** 2
            + (ra_ohm * u_ia_tot) ** 2
            + (ia_mean * u_ra_ohm) ** 2
        )

        omega_list.append(om_mean)
        eb_list.append(eb_mean)
        summary_rows.append(
            {
                "duty_pct": float(duty_str),
                "n_samples": float(n),
                "Va_V": va_mean,
                "Ia_A": ia_mean,
                "omega_rad_s": om_mean,
                "u_omega_rad_s": u_a_om,
                "Eb_est_V": eb_mean,
                "u_Eb_V": u_eb,
            }
        )

    reg = linear_regression(omega_list, eb_list)
    return {"points": summary_rows, "regression_Eb_vs_omega": reg}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Analisis data CSV eksperimen Arduino motor DC"
    )
    parser.add_argument("--csv", type=Path, required=True, help="Path berkas CSV")
    parser.add_argument("--ra", type=float, default=2.18, help="Resistansi jangkar (ohm)")
    parser.add_argument("--u-ra", type=float, default=0.05, help="Ketidakpastian Ra (ohm)")
    parser.add_argument("--u-va", type=float, default=0.02, help="Ketidakpastian Va (V)")
    parser.add_argument("--u-ia", type=float, default=0.01, help="Ketidakpastian Ia (A)")
    args = parser.parse_args()

    out = analyze_csv(args.csv, args.ra, args.u_ra, args.u_va, args.u_ia)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
