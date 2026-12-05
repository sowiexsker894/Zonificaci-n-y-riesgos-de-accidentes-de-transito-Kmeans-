"""Evaluación experimental (TB2): respuestas a la pregunta de impacto social y validación temporal.

Pregunta: ¿En qué zonas y horas se concentran los siniestros de tránsito fatales en el Perú,
para priorizar el patrullaje preventivo y la ubicación de ambulancias?

Usa SOLO datos reales (data/siniestros_base.csv, 9 105 siniestros ONSV 2021-2025) y los 15 centroides
del modelo (data/kmeans_clusters.json). Cada siniestro se asigna al centroide más cercano.

Validación temporal: se toman las zonas y franjas críticas calculadas con 2021-2023 y se mide
cuánto explican de los fallecidos de 2024-2025 (datos que no se usaron para definirlas).

Salidas: docs/evidencias_tb2/impacto_social.json y .md, y gráficos docs/graficos/tb2_*.png
Uso: python scripts/07_impacto_social.py
"""
import json
import sys
sys.stdout.reconfigure(encoding="utf-8")
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVID = os.path.join(RAIZ, "docs", "evidencias_tb2")
GRAF = os.path.join(RAIZ, "docs", "graficos")
os.makedirs(EVID, exist_ok=True)

# Paleta (validada con el validador de dataviz: CVD ΔE 26.6, visión normal ΔE 35.2)
AZUL, NARANJA = "#257de0", "#f47230"
AZUL_OSC, AZUL_CLARO = "#1b64be", "#9dc8f7"
TXT, TXT2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#bbbbbb", "axes.labelcolor": TXT2,
                     "xtick.color": TXT2, "ytick.color": TXT2, "axes.spines.top": False, "axes.spines.right": False})
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

# ------------------------------------------------------------------ datos
base = pd.read_csv(os.path.join(RAIZ, "data", "siniestros_base.csv"))
zonas = json.load(open(os.path.join(RAIZ, "data", "kmeans_clusters.json"), encoding="utf-8"))
base["fecha"] = pd.to_datetime(base["fecha"], errors="coerce")
base["h"] = pd.to_numeric(base["hora"].astype(str).str.slice(0, 2), errors="coerce")
base = base.dropna(subset=["fecha", "h", "latitud", "longitud"]).copy()
base["h"] = base["h"].astype(int)
base["anio"] = base["fecha"].dt.year
base["dia"] = base["fecha"].dt.dayofweek

# asignación al centroide más cercano (proyección equirectangular en km, como la API)
LAT0 = math.radians(-9.2)
def km(lat, lon):
    return np.c_[np.radians(lon) * 6371 * math.cos(LAT0), np.radians(lat) * 6371]
P = km(base["latitud"].values, base["longitud"].values)
C = km(np.array([z["lat"] for z in zonas]), np.array([z["lon"] for z in zonas]))
d = ((P[:, None, :] - C[None, :, :]) ** 2).sum(-1)
base["rk"] = np.array([z["ranking"] for z in zonas])[d.argmin(1)]
base["dist_km"] = np.sqrt(d.min(1))
nombre = {z["ranking"]: z["distrito"].title() + f" ({z['departamento'].title()})" for z in zonas}

N, F = len(base), int(base["fallecidos"].sum())

def franja_pico(h_counts):
    """Inicio de la ventana circular de 3 h con más casos."""
    v = np.bincount(h_counts, minlength=24)
    s = [v[i] + v[(i + 1) % 24] + v[(i + 2) % 24] for i in range(24)]
    i = int(np.argmax(s))
    return i, s[i] / max(1, v.sum())

def etq(i):
    return f"{i:02d}:00-{(i + 2) % 24:02d}:59"

# ------------------------------------------------------------------ P1: ¿dónde?
pz = base.groupby("rk").agg(siniestros=("codigo", "size"), fallecidos=("fallecidos", "sum")).sort_values("fallecidos", ascending=False)
pz["pct"] = 100 * pz["fallecidos"] / F
pz["pct_acum"] = pz["pct"].cumsum()
zonas_50 = int((pz["pct_acum"] < 50).sum() + 1)
zonas_80 = int((pz["pct_acum"] < 80).sum() + 1)

