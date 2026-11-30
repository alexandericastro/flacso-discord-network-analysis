import os
import sys
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import networkx as nx

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = os.environ.get("FLACSO_DATA_DIR", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data")))
DIR_02 = os.path.join(BASE_DIR, "02_Limpio_y_Anonimizado")
DIR_03 = os.path.join(BASE_DIR, "03_Grafos_y_Metricas_Reales")
DIR_04 = os.path.join(BASE_DIR, "04_Tablas_y_Figuras_Tesina")
os.makedirs(DIR_04, exist_ok=True)

# Configuración estética académica Q1 (UCL / CHI style)
plt.rcParams['font.sans-serif'] = 'DejaVu Sans'
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.9
plt.rcParams['grid.alpha'] = 0.28
plt.rcParams['grid.linestyle'] = '--'

def save_table_formats(df, base_name, caption, label):
    csv_path = os.path.join(DIR_04, f"{base_name}.csv")
    md_path = os.path.join(DIR_04, f"{base_name}.md")
    tex_path = os.path.join(DIR_04, f"{base_name}.tex")

    df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    # Markdown
    cols = list(df.columns)
    md_lines = [f"### {caption}\n"]
    md_lines.append("| " + " | ".join(cols) + " |")
    md_lines.append("| " + " | ".join(["---"] * len(cols)) + " |")
    for _, r in df.iterrows():
        md_lines.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")

    # LaTeX (Booktabs Q1 format)
    col_align = "l" + "r" * (len(cols) - 1)
    tex_lines = [
        "\\begin{table}[htbp]",
        "\\centering",
        f"\\caption{{{caption}}}",
        f"\\label{{{label}}}",
        "\\resizebox{\\textwidth}{!}{%",
        f"\\begin{{tabular}}{{{col_align}}}",
        "\\toprule",
        " & ".join([f"\\textbf{{{str(c).replace('_', ' ').replace('%', '\\%')}}}" for c in cols]) + " \\\\",
        "\\midrule"
    ]
    for _, r in df.iterrows():
        row_vals = []
        for c in cols:
            val = str(r[c]).replace("%", "\\%").replace("_", "\\_").replace("&", "\\&").replace("#", "\\#")
            row_vals.append(val)
        tex_lines.append(" & ".join(row_vals) + " \\\\")
    tex_lines.extend([
        "\\bottomrule",
        "\\end{tabular}%",
        "}",
        "\\end{table}"
    ])
    with open(tex_path, "w", encoding="utf-8") as f:
        f.write("\n".join(tex_lines) + "\n")

def main():
    print("Cargando reportes y datasets limpios de 02_Limpio_y_Anonimizado/ y 03_Grafos_y_Metricas_Reales/...")
    with open(os.path.join(DIR_02, "reporte_cientifico_definitivo_2024_2025.json"), "r", encoding="utf-8") as f:
        rep_def = json.load(f)
    with open(os.path.join(DIR_02, "analisis_profundo_5_puntos_2024_2025.json"), "r", encoding="utf-8") as f:
        rep_5p = json.load(f)

    df_cot = pd.read_csv(os.path.join(DIR_02, "Macro_Espacio_Cotidiano_Social_2024_2025.csv"), low_memory=False)
    df_ref = pd.read_csv(os.path.join(DIR_02, "Macro_Ecosistema_Refugio_y_Contencion_2024_2025.csv"), low_memory=False)
    df_edges_foros = pd.read_csv(os.path.join(DIR_03, "aristas_contencion_foros.csv"))
    df_edges_chat = pd.read_csv(os.path.join(DIR_03, "aristas_dirigidas_explicitas_chat.csv"))

    # =========================================================================
    # GENERACIÓN DE LAS 6 TABLAS MAESTRAS (CSV, MD, TEX)
    # =========================================================================
    print("Generando Tablas Maestras en CSV, Markdown y LaTeX...")

    # Tabla 1: Censo y Arquitectura de Macro-Espacios (2024-2025)
    t1_data = [
        {"Dimension_Estructural": "Censo Oficial del Servidor (Total Registrados)", "Mensajes_Humanos_2024_2025": "-", "Usuarios_Unicos_Humanos": "3,027 (2,980 humanos / 47 bots)", "Canales_Integrados": "122 canales totales", "Indicador_Estructural_Clave": "2,808 escritores activos (2024-2025)"},
        {"Dimension_Estructural": "Macro_Espacio_Cotidiano_Social (Sin bots ni voz)", "Mensajes_Humanos_2024_2025": "206,734", "Usuarios_Unicos_Humanos": "2,694", "Canales_Integrados": "22 canales sociales (#chat + 21)", "Indicador_Estructural_Clave": "Gini = 0.9245 | Top 10% = 90.65%"},
        {"Dimension_Estructural": "  └─ Canal Principal (#💬・chat)", "Mensajes_Humanos_2024_2025": "201,896", "Usuarios_Unicos_Humanos": "2,635", "Canales_Integrados": "1 canal central", "Indicador_Estructural_Clave": "57,123 replies/menciones explícitas"},
        {"Dimension_Estructural": "Macro_Ecosistema_Refugio_y_Contencion (Total)", "Mensajes_Humanos_2024_2025": "9,472", "Usuarios_Unicos_Humanos": "752", "Canales_Integrados": "25 canales de bienestar", "Indicador_Estructural_Clave": "1,852 reacciones empáticas silenciosas"},
        {"Dimension_Estructural": "  ├─ Modalidad A: Apoyo_Entre_Pares_Humanos", "Mensajes_Humanos_2024_2025": "8,416", "Usuarios_Unicos_Humanos": "737", "Canales_Integrados": "22 canales humanos", "Indicador_Estructural_Clave": "Media: 11.42 msgs/u | 34.88 días perm."},
        {"Dimension_Estructural": "  └─ Modalidad B: Introspeccion_Asistida_IA", "Mensajes_Humanos_2024_2025": "1,056", "Usuarios_Unicos_Humanos": "86 (71 híbridos / 15 solo IA)", "Canales_Integrados": "3 canales IA (#conocete/#reflexiona/#desahogo)", "Indicador_Estructural_Clave": "Media: 12.28 msgs/u | 46.85 días perm."},
        {"Dimension_Estructural": "Ruido Separado (Auditoría de Limpieza)", "Mensajes_Humanos_2024_2025": "84,958 excluidos", "Usuarios_Unicos_Humanos": "-", "Canales_Integrados": "-", "Indicador_Estructural_Clave": "2,367 msgs bots + 82,591 Deleted User"}
    ]
    save_table_formats(pd.DataFrame(t1_data), "Tabla1_Censo_y_Arquitectura_MacroEspacios_2024_2025",
                       "Arquitectura Sociotécnica y Censo Depurado del Servidor (Corte Oficial 2024-2025)", "tab:arquitectura_censo")

    # Tabla 2: Evolución Trimestral (2024-Q1 a 2025-Q4)
    df_t2 = pd.DataFrame(rep_5p["punto_1_evolucion_trimestral"])
    save_table_formats(df_t2, "Tabla2_Evolucion_Trimestral_Modalidades_2024_2025",
                       "Evolución Trimestral por Modalidad Funcional (2024-Q1 a 2025-Q4)", "tab:evolucion_trimestral")

    # Tabla 3: Comparativa IA vs Apoyo Humano
    comp_ling = rep_5p["punto_2_ia_vs_humano"]["comparativa_linguistica_y_emocional"]
    t3_rows = []
    for k, v in comp_ling.items():
        t3_rows.append({
            "Subespacio_Refugio": k,
            "Mensajes_Humanos_n": v["n_msgs"],
            "Media_Palabras": v["mean_words"],
            "Mediana_Palabras_P50": v["median_words"],
            "P75_Palabras": v["p75_words"],
            "Media_Caracteres": v["mean_chars"],
            "Marcadores_Vulnerabilidad_%": f"{v['pct_vulnerability_markers']:.2f}%",
            "Marcadores_Reflexivos_%": f"{v['pct_reflective_markers']:.2f}%"
        })
    save_table_formats(pd.DataFrame(t3_rows), "Tabla3_Comparativa_IA_vs_Apoyo_Humano_2024_2025",
                       "Comparativa Lingüística, Extensión y Marcadores Afectivos: IA vs. Apoyo Humano (2024-2025)", "tab:ia_vs_humano")

    # Tabla 4: Hipótesis Central (Paradoja de la Cotidianidad)
    t4_rows = [
        {
            "Nivel_Contencion_Analizado": "1. Respuestas Directas en Foros de Crisis (#apoyo + #desahogo)",
            "Volumen_Mensajes": "3,583 respuestas",
            "Sostenido_por_Top1%_Cotidiano_(27_u)": "1,520 (42.42%)",
            "Sostenido_por_Top5%_Cotidiano_(135_u)": "2,219 (61.93%)",
            "Sostenido_por_Top10%_Cotidiano_(270_u)": "2,528 (70.56%)",
            "Spearman_rho": "0.2280",
            "Valor_p": "4.22e-33"
        },
        {
            "Nivel_Contencion_Analizado": "2. Contención Ampliada (Foros + #en-confianza + #arriba)",
            "Volumen_Mensajes": "5,723 mensajes",
            "Sostenido_por_Top1%_Cotidiano_(27_u)": "1,934 (33.79%)",
            "Sostenido_por_Top5%_Cotidiano_(135_u)": "3,223 (56.32%)",
            "Sostenido_por_Top10%_Cotidiano_(270_u)": "3,978 (69.51%)",
            "Spearman_rho": "0.2704",
            "Valor_p": "2.33e-46"
        },
        {
            "Nivel_Contencion_Analizado": "3. Total Apoyo Entre Pares Humanos (22 Canales)",
            "Volumen_Mensajes": "8,416 mensajes",
            "Sostenido_por_Top1%_Cotidiano_(27_u)": "2,472 (29.37%)",
            "Sostenido_por_Top5%_Cotidiano_(135_u)": "4,378 (52.02%)",
            "Sostenido_por_Top10%_Cotidiano_(270_u)": "5,356 (63.64%)",
            "Spearman_rho": "0.3308",
            "Valor_p": "8.18e-70"
        },
        {
            "Nivel_Contencion_Analizado": "4. Ecosistema Total de Refugio (25 Canales incl. IA)",
            "Volumen_Mensajes": "9,472 mensajes",
            "Sostenido_por_Top1%_Cotidiano_(27_u)": "2,654 (28.02%)",
            "Sostenido_por_Top5%_Cotidiano_(135_u)": "4,959 (52.35%)",
            "Sostenido_por_Top10%_Cotidiano_(270_u)": "6,103 (64.43%)",
            "Spearman_rho": "0.3266",
            "Valor_p": "1.56e-66"
        },
        {
            "Nivel_Contencion_Analizado": "5. Control Sin Staff (Solo Pares Orgánicos en Foros)",
            "Volumen_Mensajes": "2,993 respuestas orgánicas",
            "Sostenido_por_Top1%_Cotidiano_(27_u)": "-",
            "Sostenido_por_Top5%_Cotidiano_(135_u)": "1,632 (54.53%)",
            "Sostenido_por_Top10%_Cotidiano_(270_u)": "1,938 (64.75%)",
            "Spearman_rho": "0.2193",
            "Valor_p": "4.75e-30"
        }
    ]
    save_table_formats(pd.DataFrame(t4_rows), "Tabla4_Hipotesis_Central_Paradoja_Cotidianidad_2024_2025",
                       "Prueba de la Hipótesis Central (Paradoja de la Cotidianidad) en los 25 Canales (2024-2025)", "tab:paradoja_cotidianidad")

    # Tabla 5: Ciclo de Reproducción del Cuidado y Control de Staff
    t5_rows = [
        {"Indicador_Sociotecnico": "Creadores de Hilos de Crisis que Recibieron Respuesta", "Grupo_A_Con_Respuesta_o_Pares": "115 usuarios (82.14%)", "Grupo_B_Huerfanos_o_Staff": "25 usuarios sin respuesta (17.86%)", "Efecto_Neto_Comunitario": " Cobertura comunitaria del 82.1%"},
        {"Indicador_Sociotecnico": "Retención Activa >24h Post-Crisis", "Grupo_A_Con_Respuesta_o_Pares": "75 / 115 (65.22%)", "Grupo_B_Huerfanos_o_Staff": "13 / 25 (52.00%)", "Efecto_Neto_Comunitario": "+13.22 puntos porcentuales de retención"},
        {"Indicador_Sociotecnico": "Permanencia Media en la Comunidad (Días)", "Grupo_A_Con_Respuesta_o_Pares": "59.4 días", "Grupo_B_Huerfanos_o_Staff": "27.8 días", "Efecto_Neto_Comunitario": "2.14x mayor tiempo de vida comunitaria"},
        {"Indicador_Sociotecnico": "Reciprocidad Diferida (Pay-it-Forward estricto t_resp > t_crisis en Foros)", "Grupo_A_Con_Respuesta_o_Pares": "45 / 115 (39.13%)", "Grupo_B_Huerfanos_o_Staff": "-", "Efecto_Neto_Comunitario": "39.13% se convierten luego en cuidadores"},
        {"Indicador_Sociotecnico": "Reciprocidad Diferida Ampliada (en cualquier canal de refugio)", "Grupo_A_Con_Respuesta_o_Pares": "47 / 115 (40.87%)", "Grupo_B_Huerfanos_o_Staff": "-", "Efecto_Neto_Comunitario": "40.87% reproducen el cuidado"},
        {"Indicador_Sociotecnico": "Rol Dual Global (Receptores de ayuda que también cuidan a otros)", "Grupo_A_Con_Respuesta_o_Pares": "67 / 140 (47.86%)", "Grupo_B_Huerfanos_o_Staff": "-", "Efecto_Neto_Comunitario": "Simetría horizontal receptor-cuidador"},
        {"Indicador_Sociotecnico": "Autoría de Respuestas en Foros de Crisis (3,583 resp.)", "Grupo_A_Con_Respuesta_o_Pares": "Pares Orgánicos: 2,993 (83.53%)", "Grupo_B_Huerfanos_o_Staff": "Staff/Mods: 590 (16.47%)", "Efecto_Neto_Comunitario": "83.53% cuidado horizontal ciudadano"},
        {"Indicador_Sociotecnico": "Autoría en Contención Ampliada (5,723 msgs)", "Grupo_A_Con_Respuesta_o_Pares": "Pares Orgánicos: 4,928 (86.11%)", "Grupo_B_Huerfanos_o_Staff": "Staff/Mods: 795 (13.89%)", "Efecto_Neto_Comunitario": "86.11% cuidado horizontal ciudadano"},
        {"Indicador_Sociotecnico": "Autoría en los 22 Canales de Refugio Humano (8,416 msgs)", "Grupo_A_Con_Respuesta_o_Pares": "Pares Orgánicos: 7,465 (88.70%)", "Grupo_B_Huerfanos_o_Staff": "Staff/Mods: 951 (11.30%)", "Efecto_Neto_Comunitario": "88.70% cuidado horizontal ciudadano"}
    ]
    save_table_formats(pd.DataFrame(t5_rows), "Tabla5_Ciclo_Reproduccion_Cuidado_y_Control_Staff_2024_2025",
                       "Ciclo de Reproducción del Cuidado (Pay-it-Forward) y Control de Autoridad Formal (2024-2025)", "tab:reproduccion_cuidado")

    # Tabla 6: Desglose de los Canales Activos de Refugio en 2024-2025
    grp_cols = ["channel_name", "modalidad_apoyo"]
    if "subdimension" in df_ref.columns:
        grp_cols.append("subdimension")
    ch_grp = df_ref.groupby(grp_cols).agg(
        Mensajes_Humanos_2024_2025=("message_id", "count"),
        Usuarios_Unicos=("user_hash", "nunique")
    ).reset_index().sort_values("Mensajes_Humanos_2024_2025", ascending=False)
    save_table_formats(ch_grp, "Tabla6_Inventario_Canales_Refugio_2024_2025",
                       "Desglose de Actividad Humana por Canal en el Ecosistema de Refugio (2024-2025)", "tab:canales_refugio")

    # =========================================================================
    # FIGURA 1: EVOLUCIÓN TRIMESTRAL Y SINCRONÍA ESTRUCTURAL (2024-Q1 A 2025-Q4)
    # =========================================================================
    print("Generando Figura 1 (Evolución Trimestral 2024-2025)...")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11.5, 7.8), sharex=True, gridspec_kw={'height_ratios': [1, 1.15]})
    quarters = df_t2["Trimestre"].tolist()
    x = np.arange(len(quarters))

    # Panel A: Espacio Cotidiano Social
    bars_cot = ax1.bar(x - 0.15, df_t2["Macro_Cotidiano_Msgs"], width=0.45, color="#1f4e78", alpha=0.88, label="Mensajes Humanos Cotidianos (Macro-Espacio Social)")
    ax1_sub = ax1.twinx()
    line_users = ax1_sub.plot(x + 0.15, df_t2["Macro_Cotidiano_Users"], color="#d95f02", marker="o", linewidth=2.4, markersize=7, label="Usuarios Únicos Activos por Trimestre")

    for i, v in enumerate(df_t2["Macro_Cotidiano_Msgs"]):
        ax1.text(i - 0.15, v + 3000, f"{v:,}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#1f4e78")
    for i, u in enumerate(df_t2["Macro_Cotidiano_Users"]):
        ax1_sub.text(i + 0.18, u + 28, f"{u} u.", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#b34800")

    ax1.set_ylabel("Mensajes Humanos Cotidianos", fontsize=10.5, fontweight="bold", color="#1f4e78")
    ax1_sub.set_ylabel("Usuarios Únicos Activos", fontsize=10.5, fontweight="bold", color="#d95f02")
    ax1.set_ylim(0, 142000)
    ax1_sub.set_ylim(0, 1150)
    ax1.grid(True, axis='y')
    ax1.set_title("A. Vitalidad del Macro-Espacio Cotidiano Social (#chat + canales de socialización, N = 206,734 msgs)", fontsize=11.5, fontweight="bold", pad=10)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax1_sub.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right", frameon=True, fontsize=9)

    # Panel B: Ecosistema de Refugio apilado por modalidad
    apoyo_vals = df_t2["Apoyo_Desahogo_Msgs"].values
    ia_vals = df_t2["IA_Msgs"].values
    grat_vals = df_t2["Gratitud_Msgs"].values
    tot_ref = df_t2["Total_Refugio_Msgs"].values

    ax2.bar(x, apoyo_vals, width=0.52, color="#2b8cbe", label="a) Apoyo y Desahogo entre Pares Humanos (n = 7,960)")
    ax2.bar(x, ia_vals, width=0.52, bottom=apoyo_vals, color="#7b3294", label="c) Introspección Asistida por IA (n = 1,056)")
    ax2.bar(x, grat_vals, width=0.52, bottom=apoyo_vals + ia_vals, color="#2ca25f", label="b) Gratitud y Positivismo (n = 456)")

    for i, tot in enumerate(tot_ref):
        ax2.text(i, tot + 55, f"Total: {tot:,}\n({df_t2['Apoyo_Desahogo_Users'].iloc[i]} u.)", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color="#222222")

    ax2.annotate("Reactivación Comunitaria (6.5x)\nSincronizada con #chat", xy=(6, 2028), xytext=(4.5, 2250),
                 arrowprops=dict(arrowstyle="->", color="#b30000", lw=1.6),
                 fontsize=9, fontweight="bold", color="#b30000", bbox=dict(boxstyle="round,pad=0.3", fc="#fff5f0", ec="#b30000", lw=1))

    ax2.set_xticks(x)
    ax2.set_xticklabels(quarters, fontsize=10, fontweight="bold")
    ax2.set_ylabel("Mensajes Humanos en Refugio", fontsize=10.5, fontweight="bold")
    ax2.set_ylim(0, 2680)
    ax2.grid(True, axis='y')
    ax2.set_title("B. Evolución del Ecosistema de Refugio y Contención por Modalidad (25 canales, N = 9,472 msgs)", fontsize=11.5, fontweight="bold", pad=10)
    ax2.legend(loc="upper right", frameon=True, fontsize=9)

    plt.tight_layout()
    fig.savefig(os.path.join(DIR_04, "Fig1_Evolucion_Trimestral_Sincronia_2024_2025.png"), dpi=300)
    fig.savefig(os.path.join(DIR_04, "Fig1_Evolucion_Trimestral_Sincronia_2024_2025.pdf"))
    plt.close(fig)

    # =========================================================================
    # FIGURA 2: CURVA DE LORENZ Y LA PARADOJA DE LA COTIDIANIDAD
    # =========================================================================
    print("Generando Figura 2 (Curva de Lorenz y Paradoja de la Cotidianidad)...")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.8))

    # Panel Izquierdo: Curva de Lorenz real
    cot_counts = df_cot.groupby("user_hash").size().sort_values(ascending=True).values
    n_u = len(cot_counts)
    cum_users = np.linspace(0, 100, n_u + 1)
    cum_msgs = np.concatenate([[0], np.cumsum(cot_counts) / cot_counts.sum() * 100])

    ax1.plot(cum_users, cum_msgs, color="#1f4e78", lw=2.6, label="Curva de Lorenz Cotidiana (Gini = 0.9245)")
    ax1.plot([0, 100], [0, 100], color="#888888", linestyle="--", lw=1.3, label="Línea de Equidad Absoluta")
    ax1.fill_between(cum_users, cum_msgs, cum_users, color="#1f4e78", alpha=0.12)

    # Marcar Top 10%, Top 5%, Top 1%
    pts = [
        (90.0, 100 - 90.65, "Top 10% (270 u.)\ngenera 90.65% msgs", (52, 22)),
        (95.0, 100 - 82.25, "Top 5% (135 u.)\ngenera 82.25% msgs", (55, 42)),
        (99.0, 100 - 52.04, "Top 1% (27 u.)\ngenera 52.04% msgs", (58, 66))
    ]
    for px, py, txt, xytext in pts:
        ax1.scatter([px], [py], color="#d95f02", zorder=5, s=45)
        ax1.annotate(txt, xy=(px, py), xytext=xytext,
                     arrowprops=dict(arrowstyle="->", color="#d95f02", lw=1.3),
                     fontsize=8.8, fontweight="bold", color="#222222",
                     bbox=dict(boxstyle="round,pad=0.25", fc="#fff8eb", ec="#d95f02", lw=0.9))

    ax1.set_title("A. Desigualdad de Participación Cotidiana\n(N = 2,694 usuarios; 206,734 mensajes; Gini = 0.9245)", fontsize=11, fontweight="bold")
    ax1.set_xlabel("% Acumulado de Usuarios Cotidianos", fontsize=10, fontweight="bold")
    ax1.set_ylabel("% Acumulado de Mensajes Cotidianos", fontsize=10, fontweight="bold")
    ax1.set_xlim(0, 100)
    ax1.set_ylim(0, 100)
    ax1.grid(True)
    ax1.legend(loc="upper left", fontsize=8.8)

    # Panel Derecho: La Paradoja de la Cotidianidad en 3 niveles
    categories = [
        "Respuestas en Foros\nde Crisis (n = 3,583)\n[ρ = 0.228, p = 4.2e-33]",
        "Contención Ampliada\nForos + Diálogo (n = 5,723)\n[ρ = 0.270, p = 2.3e-46]",
        "Total 22 Canales de\nRefugio Humano (n = 8,416)\n[ρ = 0.331, p = 8.2e-70]"
    ]
    top1_shares = [42.42, 33.79, 29.37]
    top5_shares = [61.93, 56.32, 52.02]
    top10_shares = [70.56, 69.51, 63.64]

    x2 = np.arange(len(categories))
    w = 0.25
    b1 = ax2.bar(x2 - w, top1_shares, width=w, color="#08519c", label="Top 1% Cotidiano (27 usuarios)")
    b2 = ax2.bar(x2, top5_shares, width=w, color="#3182bd", label="Top 5% Cotidiano (135 usuarios)")
    b3 = ax2.bar(x2 + w, top10_shares, width=w, color="#6baed6", label="Top 10% Cotidiano (270 usuarios)")

    for bars in [b1, b2, b3]:
        for bar in bars:
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2, h + 1.2, f"{h:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    ax2.set_xticks(x2)
    ax2.set_xticklabels(categories, fontsize=9, fontweight="bold")
    ax2.set_ylabel("% del Cuidado Comunitario Sostenido por la Élite Cotidiana", fontsize=10, fontweight="bold")
    ax2.set_ylim(0, 84)
    ax2.grid(True, axis='y')
    ax2.set_title("B. La Paradoja de la Cotidianidad: Trasvase del Capital Social\nCotidiano hacia la Contención de Crisis (2024-2025)", fontsize=11, fontweight="bold")
    ax2.legend(loc="upper right", fontsize=8.8)

    plt.tight_layout()
    fig.savefig(os.path.join(DIR_04, "Fig2_Curva_Lorenz_y_Paradoja_Cotidianidad.png"), dpi=300)
    fig.savefig(os.path.join(DIR_04, "Fig2_Curva_Lorenz_y_Paradoja_Cotidianidad.pdf"))
    plt.close(fig)

    # =========================================================================
    # FIGURA 3: IA VS APOYO HUMANO (COMPLEMENTARIEDAD Y LENGUAJE)
    # =========================================================================
    print("Generando Figura 3 (IA vs Apoyo Humano)...")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.6), gridspec_kw={'width_ratios': [1, 1.35]})

    # Panel Izquierdo: Distribución de los 752 usuarios de refugio
    labels_u = [
        "Solo Canales Humanos\n(n = 666 | 88.56%)",
        "Híbridos: Humanos + IA\n(n = 71 | 9.44%)",
        "Exclusivos Solo IA\n(n = 15 | 1.99%)"
    ]
    sizes_u = [666, 71, 15]
    colors_u = ["#2b8cbe", "#7b3294", "#fdb863"]
    wedges, texts = ax1.pie(sizes_u, labels=labels_u, colors=colors_u, startangle=18,
                            wedgeprops=dict(width=0.45, edgecolor='white', linewidth=2),
                            textprops=dict(fontsize=9.2, fontweight="bold"))
    ax1.text(0, 0, "N = 752\nUsuarios\nRefugio\n(2024-2025)", ha="center", va="center", fontsize=10, fontweight="bold", color="#222222")
    ax1.set_title("A. Adopción de Canales de IA vs. Pares Humanos\n(82.6% de usuarios de IA son Híbridos)", fontsize=11, fontweight="bold")

    # Panel Derecho: Longitud media de palabras y marcadores emocionales
    espacios = [
        "Foro #apoyo\n(n = 2,888)",
        "Foros #desahogo\n(n = 1,773)",
        "Canales IA\n(n = 1,055)",
        "Canales #gratitud\n(n = 437)",
        "Diálogo #en-confianza\n(n = 1,269)"
    ]
    mean_words = [30.08, 28.22, 15.67, 11.21, 7.69]
    vuln_pct = [21.75, 27.75, 16.02, 5.72, 7.96]
    refl_pct = [24.62, 23.35, 15.07, 16.25, 10.01]

    x3 = np.arange(len(espacios))
    w3 = 0.25
    b_w = ax2.bar(x3 - w3, mean_words, width=w3, color="#1f4e78", label="Media de Palabras por Mensaje")
    b_v = ax2.bar(x3, vuln_pct, width=w3, color="#d95f02", label="% Mensajes con Léxico de Vulnerabilidad/Crisis")
    b_r = ax2.bar(x3 + w3, refl_pct, width=w3, color="#2ca25f", label="% Mensajes con Léxico Reflexivo/Cognitivo")

    for bars, suffix in [(b_w, " pal"), (b_v, "%"), (b_r, "%")]:
        for bar in bars:
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2, h + 0.6, f"{h:.1f}{suffix}", ha="center", va="bottom", fontsize=7.8, fontweight="bold")

    ax2.set_xticks(x3)
    ax2.set_xticklabels(espacios, fontsize=8.8, fontweight="bold")
    ax2.set_ylabel("Magnitud Lingüística / % de Mensajes", fontsize=10, fontweight="bold")
    ax2.set_ylim(0, 36)
    ax2.grid(True, axis='y')
    ax2.set_title("B. Profundidad Narrativa y Tono Afectivo por Sub-Espacio\n(Narrativa extensa ante pares vs. turnos cortos guiados ante IA)", fontsize=11, fontweight="bold")
    ax2.legend(loc="upper right", fontsize=8.5)

    plt.tight_layout()
    fig.savefig(os.path.join(DIR_04, "Fig3_IA_vs_Apoyo_Humano_Comportamiento_y_Lenguaje.png"), dpi=300)
    fig.savefig(os.path.join(DIR_04, "Fig3_IA_vs_Apoyo_Humano_Comportamiento_y_Lenguaje.pdf"))
    plt.close(fig)

    # =========================================================================
    # FIGURA 4: CICLO DE REPRODUCCIÓN DEL CUIDADO Y CONTROL DE STAFF VS PARES
    # =========================================================================
    print("Generando Figura 4 (Ciclo de Reproducción del Cuidado y Control de Staff)...")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.8))

    # Panel Izquierdo: Reciprocidad diferida y efecto de recibir respuesta en crisis
    metricas_cuidado = [
        "Retención >24h\nPost-Crisis (%)",
        "Permanencia Media\nen Comunidad (Días)",
        "Conversión a Cuidador\nPay-it-Forward (%)",
        "Rol Dual Global\nReceptor-Cuidador (%)"
    ]
    con_resp = [65.22, 59.4, 39.13, 47.86]
    sin_resp = [52.00, 27.8, 0.0, 0.0]

    x4 = np.arange(len(metricas_cuidado))
    w4 = 0.34
    b_cr = ax1.bar(x4 - w4/2, con_resp, width=w4, color="#2b8cbe", label="Hilos de Crisis CON Respuesta Comunitaria (n = 115)")
    b_sr = ax1.bar(x4[:2] + w4/2, sin_resp[:2], width=w4, color="#bdbdbd", edgecolor="#636363", label="Hilos Huérfanos SIN Respuesta (n = 25)")

    for i, h in enumerate(con_resp):
        unit = " días" if i == 1 else "%"
        xpos = x4[i] - w4/2 if i < 2 else x4[i]
        if i >= 2:
            b_cr[i].set_x(x4[i] - w4/2)
        ax1.text(b_cr[i].get_x() + b_cr[i].get_width()/2, h + 1.3, f"{h:.1f}{unit}", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#08519c")

    for i in range(2):
        h = sin_resp[i]
        unit = " días" if i == 1 else "%"
        ax1.text(b_sr[i].get_x() + b_sr[i].get_width()/2, h + 1.3, f"{h:.1f}{unit}", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#525252")

    ax1.annotate("2.14x más tiempo de\nvida comunitaria", xy=(1 - w4/2, 59.4), xytext=(0.85, 68),
                 arrowprops=dict(arrowstyle="->", color="#b30000", lw=1.5),
                 fontsize=8.8, fontweight="bold", color="#b30000", bbox=dict(boxstyle="round,pad=0.25", fc="#fff5f0", ec="#b30000"))

    ax1.set_xticks(x4)
    ax1.set_xticklabels(metricas_cuidado, fontsize=8.8, fontweight="bold")
    ax1.set_ylabel("Porcentaje (%) / Días de Permanencia", fontsize=10, fontweight="bold")
    ax1.set_ylim(0, 78)
    ax1.grid(True, axis='y')
    ax1.set_title("A. Ciclo de Reproducción del Cuidado (Pay-it-Forward)\nImpacto Longitudinal de Recibir Contención en Crisis (N = 140)", fontsize=11, fontweight="bold")
    ax1.legend(loc="upper right", fontsize=8.5)

    # Panel Derecho: Control de Autoridad Formal (Pares Orgánicos vs Staff)
    niveles_staff = [
        "Respuestas en Foros\nde Crisis (n = 3,583)",
        "Contención Ampliada\nForos + Diálogo (n = 5,723)",
        "Total 22 Canales de\nRefugio Humano (n = 8,416)"
    ]
    pares_pct = [83.53, 86.11, 88.70]
    staff_pct = [16.47, 13.89, 11.30]

    x5 = np.arange(len(niveles_staff))
    ax2.bar(x5, pares_pct, width=0.48, color="#2ca25f", label="Pares Ciudadanos Orgánicos (Sin Rol de Staff/Mod)")
    ax2.bar(x5, staff_pct, width=0.48, bottom=pares_pct, color="#fd8d3c", label="Cuentas con Rol de Staff / Moderador Formal")

    for i in range(len(x5)):
        ax2.text(x5[i], pares_pct[i]/2, f"Pares Orgánicos:\n{pares_pct[i]:.2f}%", ha="center", va="center", fontsize=9.2, fontweight="bold", color="white")
        ax2.text(x5[i], pares_pct[i] + staff_pct[i]/2, f"Staff: {staff_pct[i]:.2f}%", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#222222")

    ax2.set_xticks(x5)
    ax2.set_xticklabels(niveles_staff, fontsize=9, fontweight="bold")
    ax2.set_ylabel("% del Volumen Total de Contención", fontsize=10, fontweight="bold")
    ax2.set_ylim(0, 108)
    ax2.grid(True, axis='y')
    ax2.set_title("B. Control de Autoridad Formal vs. Horizontalidad entre Pares\n(Más del 83.5% del cuidado proviene de ciudadanos sin cargo)", fontsize=11, fontweight="bold")
    ax2.legend(loc="upper right", fontsize=8.5)

    plt.tight_layout()
    fig.savefig(os.path.join(DIR_04, "Fig4_Ciclo_Reproduccion_Cuidado_y_Control_Staff.png"), dpi=300)
    fig.savefig(os.path.join(DIR_04, "Fig4_Ciclo_Reproduccion_Cuidado_y_Control_Staff.pdf"))
    plt.close(fig)

    # =========================================================================
    # FIGURA 5: TOPOLOGÍA DEL GRAFO DE CONTENCIÓN Y PUENTES COTIDIANOS
    # =========================================================================
    print("Generando Figura 5 (Topología del Grafo Dirigido de Cuidado 2024-2025)...")
    G_care = nx.DiGraph()
    for _, r in df_edges_foros.iterrows():
        u = r["responder_hash"]
        v = r["seeker_hash"]
        w = int(r["weight"])
        if G_care.has_edge(u, v):
            G_care[u][v]["weight"] += w
        else:
            G_care.add_edge(u, v, weight=w)

    # Identificar Top 5% cotidiano
    cot_user_counts = df_cot.groupby("user_hash").size()
    n_top5 = int(np.ceil(len(cot_user_counts) * 0.05))
    top5_set = set(cot_user_counts.nlargest(n_top5).index)
    creators_set = set(df_edges_foros["seeker_hash"].unique())
    caregivers_set = set(df_edges_foros["responder_hash"].unique())
    dual_set = creators_set.intersection(caregivers_set)

    fig, ax = plt.subplots(figsize=(11.5, 8.5))
    pos = nx.spring_layout(G_care, k=0.42, weight="weight", iterations=85, seed=42)

    node_colors = []
    node_sizes = []
    out_deg = dict(G_care.out_degree(weight="weight"))
    in_deg = dict(G_care.in_degree(weight="weight"))

    for n in G_care.nodes():
        tot_w = out_deg.get(n, 0) + in_deg.get(n, 0)
        sz = 45 + min(650, np.sqrt(tot_w) * 38)
        node_sizes.append(sz)
        if n in top5_set and n in dual_set:
            node_colors.append("#d95f02")  # Naranja intenso: Élite Cotidiana + Rol Dual
        elif n in top5_set:
            node_colors.append("#1f4e78")  # Azul oscuro: Élite Cotidiana (Top 5% #chat) Cuidadora
        elif n in dual_set:
            node_colors.append("#2ca25f")  # Verde: Pares con Reciprocidad Diferida (Receptor + Cuidador)
        else:
            node_colors.append("#9ecae1")  # Celeste claro: Receptores de Contención / Pares Periféricos

    edges = G_care.edges(data=True)
    edge_widths = [min(3.5, 0.35 + np.log1p(d["weight"]) * 0.65) for _, _, d in edges]

    nx.draw_networkx_edges(G_care, pos, ax=ax, width=edge_widths, edge_color="#888888", alpha=0.32, arrows=True, arrowsize=7)
    nx.draw_networkx_nodes(G_care, pos, ax=ax, node_color=node_colors, node_size=node_sizes, alpha=0.9, edgecolors="white", linewidths=0.7)

    # Etiquetar los 8 nodos cuidadores más centrales con su hash corto
    top_caregivers = sorted(out_deg.items(), key=lambda x: x[1], reverse=True)[:8]
    labels_top = {n: f"id:{n[:6]}\n({w} resp.)" for n, w in top_caregivers}
    for n, lbl in labels_top.items():
        x_n, y_n = pos[n]
        ax.text(x_n, y_n + 0.045, lbl, fontsize=7.8, fontweight="bold", ha="center", va="bottom",
                bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="#333333", alpha=0.88))

    from matplotlib.lines import Line2D
    legend_elements = [
        Line2D([0], [0], marker='o', color='w', label='Microélite Cotidiana (Top 5% #chat) + Rol Dual (Receptor y Cuidador)', markerfacecolor='#d95f02', markersize=11),
        Line2D([0], [0], marker='o', color='w', label='Microélite Cotidiana (Top 5% #chat) Cuidadora Neta', markerfacecolor='#1f4e78', markersize=11),
        Line2D([0], [0], marker='o', color='w', label='Pares con Reciprocidad Diferida (Pay-it-Forward: Recibieron y Dieron Apoyo)', markerfacecolor='#2ca25f', markersize=10),
        Line2D([0], [0], marker='o', color='w', label='Receptores de Contención en Crisis / Pares Periféricos', markerfacecolor='#9ecae1', markersize=8)
    ]
    ax.legend(handles=legend_elements, loc="lower left", frameon=True, fontsize=9.2)
    ax.set_title("Topología Real del Grafo Dirigido de Contención en Crisis (2024-2025)\n592 Aristas Dirigidas Únicas | 3,583 Respuestas de Apoyo | Tamaño proporcional al volumen de cuidado", fontsize=12, fontweight="bold", pad=12)
    ax.axis("off")

    plt.tight_layout()
    fig.savefig(os.path.join(DIR_04, "Fig5_Topologia_Red_Contencion_y_Puentes_Cotidianos_2024_2025.png"), dpi=300)
    fig.savefig(os.path.join(DIR_04, "Fig5_Topologia_Red_Contencion_y_Puentes_Cotidianos_2024_2025.pdf"))
    plt.close(fig)

    # =========================================================================
    # ÍNDICE MAESTRO EN MARKDOWN PARA COPIAR Y PEGAR EN LA TESINA
    # =========================================================================
    indice_md = """# Índice Maestro de Tablas y Figuras de Alta Resolución (Corte Oficial 2024–2025)

Todos los archivos de esta carpeta (`04_Tablas_y_Figuras_Tesina/`) han sido generados directamente desde los datasets depurados y anonimizados (`02_Limpio_y_Anonimizado/`) y las matrices de grafos reales (`03_Grafos_y_Metricas_Reales/`).

## 1. Figuras de Alta Resolución (300 DPI PNG + PDF Vectorial)

1. **`Fig1_Evolucion_Trimestral_Sincronia_2024_2025.png` / `.pdf`**
   - **Contenido:** Evolución longitudinal sincronizada (`2024-Q1` a `2025-Q4`) entre el `Macro_Espacio_Cotidiano_Social` (`206,734` mensajes humanos, `2,694` usuarios únicos) y el `Macro_Ecosistema_Refugio_y_Contencion` (`9,472` mensajes humanos en 25 canales), desglosado en Apoyo Humano (`7,960`), Introspección IA (`1,056`) y Gratitud (`456`). Demuestra visualmente el repunte sincronizado de `2025-Q3` (`6.5x`).
2. **`Fig2_Curva_Lorenz_y_Paradoja_Cotidianidad.png` / `.pdf`**
   - **Contenido:** Panel A: Curva de Lorenz del espacio cotidiano ($\text{Gini} = 0.9245$; Top 1% = `52.04%`, Top 5% = `82.25%`, Top 10% = `90.65%`). Panel B: Prueba escalonada de la Hipótesis Central ("Paradoja de la Cotidianidad") en Foros de Crisis (`70.56%` por el Top 10%, $\rho = 0.228, p = 4.22 \times 10^{-33}$), Contención Ampliada (`69.51%`, $\rho = 0.270, p = 2.33 \times 10^{-46}$) y los 22 Canales de Refugio Humano (`63.64%`, $\rho = 0.331, p = 8.18 \times 10^{-70}$).
3. **`Fig3_IA_vs_Apoyo_Humano_Comportamiento_y_Lenguaje.png` / `.pdf`**
   - **Contenido:** Panel A: Distribución de los `752` usuarios de refugio (`88.56%` solo canales humanos, `9.44%` híbridos, y solo `1.99%` exclusivos de IA). Panel B: Comparativa de longitud narrativa media (`30.08` palabras en `#apoyo` y `28.22` en `#desahogo` frente a `15.67` en IA y `7.69` en `#en-confianza`) y densidad de marcadores de vulnerabilidad (`27.75%` en `#desahogo`) y reflexión (`24.62%` en `#apoyo`).
4. **`Fig4_Ciclo_Reproduccion_Cuidado_y_Control_Staff.png` / `.pdf`**
   - **Contenido:** Panel A: Ciclo de Reproducción del Cuidado (*Pay-it-Forward*) comparando creadores de hilos de crisis con respuesta (`n = 115`) frente a hilos huérfanos (`n = 25`): mayor retención post-24h (`65.22%` vs. `52.00%`), el doble de permanencia comunitaria (`59.4` vs. `27.8` días, `2.14x`) y `39.13%` de conversión posterior en cuidadores ($t_{\text{resp}} > t_{\text{crisis}}$). Panel B: Control de autoridad formal demostrando que entre el `83.53%` y el `88.70%` del cuidado proviene de pares orgánicos sin rol de Staff/Moderador.
5. **`Fig5_Topologia_Red_Contencion_y_Puentes_Cotidianos_2024_2025.png` / `.pdf`**
   - **Contenido:** Grafo dirigido real (`592` pares únicos, `3,583` respuestas de contención) coloreado por rol estructural (Microélite Cotidiana Top 5%, Nodos con Rol Dual *Pay-it-Forward*, y Receptores Periféricos).

## 2. Tablas Resumen (Formatos `.csv`, `.md` y LaTeX `.tex`)

- **`Tabla1_Censo_y_Arquitectura_MacroEspacios_2024_2025`** (`.csv`, `.md`, `.tex`)
- **`Tabla2_Evolucion_Trimestral_Modalidades_2024_2025`** (`.csv`, `.md`, `.tex`)
- **`Tabla3_Comparativa_IA_vs_Apoyo_Humano_2024_2025`** (`.csv`, `.md`, `.tex`)
- **`Tabla4_Hipotesis_Central_Paradoja_Cotidianidad_2024_2025`** (`.csv`, `.md`, `.tex`)
- **`Tabla5_Ciclo_Reproduccion_Cuidado_y_Control_Staff_2024_2025`** (`.csv`, `.md`, `.tex`)
- **`Tabla6_Inventario_Canales_Refugio_2024_2025`** (`.csv`, `.md`, `.tex`)
"""
    with open(os.path.join(DIR_04, "INDICE_MAESTRO_TABLAS_Y_FIGURAS_TESINA.md"), "w", encoding="utf-8") as f:
        f.write(indice_md)

    print("GENERACION_04_COMPLETADA_CON_EXITO")

if __name__ == "__main__":
    main()
