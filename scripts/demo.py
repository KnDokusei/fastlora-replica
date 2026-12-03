"""Demostración en vivo: una red del Exp. 2 en FAST-LoRa y dos veces en FLoRa, cambiando solo la semilla del azar.

Uso (desde Proyecto/):  scripts/sim.sh python scripts/demo.py [N_NODOS N_GW REP]   (por defecto 10 3 0, ~10 s)
Muestra la PDR de cada nodo en las tres corridas, cuánto difieren y cuánto tarda cada herramienta. Las semillas son
la de los autores (0) y la 1 de results/semillas/, así que los números son siempre los mismos; los tiempos no.
Deja results/demo/n<N>_gw<G>_r<REP>/demo.csv y demo_tiempos.csv (Presentacion-final/generar_datos.py los lee).
"""
import argparse
import sys
from time import perf_counter

import numpy as np
import pandas as pd

from medir_corrida import RAIZ, indice_global, tiempo_modelo  # también deja listo sys.path para MARLTC

from flora_ctrl import get_metrics, run_flora_sim  # noqa: E402
from model_verification_full import _get_random_network_config  # noqa: E402

SEMILLAS = (0, 1)
coma = lambda x, d=1: f"{x:.{d}f}".replace(".", ",")


def correr_flora(config, carpeta, semilla):
    carpeta.mkdir(parents=True, exist_ok=True)
    ini = carpeta / "config.ini"
    config.to_inifile(ini, simtime_days=5)
    if semilla:
        with open(ini, "a") as f:  # el template no termina en salto de línea
            f.write(f"\nseed-set = {semilla}\n")
    t0 = perf_counter()
    _, sca, _ = run_flora_sim(ini, carpeta, "result")
    return get_metrics(sca)[0], perf_counter() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("n", type=int, nargs="?", default=10)
    ap.add_argument("g", type=int, nargs="?", default=3)
    ap.add_argument("rep", type=int, nargs="?", default=0)
    a = ap.parse_args()
    config = _get_random_network_config(a.n, a.g, seed=indice_global(a.n, a.g, a.rep))
    salida = RAIZ / "results/demo" / f"n{a.n}_gw{a.g}_r{a.rep}"

    print(f"\nRed de {a.n} nodos y {a.g} gateways, una de las 80 del artículo. Cada nodo envía unos 432 paquetes "
          f"en 5 días.\n", flush=True)

    tiempo_modelo(_get_random_network_config(1, 1))  # calentamiento: imports y cachés
    corridas = [tiempo_modelo(config) for _ in range(20)]
    t_modelo = float(np.median([t for t, _ in corridas]))
    pdr_modelo = corridas[0][1].pdr
    print(f"FAST-LoRa: listo en {coma(t_modelo, 2)} ms", flush=True)

    pdr_flora, t_flora = {}, {}
    for k in SEMILLAS:
        print(f"FLoRa, semilla {k}: simulando...", end=" ", flush=True)
        pdr_flora[k], t_flora[k] = correr_flora(config, salida / f"semilla{k}", k)
        print(f"listo en {coma(t_flora[k])} s", flush=True)

    dist = np.linalg.norm(config.pos_end_device[:, None, :] - config.pos_gateway[None, :, :], axis=2).min(axis=1)
    tabla = pd.DataFrame({"nodo": np.arange(1, a.n + 1), "SF": config.initial_sf, "dist": dist,
                          **{f"flora_s{k}": pdr_flora[k] * 100 for k in SEMILLAS}, "modelo": pdr_modelo * 100})
    tabla.to_csv(salida / "demo.csv", index=False, float_format="%.4f")
    pd.DataFrame([{"T_MODELO_MS": t_modelo, **{f"T_FLORA_S{k}_S": t_flora[k] for k in SEMILLAS}}]).to_csv(
        salida / "demo_tiempos.csv", index=False, float_format="%.4f")

    # El nodo en que más cambia FLoRa de una semilla a otra va marcado (y en negrita en una terminal)
    mas = (tabla.flora_s0 - tabla.flora_s1).abs().idxmax()
    negrita = ("\033[1m", "\033[0m") if sys.stdout.isatty() else ("", "")
    print("\nPDR de cada nodo (%)\n")
    print(f"{'Nodo':>4}  {'SF':>2}  {'Distancia al':>12}  {'FLoRa':>9}  {'FLoRa':>9}  {'FAST-LoRa':>9}")
    print(f"{'':>4}  {'':>2}  {'gateway (m)':>12}  {'semilla 0':>9}  {'semilla 1':>9}  {'':>9}")
    for i, f in enumerate(tabla.itertuples()):
        fila = (f"{f.nodo:>4}  {f.SF:>2}  {f.dist:>12.0f}  {coma(f.flora_s0):>9}  {coma(f.flora_s1):>9}  "
                f"{coma(f.modelo):>9}")
        print(f"{negrita[0]}{fila}   <- el que más cambia en FLoRa{negrita[1]}" if i == mas else fila)

    dif = lambda x, y: coma((tabla[x] - tabla[y]).abs().mean())
    print("\nDiferencia media por nodo (puntos de PDR)")
    print(f"  FLoRa contra FLoRa, otra semilla:  {dif('flora_s0', 'flora_s1')}")
    print(f"  FAST-LoRa contra FLoRa, semilla 0: {dif('modelo', 'flora_s0')}")
    print(f"  FAST-LoRa contra FLoRa, semilla 1: {dif('modelo', 'flora_s1')}")
    veces = np.mean(list(t_flora.values())) / (t_modelo / 1000)
    print(f"\nFAST-LoRa fue {veces:,.0f} veces más rápido que una simulación de FLoRa.\n".replace(",", "."))


if __name__ == "__main__":
    main()