# ------------------------------------------------------------------ P2: ¿cuándo?
ini_nac, pct_nac = franja_pico(base["h"].values)
noche = base["h"].isin([18, 19, 20, 21, 22, 23, 0, 1, 2, 3, 4, 5])
fall_noche = 100 * base.loc[noche, "fallecidos"].sum() / F
por_dia = base.groupby("dia")["fallecidos"].sum().reindex(range(7), fill_value=0)
finde = 100 * por_dia[[4, 5, 6]].sum() / F  # viernes a domingo

franjas = {}
for rk, g in base.groupby("rk"):
    i, p = franja_pico(g["h"].values)
    clase = g["clase"].mode().iat[0] if len(g) else ""
    franjas[int(rk)] = {"franja": etq(i), "ini": i, "pct_en_franja": round(100 * p, 1), "clase": clase}

# ------------------------------------------------------------------ validación temporal
ent = base[base["anio"] <= 2023]
pru = base[base["anio"] >= 2024]
Fe, Fp = ent["fallecidos"].sum(), pru["fallecidos"].sum()
pe = (ent.groupby("rk")["fallecidos"].sum() / Fe * 100).reindex(range(1, 16), fill_value=0)
pp = (pru.groupby("rk")["fallecidos"].sum() / Fp * 100).reindex(range(1, 16), fill_value=0)
top5_ent = list(pe.sort_values(ascending=False).index[:5])
top5_pru = list(pp.sort_values(ascending=False).index[:5])
cobertura_top5 = float(pp[top5_ent].sum())
spearman = float(pd.Series(pe).rank().corr(pd.Series(pp).rank()))
# franja crítica de cada zona aprendida en 2021-2023 → ¿qué % de los fallecidos 2024-2025 cae en ella?
aciertos = 0
for rk, g in pru.groupby("rk"):
    ge = ent[ent["rk"] == rk]
    if len(ge) == 0:
        continue
    i, _ = franja_pico(ge["h"].values)
    horas = {i, (i + 1) % 24, (i + 2) % 24}
    aciertos += g.loc[g["h"].isin(horas), "fallecidos"].sum()
pct_franja_val = 100 * aciertos / Fp
lift = pct_franja_val / (100 * 3 / 24)

