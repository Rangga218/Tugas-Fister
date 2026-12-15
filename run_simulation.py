"""Skrip utama simulasi dinamika rotasi motor DC dan ekspor data untuk Gnuplot."""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

from motor_model import (
    MotorParams,
    disk_inertia,
    first_order_analytical_step,
    make_pwm_voltage,
    rad_s_to_rpm,
    simulate_rk4,
    steady_state_analytical,
)


def write_dat(
    path: Path,
    headers: list[str],
    rows: list[list[float | str]],
    comment_header: bool = True,
    max_rows: int | None = None,
) -> None:
    """Tulis berkas data dipisahkan tab untuk Gnuplot (berkomentar) atau PGFPlots."""
    path.parent.mkdir(parents=True, exist_ok=True)
    out_rows = rows
    if max_rows is not None and len(rows) > max_rows:
        step = max(1, len(rows) // max_rows)
        out_rows = rows[::step]
        if out_rows[-1] is not rows[-1]:
            out_rows.append(rows[-1])
    with path.open("w", encoding="utf-8", newline="") as f:
        prefix = "# " if comment_header else ""
        f.write(prefix + "\t".join(headers) + "\n")
        for row in out_rows:
            formatted = [
                f"{v:.8g}" if isinstance(v, float) else str(v) for v in row
            ]
            f.write("\t".join(formatted) + "\n")


def compute_rmse(a: list[float], b: list[float]) -> float:
    """Hitung Root Mean Square Error antara dua deret data."""
    if not a or len(a) != len(b):
        return 0.0
    mse = sum((x - y) ** 2 for x, y in zip(a, b)) / len(a)
    return math.sqrt(mse)


def settling_time_2pct(rows: list[dict[str, float]], omega_ss: float) -> float:
    """Cari waktu tunak (kriteria 2% dari nilai akhir) dari hasil simulasi."""
    if omega_ss <= 0.0:
        return 0.0
    tol = 0.02 * omega_ss
    for idx in range(len(rows) - 1, -1, -1):
        if abs(rows[idx]["omega"] - omega_ss) > tol:
            if idx + 1 < len(rows):
                return rows[idx + 1]["t"]
            return rows[idx]["t"]
    return 0.0


def run_all(config_path: Path, root_dir: Path) -> dict[str, object]:
    """Jalankan seluruh skenario verifikasi dan eksperimen numerik."""
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    m_cfg = cfg["motor"]
    d_cfg = cfg["mechanical_disk_default"]
    sim_cfg = cfg["simulation"]
    pwm_cfg = cfg["pwm"]
    sw_cfg = cfg["sweeps"]
    inst_cfg = cfg["instrumentation"]

    j_disk_default = disk_inertia(d_cfg["mass_kg"], d_cfg["radius_m"])
    params = MotorParams(
        Ra=m_cfg["Ra"],
        La=m_cfg["La"],
        Ke=m_cfg["Ke"],
        Kt=m_cfg["Kt"],
        J_rotor=m_cfg["J_rotor"],
        B=m_cfg["B"],
        J_load=j_disk_default,
    )

    dt = float(sim_cfg["dt"])
    t_end = float(sim_cfg["t_end"])
    stride = int(sim_cfg["sample_stride"])
    va_nom = float(m_cfg["Va_nom"])

    data_dir = root_dir / "data"
    latex_data_dir = root_dir / "latex" / "data"
    results_dir = root_dir / "results"
    data_dir.mkdir(parents=True, exist_ok=True)
    latex_data_dir.mkdir(parents=True, exist_ok=True)
    results_dir.mkdir(parents=True, exist_ok=True)

    summary: dict[str, object] = {
        "motor_reference": cfg["metadata"]["motor_reference"],
        "J_rotor": params.J_rotor,
        "J_disk_default": j_disk_default,
        "J_total_default": params.J_total,
        "tau_e_s": params.tau_e,
        "tau_m_s": params.tau_m,
    }

    # 1. Verifikasi: RK4 orde-2 vs Analitik orde-1 pada Va = 12 V, TL = 0
    res_base = simulate_rk4(
        params, lambda _t: va_nom, TL=0.0, dt=dt, t_end=t_end, sample_stride=stride
    )
    ss_base = steady_state_analytical(params, va_nom, TL=0.0)

    ver_rows: list[list[float]] = []
    om_rk4_list: list[float] = []
    om_an1_list: list[float] = []
    ia_rk4_list: list[float] = []
    ia_an1_list: list[float] = []
    for r in res_base["rows"]:  # type: ignore[index]
        om_an1, ia_an1, eb_an1 = first_order_analytical_step(
            params, va_nom, 0.0, r["t"]
        )
        om_rk4_list.append(r["omega"])
        om_an1_list.append(om_an1)
        ia_rk4_list.append(r["Ia"])
        ia_an1_list.append(ia_an1)
        ver_rows.append(
            [
                r["t"],
                r["omega"],
                om_an1,
                r["Ia"],
                ia_an1,
                r["Eb"],
                eb_an1,
                r["omega"] - om_an1,
            ]
        )
    write_dat(
        data_dir / "verifikasi_transien.dat",
        [
            "t_s",
            "omega_rk4_rad_s",
            "omega_analitik1_rad_s",
            "Ia_rk4_A",
            "Ia_analitik1_A",
            "Eb_rk4_V",
            "Eb_analitik1_V",
            "selisih_omega_rad_s",
        ],
        ver_rows,
    )

    omega_final = res_base["final"]["omega"]  # type: ignore[index]
    rel_err_ss_pct = (
        abs(omega_final - ss_base["omega_ss"]) / ss_base["omega_ss"] * 100.0
    )
    summary["verifikasi_baseline"] = {
        "omega_ss_analitik_rad_s": ss_base["omega_ss"],
        "omega_akhir_rk4_rad_s": omega_final,
        "galat_relatif_ss_pct": rel_err_ss_pct,
        "rmse_omega_rk4_vs_orde1_rad_s": compute_rmse(om_rk4_list, om_an1_list),
        "rmse_ia_rk4_vs_orde1_A": compute_rmse(ia_rk4_list, ia_an1_list),
        "ia_puncak_rk4_A": max(ia_rk4_list),
        "ia_puncak_orde1_A": va_nom / params.Ra,
        "energy": res_base["energy"],
    }

    # 2. Uji konvergensi langkah waktu dt
    dt_candidates = [5e-5, 2e-5, 1e-5, 5e-6]
    conv_rows: list[list[float]] = []
    conv_summary: list[dict[str, float]] = []
    for dt_c in dt_candidates:
        stride_c = max(1, int(round(0.005 / dt_c)))
        res_c = simulate_rk4(
            params, lambda _t: va_nom, TL=0.0, dt=dt_c, t_end=t_end, sample_stride=stride_c
        )
        om_end = res_c["final"]["omega"]  # type: ignore[index]
        err_pct = abs(om_end - ss_base["omega_ss"]) / ss_base["omega_ss"] * 100.0
        e_res_pct = res_c["energy"]["rel_residual_pct"]  # type: ignore[index]
        conv_rows.append([dt_c, om_end, err_pct, e_res_pct])
        conv_summary.append(
            {
                "dt_s": dt_c,
                "omega_akhir_rad_s": om_end,
                "galat_ss_pct": err_pct,
                "residu_energi_pct": e_res_pct,
            }
        )
    write_dat(
        data_dir / "konvergensi_dt.dat",
        ["dt_s", "omega_akhir_rad_s", "galat_ss_pct", "residu_energi_pct"],
        conv_rows,
    )
    summary["konvergensi_dt"] = conv_summary

    # 3. Perbandingan PWM switching (1 kHz) vs tegangan rata-rata DC (D = 0.5 -> 6 V)
    vs = float(pwm_cfg["Vs"])
    f_pwm = float(pwm_cfg["freq_hz"])
    dt_pwm = 1e-5
    t_end_pwm = 0.9
    stride_pwm = 20  # setiap 0.2 ms -> 5 titik per periode 1 ms
    pwm_fn = make_pwm_voltage(vs, duty=0.5, freq_hz=f_pwm)
    res_pwm = simulate_rk4(
        params, pwm_fn, TL=0.0, dt=dt_pwm, t_end=t_end_pwm, sample_stride=stride_pwm
    )
    res_dc_eq = simulate_rk4(
        params,
        lambda _t: 0.5 * vs,
        TL=0.0,
        dt=dt_pwm,
        t_end=t_end_pwm,
        sample_stride=stride_pwm,
    )
    pwm_comp_rows: list[list[float]] = []
    for rp, rd in zip(res_pwm["rows"], res_dc_eq["rows"]):  # type: ignore[arg-type]
        pwm_comp_rows.append(
            [rp["t"], rp["Va"], rp["Ia"], rp["omega"], rd["Ia"], rd["omega"]]
        )
    write_dat(
        data_dir / "pwm_vs_dc.dat",
        [
            "t_s",
            "Va_pwm_V",
            "Ia_pwm_A",
            "omega_pwm_rad_s",
            "Ia_dc_avg_A",
            "omega_dc_avg_rad_s",
        ],
        pwm_comp_rows,
    )

    # Ringkasan semua duty cycle PWM (diambil pada 20 ms terakhir setelah kondisi tunak)
    duty_rows: list[list[float]] = []
    duty_summary: list[dict[str, float]] = []
    for duty in pwm_cfg["duty_cycles"]:
        fn_d = make_pwm_voltage(vs, duty=float(duty), freq_hz=f_pwm)
        r_d = simulate_rk4(
            params, fn_d, TL=0.0, dt=dt_pwm, t_end=t_end_pwm, sample_stride=10
        )
        # stride 10 * 1e-5 s = 0.1 ms -> 200 sampel terakhir = 20 ms (20 periode PWM)
        tail = r_d["rows"][-200:]  # type: ignore[index]
        om_mean = sum(x["omega"] for x in tail) / len(tail)
        ia_mean = sum(x["Ia"] for x in tail) / len(tail)
        om_ripple = max(x["omega"] for x in tail) - min(x["omega"] for x in tail)
        ia_ripple = max(x["Ia"] for x in tail) - min(x["Ia"] for x in tail)
        ss_eq = steady_state_analytical(params, float(duty) * vs, TL=0.0)
        duty_rows.append(
            [
                float(duty),
                float(duty) * vs,
                om_mean,
                ss_eq["omega_ss"],
                ia_mean,
                om_ripple,
                ia_ripple,
            ]
        )
        duty_summary.append(
            {
                "duty": float(duty),
                "V_avg_V": float(duty) * vs,
                "omega_pwm_mean_rad_s": om_mean,
                "omega_dc_analitik_rad_s": ss_eq["omega_ss"],
                "omega_ripple_pp_rad_s": om_ripple,
                "ia_ripple_pp_A": ia_ripple,
            }
        )
    write_dat(
        data_dir / "sweep_pwm_duty.dat",
        [
            "duty",
            "V_avg_V",
            "omega_pwm_mean_rad_s",
            "omega_dc_analitik_rad_s",
            "Ia_pwm_mean_A",
            "omega_ripple_pp_rad_s",
            "Ia_ripple_pp_A",
        ],
        duty_rows,
    )
    summary["pwm_duty_sweep"] = duty_summary

    # 4. Eksperimen 1: Variasi tegangan Va = 3, 6, 9, 12 V (TL = 0 dan TL = 0.010 N.m)
    voltages = [float(v) for v in sw_cfg["voltages_V"]]
    trans_v_cols: dict[float, list[dict[str, float]]] = {}
    for v in voltages:
        res_v = simulate_rk4(
            params, lambda _t, val=v: val, TL=0.0, dt=dt, t_end=t_end, sample_stride=stride
        )
        trans_v_cols[v] = res_v["rows"]  # type: ignore[assignment]

    n_pts = len(trans_v_cols[voltages[0]])
    sweep_v_trans_rows: list[list[float]] = []
    for i in range(n_pts):
        row_i = [trans_v_cols[voltages[0]][i]["t"]]
        for v in voltages:
            row_i.append(trans_v_cols[v][i]["omega"])
        for v in voltages:
            row_i.append(trans_v_cols[v][i]["Eb"])
        sweep_v_trans_rows.append(row_i)
    write_dat(
        data_dir / "sweep_tegangan_transien.dat",
        ["t_s"]
        + [f"omega_V{int(v)}" for v in voltages]
        + [f"Eb_V{int(v)}" for v in voltages],
        sweep_v_trans_rows,
    )

    kar_rows: list[list[float]] = []
    kar_summary: list[dict[str, float]] = []
    tl_loaded = 0.010  # 10 mN.m
    for v in voltages:
        ss0 = steady_state_analytical(params, v, TL=0.0)
        ss_l = steady_state_analytical(params, v, TL=tl_loaded)
        kar_rows.append(
            [
                v,
                ss0["omega_ss"],
                ss0["rpm_ss"],
                ss0["Eb_ss"],
                ss0["Ia_ss"],
                ss0["IaRa_drop"],
                ss_l["omega_ss"],
                ss_l["rpm_ss"],
                ss_l["Eb_ss"],
                ss_l["Ia_ss"],
                ss_l["IaRa_drop"],
            ]
        )
        kar_summary.append(
            {
                "Va_V": v,
                "omega_noload_rad_s": ss0["omega_ss"],
                "Eb_noload_V": ss0["Eb_ss"],
                "IaRa_noload_V": ss0["IaRa_drop"],
                "omega_loaded_rad_s": ss_l["omega_ss"],
                "Eb_loaded_V": ss_l["Eb_ss"],
                "Ia_loaded_A": ss_l["Ia_ss"],
                "IaRa_loaded_V": ss_l["IaRa_drop"],
            }
        )
    write_dat(
        data_dir / "karakteristik_va_eb_omega.dat",
        [
            "Va_V",
            "omega_0_rad_s",
            "rpm_0",
            "Eb_0_V",
            "Ia_0_A",
            "IaRa_0_V",
            "omega_load_rad_s",
            "rpm_load",
            "Eb_load_V",
            "Ia_load_A",
            "IaRa_load_V",
        ],
        kar_rows,
    )
    summary["karakteristik_tegangan"] = kar_summary

    # 5. Eksperimen 2: Variasi torsi beban TL pada Va = 12 V
    torques = [float(tl) for tl in sw_cfg["load_torques_Nm"]]
    trans_tl_cols: dict[float, list[dict[str, float]]] = {}
    tl_summary: list[dict[str, float]] = []
    tl_ss_rows: list[list[float]] = []
    for tl in torques:
        res_tl = simulate_rk4(
            params, lambda _t: va_nom, TL=tl, dt=dt, t_end=t_end, sample_stride=stride
        )
        trans_tl_cols[tl] = res_tl["rows"]  # type: ignore[assignment]
        ss_tl = steady_state_analytical(params, va_nom, TL=tl)
        tl_ss_rows.append(
            [
                tl * 1000.0,
                ss_tl["omega_ss"],
                ss_tl["rpm_ss"],
                ss_tl["Eb_ss"],
                ss_tl["Ia_ss"],
                ss_tl["IaRa_drop"],
                (ss_tl["P_mech"] / ss_tl["P_in"] * 100.0) if ss_tl["P_in"] > 0 else 0.0,
            ]
        )
        tl_summary.append(
            {
                "TL_mNm": tl * 1000.0,
                "omega_ss_rad_s": ss_tl["omega_ss"],
                "Eb_ss_V": ss_tl["Eb_ss"],
                "Ia_ss_A": ss_tl["Ia_ss"],
                "IaRa_V": ss_tl["IaRa_drop"],
            }
        )
    sweep_tl_trans_rows: list[list[float]] = []
    for i in range(n_pts):
        row_i = [trans_tl_cols[torques[0]][i]["t"]]
        for tl in torques:
            row_i.append(trans_tl_cols[tl][i]["omega"])
        for tl in torques:
            row_i.append(trans_tl_cols[tl][i]["Ia"])
        sweep_tl_trans_rows.append(row_i)
    write_dat(
        data_dir / "sweep_beban_transien.dat",
        ["t_s"]
        + [f"omega_TL{int(tl*1000)}mNm" for tl in torques]
        + [f"Ia_TL{int(tl*1000)}mNm" for tl in torques],
        sweep_tl_trans_rows,
    )
    write_dat(
        data_dir / "sweep_beban_tunak.dat",
        [
            "TL_mNm",
            "omega_ss_rad_s",
            "rpm_ss",
            "Eb_ss_V",
            "Ia_ss_A",
            "IaRa_V",
            "efisiensi_elektromekanik_pct",
        ],
        tl_ss_rows,
    )
    summary["sweep_beban"] = tl_summary

    # 6. Eksperimen 3: Variasi momen inersia cakram J (TL = 5 mN.m, Va = 12 V)
    masses = [float(m) for m in sw_cfg["disk_masses_kg"]]
    radius_m = float(sw_cfg["disk_radius_m"])
    t_end_j = 1.0
    trans_j_cols: dict[float, list[dict[str, float]]] = {}
    j_summary_rows: list[list[float]] = []
    j_summary: list[dict[str, float]] = []
    for m_disk in masses:
        j_d = disk_inertia(m_disk, radius_m)
        p_j = MotorParams(
            Ra=params.Ra,
            La=params.La,
            Ke=params.Ke,
            Kt=params.Kt,
            J_rotor=params.J_rotor,
            B=params.B,
            J_load=j_d,
        )
        res_j = simulate_rk4(
            p_j, lambda _t: va_nom, TL=0.005, dt=dt, t_end=t_end_j, sample_stride=stride
        )
        rows_j = res_j["rows"]  # type: ignore[assignment]
        trans_j_cols[m_disk] = rows_j
        ss_j = steady_state_analytical(p_j, va_nom, TL=0.005)
        ts_2 = settling_time_2pct(rows_j, ss_j["omega_ss"])
        j_summary_rows.append(
            [m_disk * 1000.0, p_j.J_total * 1e6, p_j.tau_m * 1000.0, ts_2 * 1000.0, ss_j["omega_ss"]]
        )
        j_summary.append(
            {
                "massa_cakram_g": m_disk * 1000.0,
                "J_total_kg_m2": p_j.J_total,
                "tau_m_ms": p_j.tau_m * 1000.0,
                "t_settling_2pct_ms": ts_2 * 1000.0,
                "omega_ss_rad_s": ss_j["omega_ss"],
            }
        )
    n_pts_j = len(trans_j_cols[masses[0]])
    sweep_j_rows: list[list[float]] = []
    for i in range(n_pts_j):
        row_i = [trans_j_cols[masses[0]][i]["t"]]
        for m_disk in masses:
            row_i.append(trans_j_cols[m_disk][i]["omega"])
        sweep_j_rows.append(row_i)
    write_dat(
        data_dir / "sweep_inersia_transien.dat",
        ["t_s"] + [f"omega_m{int(m*1000)}g" for m in masses],
        sweep_j_rows,
    )
    write_dat(
        data_dir / "sweep_inersia_ringkasan.dat",
        ["massa_g", "J_total_u_kgm2", "tau_m_ms", "ts_2pct_ms", "omega_ss_rad_s"],
        j_summary_rows,
    )
    summary["sweep_inersia"] = j_summary

    # 7. Kaitan Instrumentasi: Kuantisasi Encoder & Kurva Sensor Tachogenerator
    ppr_default = int(inst_cfg["encoder_ppr"])
    quad = int(inst_cfg["quadrature_factor"])
    t_win = float(inst_cfg["sample_window_s"])
    counts_per_rev = ppr_default * quad
    d_omega_step = (2.0 * math.pi) / (counts_per_rev * t_win)

    # Kuantisasi pembacaan encoder sepanjang transien baseline
    enc_rows: list[list[float]] = []
    t_next_sample = t_win
    theta_acc = 0.0
    prev_t = 0.0
    prev_om = 0.0
    theta_prev_sample = 0.0
    for r in res_base["rows"]:  # type: ignore[index]
        dt_r = r["t"] - prev_t
        theta_acc += 0.5 * (prev_om + r["omega"]) * dt_r
        prev_t = r["t"]
        prev_om = r["omega"]
        if r["t"] >= t_next_sample - 1e-9:
            ticks = int(math.floor(theta_acc / (2.0 * math.pi) * counts_per_rev)) - int(
                math.floor(theta_prev_sample / (2.0 * math.pi) * counts_per_rev)
            )
            omega_meas = (2.0 * math.pi * ticks) / (counts_per_rev * t_win)
            enc_rows.append([r["t"], r["omega"], omega_meas, omega_meas - r["omega"]])
            theta_prev_sample = theta_acc
            t_next_sample += t_win
    write_dat(
        data_dir / "simulasi_encoder_kuantisasi.dat",
        ["t_s", "omega_aktual_rad_s", "omega_encoder_rad_s", "galat_kuantisasi_rad_s"],
        enc_rows,
    )

    # Perbandingan Eb motor vs V_tacho dan resolusi encoder untuk beberapa PPR
    tacho_gain = float(inst_cfg["tacho_gain_V_per_rad_s"])
    sensor_comp_rows: list[list[float]] = []
    for om_val in range(0, 550, 25):
        sensor_comp_rows.append(
            [
                float(om_val),
                params.Ke * om_val,
                tacho_gain * om_val,
            ]
        )
    write_dat(
        data_dir / "perbandingan_eb_tacho.dat",
        ["omega_rad_s", "Eb_motor_V", "V_tachogenerator_V"],
        sensor_comp_rows,
    )

    adc_lsb_v = (float(inst_cfg["v_ref"]) / ((2 ** int(inst_cfg["adc_bits"])) - 1)) * float(
        inst_cfg["divider_ratio"]
    )
    summary["instrumentasi"] = {
        "encoder_ppr": ppr_default,
        "counts_per_rev": counts_per_rev,
        "sample_window_s": t_win,
        "resolusi_omega_rad_s": d_omega_step,
        "resolusi_rpm": rad_s_to_rpm(d_omega_step),
        "adc_resolusi_tegangan_V": adc_lsb_v,
        "tacho_gain_V_per_rad_s": tacho_gain,
    }

    # Simpan salinan ringkas (tanpa '#') ke latex/data/ agar PGFPlots langsung merender grafik
    ver_headers = [
        "t_s",
        "omega_rk4_rad_s",
        "omega_analitik1_rad_s",
        "Ia_rk4_A",
        "Ia_analitik1_A",
        "Eb_rk4_V",
        "Eb_analitik1_V",
        "selisih_omega_rad_s",
    ]
    ver_compact = [r for i, r in enumerate(ver_rows) if r[0] <= 0.01 or i % 10 == 0 or i == len(ver_rows) - 1]
    write_dat(latex_data_dir / "verifikasi_transien.dat", ver_headers, ver_compact, comment_header=False)
    write_dat(
        latex_data_dir / "sweep_tegangan_transien.dat",
        ["t_s"] + [f"omega_V{int(v)}" for v in voltages] + [f"Eb_V{int(v)}" for v in voltages],
        sweep_v_trans_rows,
        comment_header=False,
        max_rows=100,
    )
    write_dat(
        latex_data_dir / "karakteristik_va_eb_omega.dat",
        [
            "Va_V", "omega_0_rad_s", "rpm_0", "Eb_0_V", "Ia_0_A", "IaRa_0_V",
            "omega_load_rad_s", "rpm_load", "Eb_load_V", "Ia_load_A", "IaRa_load_V",
        ],
        kar_rows,
        comment_header=False,
    )
    write_dat(
        latex_data_dir / "sweep_beban_transien.dat",
        ["t_s"] + [f"omega_TL{int(tl*1000)}mNm" for tl in torques] + [f"Ia_TL{int(tl*1000)}mNm" for tl in torques],
        sweep_tl_trans_rows,
        comment_header=False,
        max_rows=100,
    )
    write_dat(
        latex_data_dir / "sweep_inersia_transien.dat",
        ["t_s"] + [f"omega_m{int(m*1000)}g" for m in masses],
        sweep_j_rows,
        comment_header=False,
        max_rows=100,
    )
    write_dat(
        latex_data_dir / "simulasi_encoder_kuantisasi.dat",
        ["t_s", "omega_aktual_rad_s", "omega_encoder_rad_s", "galat_kuantisasi_rad_s"],
        enc_rows,
        comment_header=False,
    )
    write_dat(
        latex_data_dir / "perbandingan_eb_tacho.dat",
        ["omega_rad_s", "Eb_motor_V", "V_tachogenerator_V"],
        sensor_comp_rows,
        comment_header=False,
    )

    # Simpan ringkasan JSON
    (results_dir / "ringkasan_simulasi.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Simulasi Dinamika Rotasi dan Tegangan Motor DC"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "config" / "params.json",
        help="Path berkas konfigurasi JSON",
    )
    args = parser.parse_args()
    root_dir = Path(__file__).resolve().parent.parent
    summary = run_all(args.config, root_dir)

    ver = summary["verifikasi_baseline"]  # type: ignore[index]
    inst = summary["instrumentasi"]  # type: ignore[index]
    print("=== RINGKASAN SIMULASI MOTOR DC ===")
    print(f"Motor acuan            : {summary['motor_reference']}")
    print(f"J_total (default)      : {summary['J_total_default']:.4e} kg.m^2")
    print(f"tau_e = {summary['tau_e_s']*1000:.3f} ms | tau_m = {summary['tau_m_s']*1000:.2f} ms")
    print(
        f"Steady-state omega     : analitik = {ver['omega_ss_analitik_rad_s']:.3f} rad/s, "
        f"RK4 = {ver['omega_akhir_rk4_rad_s']:.3f} rad/s "
        f"(galat {ver['galat_relatif_ss_pct']:.5f}%)"
    )
    print(
        f"RMSE RK4 vs Orde-1     : omega = {ver['rmse_omega_rk4_vs_orde1_rad_s']:.4f} rad/s, "
        f"Ia = {ver['rmse_ia_rk4_vs_orde1_A']:.4f} A"
    )
    print(
        f"Arus puncak start      : RK4 (dengan La) = {ver['ia_puncak_rk4_A']:.3f} A, "
        f"Orde-1 (tanpa La) = {ver['ia_puncak_orde1_A']:.3f} A"
    )
    print(
        f"Residu kekekalan energi: {ver['energy']['rel_residual_pct']:.5f}% "
        f"(E_in = {ver['energy']['E_in']:.4f} J)"
    )
    print(
        f"Resolusi encoder       : {inst['resolusi_omega_rad_s']:.4f} rad/s "
        f"({inst['resolusi_rpm']:.2f} RPM) pada {inst['counts_per_rev']} CPR, "
        f"Ts = {inst['sample_window_s']*1000:.0f} ms"
    )
    print("Data Gnuplot berhasil diekspor ke folder data/ dan results/ringkasan_simulasi.json")


if __name__ == "__main__":
    main()
