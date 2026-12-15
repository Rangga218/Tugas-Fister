"""Model matematis dan solver numerik dinamika rotasi motor DC magnet permanen."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class MotorParams:
    """Parameter fisik motor DC dan beban inersia terkopel (satuan SI)."""

    Ra: float       # Resistansi jangkar (ohm)
    La: float       # Induktansi jangkar (H)
    Ke: float       # Konstanta back-EMF (V.s/rad)
    Kt: float       # Konstanta torsi (N.m/A)
    J_rotor: float  # Momen inersia rotor (kg.m^2)
    B: float        # Koefisien gesek viskos (N.m.s/rad)
    J_load: float = 0.0  # Momen inersia beban tambahan, mis. cakram (kg.m^2)

    @property
    def J_total(self) -> float:
        """Momen inersia total sistem rotor dan beban (kg.m^2)."""
        return self.J_rotor + self.J_load

    @property
    def tau_e(self) -> float:
        """Konstanta waktu listrik L_a / R_a (s)."""
        return self.La / self.Ra

    @property
    def tau_m(self) -> float:
        """Konstanta waktu mekanik tereduksi orde-1 (s)."""
        return (self.J_total * self.Ra) / (self.Ra * self.B + self.Ke * self.Kt)


def disk_inertia(mass_kg: float, radius_m: float) -> float:
    """Hitung momen inersia cakram pejal homogen: J = 0.5 * m * r^2."""
    return 0.5 * mass_kg * (radius_m ** 2)


def rpm_to_rad_s(rpm: float) -> float:
    """Konversi kecepatan putar dari RPM ke rad/s."""
    return (2.0 * math.pi * rpm) / 60.0


def rad_s_to_rpm(omega: float) -> float:
    """Konversi kecepatan sudut dari rad/s ke RPM."""
    return (omega * 60.0) / (2.0 * math.pi)


def steady_state_analytical(
    params: MotorParams, Va: float, TL: float = 0.0
) -> dict[str, float]:
    """Solusi analitik kondisi tunak (dI_a/dt = 0, d_omega/dt = 0)."""
    denom = params.Ra * params.B + params.Ke * params.Kt
    omega_ss = (params.Kt * Va - params.Ra * TL) / denom
    if omega_ss < 0.0 and TL > (params.Kt * Va) / params.Ra:
        # Jika torsi beban melebihi torsi stall, rotor tidak berputar (stall).
        omega_ss = 0.0
        Ia_ss = Va / params.Ra
    else:
        Ia_ss = (params.B * omega_ss + TL) / params.Kt
    Eb_ss = params.Ke * omega_ss
    Te_ss = params.Kt * Ia_ss
    return {
        "Va": Va,
        "TL": TL,
        "omega_ss": omega_ss,
        "rpm_ss": rad_s_to_rpm(omega_ss),
        "Ia_ss": Ia_ss,
        "Eb_ss": Eb_ss,
        "IaRa_drop": Ia_ss * params.Ra,
        "Te_ss": Te_ss,
        "P_in": Va * Ia_ss,
        "P_mech": Te_ss * omega_ss,
    }


def first_order_analytical_step(
    params: MotorParams, Va: float, TL: float, t: float
) -> tuple[float, float, float]:
    """Solusi analitik orde-1 (mengabaikan L_a) untuk masukan tangga Va dari diam."""
    ss = steady_state_analytical(params, Va, TL)
    tau = params.tau_m
    exp_term = math.exp(-t / tau)
    omega = ss["omega_ss"] * (1.0 - exp_term)
    Eb = params.Ke * omega
    Ia = (Va - Eb) / params.Ra
    return omega, Ia, Eb


def simulate_rk4(
    params: MotorParams,
    voltage_fn: Callable[[float], float],
    TL: float,
    dt: float,
    t_end: float,
    sample_stride: int = 1,
    omega0: float = 0.0,
    ia0: float = 0.0,
) -> dict[str, object]:
    """Integrasi ODE orde-2 motor DC menggunakan metode Runge-Kutta orde-4 (RK4).

    Persamaan keadaan:
        dI_a/dt  = (V_a(t) - R_a * I_a - K_e * omega) / L_a
        d_omega/dt = (K_t * I_a - B * omega - T_L) / J_total
    """
    n_steps = int(round(t_end / dt))
    J = params.J_total
    Ra, La, Ke, Kt, B = params.Ra, params.La, params.Ke, params.Kt, params.B

    def deriv(t_cur: float, ia: float, om: float) -> tuple[float, float]:
        va = voltage_fn(t_cur)
        dia = (va - Ra * ia - Ke * om) / La
        dom = (Kt * ia - B * om - TL) / J
        # Model gesekan statis sederhana saat start jika rotor belum mampu mengatasi TL
        if om == 0.0 and dom < 0.0:
            dom = 0.0
        return dia, dom

    t = 0.0
    ia = ia0
    om = omega0

    # Akumulasi energi dengan integrasi trapesium di tiap langkah dt
    e_in = 0.0
    e_cu = 0.0
    e_viscous = 0.0
    e_load = 0.0

    rows: list[dict[str, float]] = []

    def record(t_val: float, ia_val: float, om_val: float) -> None:
        va_val = voltage_fn(t_val)
        eb_val = Ke * om_val
        rows.append(
            {
                "t": t_val,
                "Va": va_val,
                "Ia": ia_val,
                "omega": om_val,
                "rpm": rad_s_to_rpm(om_val),
                "Eb": eb_val,
                "Te": Kt * ia_val,
                "IaRa": ia_val * Ra,
            }
        )

    record(t, ia, om)

    for step in range(1, n_steps + 1):
        va_prev = voltage_fn(t)
        p_in_prev = va_prev * ia
        p_cu_prev = (ia ** 2) * Ra
        p_vis_prev = B * (om ** 2)
        p_load_prev = TL * om

        k1_ia, k1_om = deriv(t, ia, om)
        k2_ia, k2_om = deriv(t + 0.5 * dt, ia + 0.5 * dt * k1_ia, om + 0.5 * dt * k1_om)
        k3_ia, k3_om = deriv(t + 0.5 * dt, ia + 0.5 * dt * k2_ia, om + 0.5 * dt * k2_om)
        k4_ia, k4_om = deriv(t + dt, ia + dt * k3_ia, om + dt * k3_om)

        ia_next = ia + (dt / 6.0) * (k1_ia + 2.0 * k2_ia + 2.0 * k3_ia + k4_ia)
        om_next = om + (dt / 6.0) * (k1_om + 2.0 * k2_om + 2.0 * k3_om + k4_om)
        if om_next < 0.0:
            om_next = 0.0
        t_next = step * dt

        va_next = voltage_fn(t_next)
        e_in += 0.5 * (p_in_prev + va_next * ia_next) * dt
        e_cu += 0.5 * (p_cu_prev + (ia_next ** 2) * Ra) * dt
        e_viscous += 0.5 * (p_vis_prev + B * (om_next ** 2)) * dt
        e_load += 0.5 * (p_load_prev + TL * om_next) * dt

        t, ia, om = t_next, ia_next, om_next
        if step % sample_stride == 0 or step == n_steps:
            record(t, ia, om)

    e_mag = 0.5 * La * (ia ** 2)
    e_rot = 0.5 * J * (om ** 2)
    e_accounted = e_cu + e_viscous + e_load + e_mag + e_rot
    e_residual = e_in - e_accounted
    rel_residual_pct = (abs(e_residual) / e_in * 100.0) if e_in > 0.0 else 0.0

    return {
        "rows": rows,
        "final": {
            "t": t,
            "Ia": ia,
            "omega": om,
            "rpm": rad_s_to_rpm(om),
            "Eb": Ke * om,
        },
        "energy": {
            "E_in": e_in,
            "E_copper": e_cu,
            "E_viscous": e_viscous,
            "E_load": e_load,
            "E_mag": e_mag,
            "E_rot": e_rot,
            "E_accounted": e_accounted,
            "E_residual": e_residual,
            "rel_residual_pct": rel_residual_pct,
        },
    }


def make_pwm_voltage(Vs: float, duty: float, freq_hz: float) -> Callable[[float], float]:
    """Bangkitkan fungsi tegangan PWM kotak ideal dengan duty cycle 0..1."""
    period = 1.0 / freq_hz
    t_on = duty * period

    def v_pwm(t: float) -> float:
        phase = t % period
        return Vs if phase < t_on else 0.0

    return v_pwm