res = {
    "pregunta": "¿En qué zonas y horas se concentran los siniestros de tránsito fatales en el Perú?",
    "datos": {"siniestros_reales": int(N), "fallecidos": F, "periodo": f"{base['fecha'].min():%Y-%m-%d} a {base['fecha'].max():%Y-%m-%d}",
              "distancia_mediana_al_centroide_km": round(float(base["dist_km"].median()), 1)},
    "P1_donde": {"zonas_para_50pct_fallecidos": zonas_50, "zonas_para_80pct_fallecidos": zonas_80,
                 "pct_fallecidos_top5": round(float(pz["pct"].iloc[:5].sum()), 1),
                 "ranking": [{"ranking_modelo": int(rk), "zona": nombre[rk], "siniestros": int(r.siniestros), "fallecidos": int(r.fallecidos),
                              "pct": round(float(r.pct), 1), "pct_acum": round(float(r.pct_acum), 1), **franjas[int(rk)]} for rk, r in pz.iterrows()]},
    "P2_cuando": {"franja_nacional": etq(ini_nac), "pct_siniestros_franja_nacional": round(100 * pct_nac, 1),
                  "pct_fallecidos_18_a_06h": round(float(fall_noche), 1), "pct_fallecidos_vie_a_dom": round(float(finde), 1),
                  "fallecidos_por_dia": {DIAS[i]: int(v) for i, v in por_dia.items()}},
    "validacion_temporal": {"entrenamiento": "2021-2023", "prueba": "2024-2025", "fallecidos_prueba": int(Fp),
                            "top5_entrenamiento": [nombre[r] for r in top5_ent], "top5_prueba": [nombre[r] for r in top5_pru],
                            "coincidencias_top5": len(set(top5_ent) & set(top5_pru)),
                            "pct_fallecidos_prueba_en_top5_entrenamiento": round(cobertura_top5, 1),
                            "spearman_ranking_zonas": round(spearman, 3),
                            "pct_fallecidos_prueba_en_franja_critica_aprendida": round(float(pct_franja_val), 1),
                            "azar_3h_de_24h": 12.5, "lift_franja": round(float(lift), 2)},
}
json.dump(res, open(os.path.join(EVID, "impacto_social.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# ------------------------------------------------------------------ gráficos
def guardar(fig, n):
    fig.savefig(os.path.join(GRAF, n), dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)

# G1: % de fallecidos por zona (Pareto en barras horizontales; top 5 resaltado)
fig, ax = plt.subplots(figsize=(8, 4.8))
y = np.arange(len(pz))[::-1]
cols = [AZUL_OSC if i < 5 else AZUL_CLARO for i in range(len(pz))]
ax.barh(y, pz["pct"], color=cols, height=0.72, edgecolor="white", linewidth=1)
for yi, (rk, r) in zip(y, pz.iterrows()):
    ax.text(r.pct + 0.3, yi, f"{r.pct:.1f} %  (acum. {r.pct_acum:.0f} %)", va="center", fontsize=8, color=TXT)
ax.set_yticks(y, [nombre[rk] for rk in pz.index], fontsize=8)
ax.set_xlabel("% de los fallecidos reales 2021-2025")
ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
ax.set_xlim(0, pz["pct"].max() * 1.45)
ax.set_title(f"5 de 15 zonas concentran el {pz['pct'].iloc[:5].sum():.1f} % de los fallecidos", loc="left", fontsize=11, color=TXT, fontweight="bold")
guardar(fig, "tb2_pareto_zonas.png")

# G2: siniestros por hora (franja nacional resaltada)
v = np.bincount(base["h"], minlength=24)
pico = {ini_nac, (ini_nac + 1) % 24, (ini_nac + 2) % 24}
fig, ax = plt.subplots(figsize=(8, 3.4))
ax.bar(range(24), v, color=[AZUL_OSC if h in pico else AZUL_CLARO for h in range(24)], width=0.8, edgecolor="white")
ax.set_xticks(range(0, 24, 2), [f"{h:02d}h" for h in range(0, 24, 2)])
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
ax.set_ylabel("siniestros fatales")
ax.annotate(f"{etq(ini_nac)}: {100 * pct_nac:.1f} % de los siniestros", xy=(ini_nac + 1, v[list(pico)].max()), xytext=(ini_nac - 9, v.max() * 0.98),
            fontsize=9, color=TXT, arrowprops=dict(arrowstyle="->", color=TXT2))
ax.set_title("Siniestros fatales por hora del día (datos reales)", loc="left", fontsize=11, color=TXT, fontweight="bold")
guardar(fig, "tb2_horas_nacional.png")

# G3: mapa de calor zona × hora (top 10 zonas, % dentro de cada zona)
top10 = list(pz.index[:10])
M = np.array([np.bincount(base.loc[base["rk"] == rk, "h"], minlength=24) for rk in top10], dtype=float)
M = 100 * M / M.sum(1, keepdims=True)
fig, ax = plt.subplots(figsize=(9, 4.2))
from matplotlib.colors import LinearSegmentedColormap
cmap = LinearSegmentedColormap.from_list("azul", ["#f4f9ff", "#9dc8f7", "#338ced", "#1757ac", "#0e3d7e"])
im = ax.imshow(M, aspect="auto", cmap=cmap)
ax.set_xticks(range(0, 24, 2), [f"{h:02d}h" for h in range(0, 24, 2)])
ax.set_yticks(range(len(top10)), [f"{i + 1}. {nombre[rk]}" for i, rk in enumerate(top10)], fontsize=8)
for i, rk in enumerate(top10):
    s = franjas[int(rk)]["ini"]
    ax.add_patch(plt.Rectangle((s - 0.5, i - 0.5), 3, 1, fill=False, ec=NARANJA, lw=1.6))
ax.spines[:].set_visible(False)
cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01); cb.set_label("% de siniestros de la zona", color=TXT2); cb.outline.set_visible(False)
ax.set_title("¿A qué hora es más peligrosa cada zona? (recuadro = franja crítica de 3 h)", loc="left", fontsize=11, color=TXT, fontweight="bold")
guardar(fig, "tb2_heatmap_zona_hora.png")

# G4: validación temporal (% de fallecidos por zona, 2021-2023 vs 2024-2025)
orden = list(pe.sort_values(ascending=False).index)
x = np.arange(len(orden)); w = 0.38
fig, ax = plt.subplots(figsize=(9, 3.9))
ax.bar(x - w / 2 - 0.01, pe[orden], w, color=AZUL, label="2021-2023 (definen las zonas críticas)")
ax.bar(x + w / 2 + 0.01, pp[orden], w, color=NARANJA, label="2024-2025 (datos de prueba)")
for xi, rk in zip(x[:5], orden[:5]):
    ax.text(xi - w / 2, pe[rk] + 0.4, f"{pe[rk]:.0f}", ha="center", fontsize=7, color=TXT)
    ax.text(xi + w / 2, pp[rk] + 0.4, f"{pp[rk]:.0f}", ha="center", fontsize=7, color=TXT)
ax.set_xticks(x, [nombre[r].split(" (")[0] for r in orden], rotation=45, ha="right", fontsize=8)
ax.set_ylabel("% de fallecidos del periodo")
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
ax.legend(frameon=False, loc="upper right")
ax.set_title(f"Validación temporal: las 5 zonas críticas de 2021-2023 explican el {cobertura_top5:.1f} % de los fallecidos de 2024-2025",
             loc="left", fontsize=10, color=TXT, fontweight="bold")
guardar(fig, "tb2_validacion_temporal.png")

# G5: fallecidos por día de la semana
fig, ax = plt.subplots(figsize=(7, 3))
ax.bar(range(7), por_dia.values, color=[AZUL_OSC if i >= 4 else AZUL_CLARO for i in range(7)], width=0.7, edgecolor="white")
for i, vv in enumerate(por_dia.values):
    ax.text(i, vv + 15, f"{vv:,}".replace(",", " "), ha="center", fontsize=8, color=TXT)
ax.set_xticks(range(7), DIAS)
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
ax.set_title(f"Fallecidos por día: viernes a domingo concentran el {finde:.1f} %", loc="left", fontsize=11, color=TXT, fontweight="bold")
guardar(fig, "tb2_dia_semana.png")

# ------------------------------------------------------------------ resumen en markdown
vt = res["validacion_temporal"]
md = [f"# Evaluación experimental — impacto social\n", f"**Pregunta:** {res['pregunta']}\n",
      f"Datos: {N:,} siniestros reales, {F:,} fallecidos ({res['datos']['periodo']}).\n",
      "## P1. ¿Dónde se concentran?\n",
      f"- {zonas_50} zonas concentran el 50 % de los fallecidos y {zonas_80} zonas el 80 %.",
      f"- Las 5 zonas principales concentran el {res['P1_donde']['pct_fallecidos_top5']} %.\n",
      "| # | Zona | Fallecidos | % | % acum. | Franja crítica | Tipo principal |", "|---|---|---:|---:|---:|---|---|"]
for i, z in enumerate(res["P1_donde"]["ranking"], 1):
    md.append(f"| {i} | {z['zona']} | {z['fallecidos']:,} | {z['pct']} | {z['pct_acum']} | {z['franja']} | {z['clase'].lower()} |")
md += ["\n## P2. ¿Cuándo ocurren?\n", f"- Franja nacional más crítica: **{etq(ini_nac)}** ({100 * pct_nac:.1f} % de los siniestros).",
       f"- Entre las 18:00 y las 05:59 ocurre el {fall_noche:.1f} % de los fallecidos.",
       f"- De viernes a domingo: {finde:.1f} % de los fallecidos (3 de 7 días = 42.9 % si fuera uniforme).\n",
       "## Validación temporal (2021-2023 → 2024-2025)\n",
       f"- Coinciden {vt['coincidencias_top5']} de las 5 zonas más críticas entre ambos periodos.",
       f"- Las 5 zonas críticas aprendidas en 2021-2023 explican el **{vt['pct_fallecidos_prueba_en_top5_entrenamiento']} %** de los fallecidos de 2024-2025.",
       f"- Correlación de Spearman del ranking de zonas: **{vt['spearman_ranking_zonas']}**.",
       f"- El {vt['pct_fallecidos_prueba_en_franja_critica_aprendida']} % de los fallecidos de 2024-2025 ocurrió en la franja crítica (3 h) aprendida para su zona, "
       f"frente al 12.5 % esperado al azar (lift ×{vt['lift_franja']})."]
open(os.path.join(EVID, "impacto_social.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
print("\n".join(md))
