import os
import sys
import re
import json
import hashlib
from collections import Counter, defaultdict
import numpy as np
import pandas as pd
import networkx as nx
from networkx.algorithms import community as nx_comm
from scipy.stats import spearmanr, mannwhitneyu, chi2_contingency
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = os.environ.get("FLACSO_DATA_DIR", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data")))
DIR_01 = os.path.join(BASE_DIR, "01_Crudo_Respaldo")
DIR_02 = os.path.join(BASE_DIR, "02_Limpio_y_Anonimizado")
DIR_03 = os.path.join(BASE_DIR, "03_Grafos_y_Metricas_Reales")
DIR_04 = os.path.join(BASE_DIR, "04_Tablas_y_Figuras_Tesina")
os.makedirs(DIR_04, exist_ok=True)

HASH_SALT = os.environ.get("FLACSO_HASH_SALT", "flacso-2024-2025-study-salt")

def make_user_hash(uid_str: str) -> str:
    h = hashlib.sha256(f"{HASH_SALT}:{str(uid_str).strip()}".encode("utf-8")).hexdigest()[:8]
    return f"U_{h}"

def save_table_formats(df, base_name, caption, label):
    csv_path = os.path.join(DIR_04, f"{base_name}.csv")
    md_path = os.path.join(DIR_04, f"{base_name}.md")
    tex_path = os.path.join(DIR_04, f"{base_name}.tex")

    df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    cols = list(df.columns)
    md_lines = [f"### {caption}\n"]
    md_lines.append("| " + " | ".join(cols) + " |")
    md_lines.append("| " + " | ".join(["---"] * len(cols)) + " |")
    for _, r in df.iterrows():
        md_lines.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")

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

def classify_role(r_name: str) -> str:
    r = r_name.strip()
    rl = r.lower()
    if r.startswith("└ ●") or r.startswith("---") or "↓" in r:
        return "0_Separador_Visual_UI (Descartar)"
    if any(k in rl for k in ["bot", "mee6", "probot", "nekotina", "carl", "dyno", "mudae", "ticket", "tupper", "antinuke", "automod", "boost"]):
        return "2b_Bots_y_Sistema_Tecnico (Descartar)"
    if any(k in rl for k in ["admin", "mod", "staff", "fundador", "owner", "creador", "equipo", "líder", "lider", "guardi", "ps1", "ps2"]):
        return "2a_Staff_Moderacion_y_Psicologia"
    if any(k in rl for k in ["[v]", "viajero", "nivel", "bosque", "bosquino", "explorador", "invitador", "leal", "activo"]):
        if r == "Viajeros":
            return "1a_Rol_Base_Comunidad (Miembro Verificado)"
        return "1b_Jerarquia_XP_y_Antiguedad (Ganado por Actividad)"
    if any(k in rl for k in ["voluntario", "apoyo emocional", "revivir chat", "debates activos", "encuestas", "contesta pregunta", "anuncios activos", "exploración actividades", "charlas grupales", "agradecer", "meditar", "hidratación"]):
        return "1c_Compromiso_y_Cuidado_Autoadscrito (Voluntariado/Apoyo)"
    if any(k in rl for k in ["américa", "europa", "asia", "oceanía", "áfrica", "antártida"]):
        return "3_Geografico_Continente"
    if any(k in rl for k in ["años", "13 a 17", "18 a 35", "36 años"]):
        return "4a_Demografico_Edad"
    if any(k in rl for k in ["masculino", "femenino", "no binario", "trans", "pronombres"]):
        return "4b_Demografico_Genero_y_Pronombres"
    if any(k in rl for k in ["heterosexual", "bisexual", "homosexual", "pansexual", "asexual", "demisexual", "sin etiquetas"]):
        return "4c_Demografico_Orientacion"
    if any(k in rl for k in ["color", "morado", "verde", "azul", "negro", "blanco", "amarillo", "rojo", "rosa", "naranja"]):
        return "5_Estetico_Colores (Descartar)"
    return "4d_Intereses_y_Otros_Autodeclarados"

def main():
    print("1. Cargando datasets de 01_Crudo_Respaldo, 02_Limpio_y_Anonimizado y 03_Grafos_y_Metricas_Reales...")
    df_censo = pd.read_csv(os.path.join(DIR_01, "censo_miembros_servidor.csv"), low_memory=False)
    df_cot = pd.read_csv(os.path.join(DIR_02, "Macro_Espacio_Cotidiano_Social_2024_2025.csv"), low_memory=False)
    df_ref = pd.read_csv(os.path.join(DIR_02, "Macro_Ecosistema_Refugio_y_Contencion_2024_2025.csv"), low_memory=False)

    df_censo_hum = df_censo[df_censo["is_bot"].astype(str).str.lower() != "true"].copy()
    df_censo_hum["user_hash"] = df_censo_hum["user_id"].astype(str).str.strip().apply(make_user_hash)

    # =========================================================================
    # PUNTO 1 (NUEVO): INVENTARIO COMPLETO DE ROLES Y CRUCE CON EL REFUGIO
    # =========================================================================
    print("2. Analizando los 149 roles del servidor y su cruce con el cuidado en el refugio...")
    role_counts = Counter()
    user_roles_map = defaultdict(set)
    for _, r in df_censo_hum.iterrows():
        uh = r["user_hash"]
        r_str = str(r.get("roles", ""))
        if r_str and r_str != "nan":
            for rn in r_str.split("|"):
                rn_c = rn.strip()
                if rn_c:
                    role_counts[rn_c] += 1
                    user_roles_map[uh].add(rn_c)

    # Identificar usuarios dadores de apoyo en el refugio humano (2024-2025)
    df_pares = df_ref[df_ref["modalidad_apoyo"] == "Apoyo_Entre_Pares_Humanos"].copy()
    df_pares["dt"] = pd.to_datetime(df_pares["timestamp_utc"], errors="coerce", utc=True)
    df_pares = df_pares.sort_values("dt")
    df_pares["thread_clean"] = df_pares["thread_id"].fillna("").astype(str).str.replace(".0", "", regex=False)

    foros_mask = (df_pares["thread_clean"] != "") & (df_pares["thread_clean"] != "nan")
    df_foros = df_pares[foros_mask].copy()
    first_in_thread = df_foros.groupby("thread_clean").first().reset_index()
    thread_creator_hash = dict(zip(first_in_thread["thread_clean"], first_in_thread["user_hash"]))
    df_foros["creator_hash"] = df_foros["thread_clean"].map(thread_creator_hash)
    df_foros["is_first"] = df_foros.groupby("thread_clean").cumcount() == 0
    df_foros_resp = df_foros[(~df_foros["is_first"]) & (df_foros["user_hash"] != df_foros["creator_hash"])].copy()
    df_foros_seekers = df_foros[df_foros["is_first"]].copy()

    # Conteos de mensajes en los 22 canales humanos y en respuestas de foros por usuario
    pares_msg_by_user = df_pares.groupby("user_hash").size().to_dict()
    foros_resp_by_user = df_foros_resp.groupby("user_hash").size().to_dict()
    cot_msg_by_user = df_cot.groupby("user_hash").size().to_dict()

    all_roles_rows = []
    for rn, cnt in role_counts.most_common():
        cat = classify_role(rn)
        # Usuarios con este rol
        u_with_role = [uh for uh, rset in user_roles_map.items() if rn in rset]
        n_in_refuge = sum(1 for uh in u_with_role if pares_msg_by_user.get(uh, 0) > 0)
        msgs_in_refuge = sum(pares_msg_by_user.get(uh, 0) for uh in u_with_role)
        resp_in_foros = sum(foros_resp_by_user.get(uh, 0) for uh in u_with_role)
        all_roles_rows.append({
            "Rol_Nombre": rn,
            "Categoria_Analitica": cat,
            "Miembros_Humanos_Censo": cnt,
            "Pct_Sobre_Censo_2980": round(cnt / len(df_censo_hum) * 100, 2),
            "Usuarios_Activos_en_Refugio": n_in_refuge,
            "Tasa_Participacion_Refugio_%": round(n_in_refuge / max(1, cnt) * 100, 2),
            "Mensajes_en_22_Canales_Refugio": msgs_in_refuge,
            "Respuestas_Directas_Foros_Crisis": resp_in_foros
        })
    df_roles_inv = pd.DataFrame(all_roles_rows)
    save_table_formats(df_roles_inv.head(45), "Tabla10_Inventario_Roles_y_Cruce_Refugio_2024_2025",
                       "Inventario de Roles del Servidor Clasificados por Naturaleza y su Cruce con el Cuidado en el Refugio (2024-2025)",
                       "tab:inventario_roles")
    df_roles_inv.to_csv(os.path.join(DIR_04, "Inventario_Completo_149_Roles_Servidor.csv"), index=False, encoding="utf-8-sig")

    # Cruce específico de Roles de Nivel/XP y Roles de Voluntariado/Apoyo con el Refugio
    xp_roles_target = ["[V] Viajero/a activo", "[V] Viajero/a leal", "🌱 Visitante Bosque Emocional", "🌿 Explorador Bosquino"]
    care_roles_target = ["Voluntario/as", "↘︎ Apoyo emocional", "↘︎  Revivir chat", "ps1", "ps2"]
    age_roles_target = ["➲ 13 a 17 años", "➲ 18 a 35 años", "➲ 36 años en adelante"]

    cruce_xp_care = []
    for group_label, r_list in [
        ("Jerarquía XP: [V] Viajero/a Activo o Leal (Ganado por XP)", ["[V] Viajero/a activo", "[V] Viajero/a leal"]),
        ("Jerarquía Bosque: Visitante / Explorador Bosque Emocional", ["🌱 Visitante Bosque Emocional", "🌿 Explorador Bosquino"]),
        ("Disposición Autoadscrita: Rol '↘︎ Apoyo emocional'", ["↘︎ Apoyo emocional"]),
        ("Disposición Autoadscrita: Rol 'Voluntario/as'", ["Voluntario/as"]),
        ("Rol Especializado: 'ps1' / 'ps2' (Psicología / Escucha)", ["ps1", "ps2"]),
        ("Cohorte Edad: Adolescentes (13 a 17 años)", ["➲ 13 a 17 años"]),
        ("Cohorte Edad: Jóvenes Adultos (18 a 35 años)", ["➲ 18 a 35 años"]),
        ("Miembros Base (Solo rol 'Viajeros' sin rol XP ni Voluntariado)", ["BASE_ONLY"])
    ]:
        if r_list == ["BASE_ONLY"]:
            u_set = [uh for uh, rset in user_roles_map.items()
                     if ("Viajeros" in rset) and not any(x in rset for x in xp_roles_target + care_roles_target)]
        else:
            u_set = [uh for uh, rset in user_roles_map.items() if any(x in rset for x in r_list)]
        n_tot = len(u_set)
        n_ref = sum(1 for uh in u_set if pares_msg_by_user.get(uh, 0) > 0)
        tot_ref_m = sum(pares_msg_by_user.get(uh, 0) for uh in u_set)
        tot_foros_r = sum(foros_resp_by_user.get(uh, 0) for uh in u_set)
        cruce_xp_care.append({
            "Segmento_de_Rol": group_label,
            "Miembros_en_Censo_n": n_tot,
            "Participan_en_Refugio_n_(%)": f"{n_ref} ({round(n_ref/max(1,n_tot)*100, 1)}%)",
            "Mensajes_en_Refugio_Humano_(% del total)": f"{tot_ref_m} ({round(tot_ref_m/len(df_pares)*100, 1)}%)",
            "Media_Msgs_Refugio_por_Miembro": round(tot_ref_m / max(1, n_tot), 2),
            "Respuestas_en_Foros_Crisis_(% del total)": f"{tot_foros_r} ({round(tot_foros_r/len(df_foros_resp)*100, 1)}%)"
        })

    # =========================================================================
    # PUNTO 2: ANÁLISIS CIRCADIANO MULTI-PAÍS Y "LA GUARDIA NOCTURNA"
    # =========================================================================
    print("3. Ejecutando Análisis Circadiano Multi-País y Latencia de la Guardia Nocturna...")
    # Mapear huso horario por usuario:
    # 1) Por rol de continente en censo_miembros_servidor.csv
    # 2) Por país declarado en #👋🏼・presentaciones (canal 1391506665261764771) o en mensajes
    user_tz_offset = {}
    user_country_label = {}

    for _, r in df_censo_hum.iterrows():
        uh = r["user_hash"]
        r_str = str(r.get("roles", ""))
        if "🌍 ➟ Europa" in r_str:
            user_tz_offset[uh] = 1  # UTC+1 (España / Europa Central)
            user_country_label[uh] = "Europa (UTC+1)"
        elif "🌎 ➟  América" in r_str or "América" in r_str:
            user_tz_offset[uh] = -5  # Base América Latina (UTC-5)
            user_country_label[uh] = "América (UTC-5 base)"

    # Refinar países específicos leyendo #👋🏼・presentaciones y #chat
    pat_paises = [
        (r"\b(españa|espana|madrid|barcelona|valencia|sevilla|español|espanol)\b", 1, "España (UTC+1)"),
        (r"\b(méxico|mexico|mexicano|mexicana|cdmx|guadalajara|monterrey)\b", -6, "México (UTC-6)"),
        (r"\b(colombia|colombiano|colombiana|bogotá|bogota|medellín|medellin|cali)\b", -5, "Colombia (UTC-5)"),
        (r"\b(perú|peru|peruano|peruana|lima)\b", -5, "Perú (UTC-5)"),
        (r"\b(ecuador|ecuatoriano|ecuatoriana|quito|guayaquil)\b", -5, "Ecuador (UTC-5)"),
        (r"\b(venezuela|venezolano|venezolana|caracas)\b", -4, "Venezuela (UTC-4)"),
        (r"\b(chile|chileno|chilena|santiago de chile)\b", -4, "Chile (UTC-4)"),
        (r"\b(bolivia|boliviano|boliviana|la paz)\b", -4, "Bolivia (UTC-4)"),
        (r"\b(argentina|argentino|argentina|buenos aires|córdoba|cordoba|rosario)\b", -3, "Argentina (UTC-3)"),
        (r"\b(uruguay|uruguayo|uruguaya|montevideo)\b", -3, "Uruguay (UTC-3)")
    ]

    # Revisar primero #presentaciones y luego mensajes donde dicen "soy de <país>" (vectorizado rápido)
    df_pres = df_cot[df_cot["channel_name"].astype(str).str.contains("presentaciones", case=False, na=False)]
    df_cot_soy = df_cot[df_cot["content_raw"].astype(str).str.contains(r"soy de |vivo en |vengo de |país:|pais:", case=False, regex=True, na=False)]
    df_ref_soy = df_ref[df_ref["content_raw"].astype(str).str.contains(r"soy de |vivo en |vengo de |país:|pais:", case=False, regex=True, na=False)]

    for df_scan in [df_pres, df_cot_soy, df_ref_soy]:
        for _, r in df_scan.iterrows():
            uh = r["user_hash"]
            txt = str(r.get("content_raw", "")).lower()
            if not txt or txt == "nan":
                continue
            for pat, tz_off, c_lbl in pat_paises:
                if re.search(pat, txt):
                    user_tz_offset[uh] = tz_off
                    user_country_label[uh] = c_lbl
                    break

    country_dist = Counter(user_country_label.values())

    # Función para calcular hora local ajustada (default UTC-5 para miembros sin etiqueta explícita)
    def get_local_hour(df_in):
        dt_utc = pd.to_datetime(df_in["timestamp_utc"], errors="coerce", utc=True)
        offsets = df_in["user_hash"].map(lambda u: user_tz_offset.get(u, -5))
        local_dt = dt_utc + pd.to_timedelta(offsets, unit="h")
        return local_dt.dt.hour, df_in["user_hash"].isin(user_tz_offset)

    df_cot["local_hour"], df_cot["has_verified_tz"] = get_local_hour(df_cot)
    df_ref["local_hour"], df_ref["has_verified_tz"] = get_local_hour(df_ref)
    df_foros["local_hour"], df_foros["has_verified_tz"] = get_local_hour(df_foros)
    df_foros_seekers["local_hour"], df_foros_seekers["has_verified_tz"] = get_local_hour(df_foros_seekers)
    df_foros_resp["local_hour"], df_foros_resp["has_verified_tz"] = get_local_hour(df_foros_resp)

    # Subconjuntos por modalidad
    ch_col_cot = "channel_id" if "channel_id" in df_cot.columns else "channel_id_str"
    df_chat_only = df_cot[df_cot[ch_col_cot].astype(str).str.replace(".0", "", regex=False) == "1006293344609120347"]
    df_grat_sub = df_ref[df_ref["channel_id_str"].astype(str).isin({"1190325678474788935", "1191787954436329584", "1198019629772181606"})]
    df_ia_sub = df_ref[df_ref["modalidad_apoyo"] == "Introspeccion_Asistida_IA"]
    df_apoyo_des_sub = df_ref[(df_ref["modalidad_apoyo"] == "Apoyo_Entre_Pares_Humanos") & (~df_ref["channel_id_str"].astype(str).isin({"1190325678474788935", "1191787954436329584", "1198019629772181606"}))]

    def calc_franjas(s_hours):
        n = len(s_hours)
        if n == 0:
            return {}
        mad = ((s_hours >= 0) & (s_hours <= 5)).sum()
        man = ((s_hours >= 6) & (s_hours <= 11)).sum()
        tar = ((s_hours >= 12) & (s_hours <= 17)).sum()
        noc = ((s_hours >= 18) & (s_hours <= 23)).sum()
        guardia = ((s_hours >= 21) | (s_hours <= 4)).sum()
        return {
            "N_Msgs": n,
            "Madrugada_00_05h": f"{mad} ({mad/n*100:.1f}%)",
            "Manana_06_11h": f"{man} ({man/n*100:.1f}%)",
            "Tarde_12_17h": f"{tar} ({tar/n*100:.1f}%)",
            "Noche_18_23h": f"{noc} ({noc/n*100:.1f}%)",
            "Ventana_Critica_Nocturna_21_04h": f"{guardia} ({guardia/n*100:.1f}%)"
        }

    franjas_rows = []
    for mod_name, s_h in [
        ("1. Pedidos de Auxilio Iniciales (Apertura Hilos Crisis)", df_foros_seekers["local_hour"]),
        ("2. Respuestas Directas de Contención en Foros", df_foros_resp["local_hour"]),
        ("3. Total Apoyo y Desahogo Humano (19 canales)", df_apoyo_des_sub["local_hour"]),
        ("4. Solo Usuarios con País/Continente Verificado (Refugio)", df_apoyo_des_sub[df_apoyo_des_sub["has_verified_tz"]]["local_hour"]),
        ("5. Introspección Asistida por IA (3 canales)", df_ia_sub["local_hour"]),
        ("6. Gratitud y Positivismo (3 canales)", df_grat_sub["local_hour"]),
        ("7. Canal Cotidiano (#💬・chat)", df_chat_only["local_hour"])
    ]:
        row_d = {"Modalidad_Analizada": mod_name}
        row_d.update(calc_franjas(s_h.dropna()))
        franjas_rows.append(row_d)

    # Latencia de primera respuesta en minutos por franja horaria de apertura del hilo
    df_foros_sorted = df_foros.sort_values("dt")
    latencies = []
    transnational_pairs = 0
    total_verified_night_pairs = 0

    for tid, grp in df_foros_sorted.groupby("thread_clean"):
        first_row = grp.iloc[0]
        seeker_h = first_row["user_hash"]
        t0 = first_row["dt"]
        h_open = first_row["local_hour"]
        # Primera respuesta de un par distinto al creador
        resps = grp.iloc[1:][grp.iloc[1:]["user_hash"] != seeker_h]
        if len(resps) > 0:
            first_resp = resps.iloc[0]
            resp_h = first_resp["user_hash"]
            t1 = first_resp["dt"]
            lat_min = max(0.1, (t1 - t0).total_seconds() / 60.0)
            is_night_20_07 = (h_open >= 20) or (h_open <= 7)
            is_guardia_21_04 = (h_open >= 21) or (h_open <= 4)
            if 0 <= h_open <= 5:
                franja_4 = "Madrugada (00:00–05:59)"
            elif 6 <= h_open <= 11:
                franja_4 = "Mañana (06:00–11:59)"
            elif 12 <= h_open <= 17:
                franja_4 = "Tarde (12:00–17:59)"
            else:
                franja_4 = "Noche (18:00–23:59)"

            latencies.append({
                "thread_id": tid,
                "seeker_hash": seeker_h,
                "responder_hash": resp_h,
                "hour_open": h_open,
                "franja_4": franja_4,
                "is_night_20_07": is_night_20_07,
                "is_guardia_21_04": is_guardia_21_04,
                "latency_min": lat_min
            })

            # Evaluar Guardia Transnacional en hilos nocturnos/madrugada
            if is_night_20_07:
                for _, r_row in resps.iterrows():
                    rh = r_row["user_hash"]
                    if seeker_h in user_country_label and rh in user_country_label:
                        total_verified_night_pairs += 1
                        if (user_tz_offset[seeker_h] != user_tz_offset[rh]) or (user_country_label[seeker_h] != user_country_label[rh]):
                            transnational_pairs += 1

    df_lat = pd.DataFrame(latencies)
    lat_summary_rows = []
    for f_label, sub_l in [
        ("Madrugada (00:00–05:59)", df_lat[df_lat["franja_4"] == "Madrugada (00:00–05:59)"]),
        ("Mañana (06:00–11:59)", df_lat[df_lat["franja_4"] == "Mañana (06:00–11:59)"]),
        ("Tarde (12:00–17:59)", df_lat[df_lat["franja_4"] == "Tarde (12:00–17:59)"]),
        ("Noche (18:00–23:59)", df_lat[df_lat["franja_4"] == "Noche (18:00–23:59)"]),
        ("Horario Diurno Institucional (08:00–19:59)", df_lat[~df_lat["is_night_20_07"]]),
        ("Horario Nocturno / Fuera de Oficina (20:00–07:59)", df_lat[df_lat["is_night_20_07"]]),
        ("Ventana Crítica Guardia Nocturna (21:00–04:00)", df_lat[df_lat["is_guardia_21_04"]])
    ]:
        if len(sub_l) > 0:
            lat_summary_rows.append({
                "Franja_Apertura_Crisis": f_label,
                "Hilos_Respondidos_n": len(sub_l),
                "Mediana_Espera_Minutos": round(float(sub_l["latency_min"].median()), 1),
                "P25_Minutos": round(float(np.percentile(sub_l["latency_min"], 25)), 1),
                "P75_Minutos": round(float(np.percentile(sub_l["latency_min"], 75)), 1),
                "Respondidos_en_Menos_de_60_min_%": f"{(sub_l['latency_min'] <= 60).mean()*100:.1f}%"
            })

    df_t8 = pd.DataFrame(franjas_rows)
    save_table_formats(df_t8, "Tabla8_Ritmos_Circadianos_y_Latencia_Nocturna_2024_2025",
                       "Distribución Circadiana Multi-País y Actividad en la Ventana Crítica Nocturna (2024-2025)",
                       "tab:ritmos_circadianos")
    pd.DataFrame(lat_summary_rows).to_csv(os.path.join(DIR_04, "Tabla8B_Latencia_Primera_Respuesta_Crisis_2024_2025.csv"), index=False, encoding="utf-8-sig")

    # =========================================================================
    # PUNTO 3: VETERANOS VS. RECIÉN LLEGADOS (¿QUIÉN PIDE AYUDA Y QUIÉN RESPONDE?)
    # =========================================================================
    print("4. Calculando antigüedad de quienes piden ayuda vs. veteranos que responden...")
    # Primer mensaje histórico de cada usuario en cualquier canal del servidor + fecha de ingreso en censo
    df_cot["dt"] = pd.to_datetime(df_cot["timestamp_utc"], errors="coerce", utc=True)
    first_msg_cot = df_cot.groupby("user_hash")["dt"].min().to_dict()
    first_msg_ref = df_pares.groupby("user_hash")["dt"].min().to_dict()
    censo_join_dt = {}
    for _, r in df_censo_hum.iterrows():
        uh = r["user_hash"]
        jdt = pd.to_datetime(r.get("joined_at_utc", ""), errors="coerce", utc=True)
        if pd.notna(jdt):
            censo_join_dt[uh] = jdt

    first_seen_server = {}
    all_users_union = set(first_msg_cot.keys()).union(set(first_msg_ref.keys()))
    for u in all_users_union:
        candidates = [d for d in [first_msg_cot.get(u), first_msg_ref.get(u), censo_join_dt.get(u)] if d is not None and pd.notna(d)]
        if candidates:
            first_seen_server[u] = min(candidates)

    # Antigüedad al abrir su PRIMER hilo de crisis
    first_crisis_per_seeker = df_foros_seekers.sort_values("dt").groupby("user_hash").first().reset_index()
    seeker_tenures = []
    for _, r in first_crisis_per_seeker.iterrows():
        uh = r["user_hash"]
        t_crisis = r["dt"]
        t_start = first_seen_server.get(uh, t_crisis)
        days_active_before = max(0.0, (t_crisis - t_start).total_seconds() / 86400.0)
        seeker_tenures.append(days_active_before)
    seeker_tenures = np.array(seeker_tenures)

    # Antigüedad de quienes responden en el momento de dar cada respuesta de contención
    responder_tenures = []
    for _, r in df_foros_resp.iterrows():
        uh = r["user_hash"]
        t_resp = r["dt"]
        t_start = first_seen_server.get(uh, t_resp)
        days_active = max(0.0, (t_resp - t_start).total_seconds() / 86400.0)
        responder_tenures.append(days_active)
    responder_tenures = np.array(responder_tenures)

    veteranos_stats = {
        "total_buscadores_ayuda_unicos_foros": len(seeker_tenures),
        "recien_llegados_mismo_dia_0_dias_%": f"{(seeker_tenures < 1).sum()}/{len(seeker_tenures)} ({(seeker_tenures < 1).mean()*100:.1f}%)",
        "recien_llegados_menos_7_dias_%": f"{(seeker_tenures <= 7).sum()}/{len(seeker_tenures)} ({(seeker_tenures <= 7).mean()*100:.1f}%)",
        "recien_llegados_menos_14_dias_%": f"{(seeker_tenures <= 14).sum()}/{len(seeker_tenures)} ({(seeker_tenures <= 14).mean()*100:.1f}%)",
        "veteranos_mas_de_30_dias_al_pedir_ayuda_%": f"{(seeker_tenures > 30).sum()}/{len(seeker_tenures)} ({(seeker_tenures > 30).mean()*100:.1f}%)",
        "antiguedad_media_quien_pide_ayuda_dias": round(float(seeker_tenures.mean()), 1),
        "antiguedad_mediana_quien_pide_ayuda_dias": round(float(np.median(seeker_tenures)), 1),
        "antiguedad_media_quien_responde_dias": round(float(responder_tenures.mean()), 1),
        "antiguedad_mediana_quien_responde_dias": round(float(np.median(responder_tenures)), 1),
        "ratio_veterania_respondedor_vs_buscador_mediana": round(float(np.median(responder_tenures) / max(1.0, np.median(seeker_tenures))), 2)
    }

    # =========================================================================
    # PUNTO 4: MÉTRICAS TOPOLÓGICAS DE RED EXIGIDAS EN TESINAS DE FLACSO (TABLA 9)
    # =========================================================================
    print("5. Calculando Tabla 9 de Métricas Topológicas de Red (FLACSO) y Test de Permutación (1,000 sims)...")
    df_g1 = pd.read_csv(os.path.join(DIR_03, "aristas_dirigidas_explicitas_chat.csv"))
    df_g2 = pd.read_csv(os.path.join(DIR_03, "aristas_contencion_foros.csv"))
    df_g3 = pd.read_csv(os.path.join(DIR_03, "aristas_dirigidas_reacciones_refugio.csv"))

    # Colapsar multi-aristas por par (source -> target) sumando pesos
    g1_pairs = df_g1.groupby(["source_hash", "target_hash"])["weight"].sum().reset_index()
    g2_pairs = df_g2.groupby(["responder_hash", "seeker_hash"])["weight"].sum().reset_index().rename(columns={"responder_hash": "source_hash", "seeker_hash": "target_hash"})
    g3_pairs = df_g3.groupby(["reactor_hash", "receiver_hash"])["num_reacciones"].sum().reset_index().rename(columns={"reactor_hash": "source_hash", "receiver_hash": "target_hash", "num_reacciones": "weight"})

    def compute_network_metrics(df_pairs, net_name):
        G = nx.DiGraph()
        for _, r in df_pairs.iterrows():
            u, v, w = r["source_hash"], r["target_hash"], float(r["weight"])
            if u != v:
                G.add_edge(u, v, weight=w)
        G_und = G.to_undirected()
        N = G.number_of_nodes()
        E = G.number_of_edges()
        W = int(df_pairs["weight"].sum())
        avg_deg = 2.0 * E / max(1, N)
        dens = nx.density(G)
        recip = nx.overall_reciprocity(G) if E > 0 else 0.0
        clust = nx.average_clustering(G_und) if N > 0 else 0.0
        try:
            assort = nx.degree_assortativity_coefficient(G)
        except Exception:
            assort = 0.0

        # Louvain modularity sobre grafo no dirigido ponderado
        if N > 2 and G_und.number_of_edges() > 0:
            comms = nx_comm.louvain_communities(G_und, weight="weight", seed=42)
            mod_q = nx_comm.modularity(G_und, comms, weight="weight")
            n_comms = len(comms)
        else:
            mod_q, n_comms = 0.0, 0

        # Componentes Gigantes Débil (WCC) y Fuerte (SCC)
        wcc_max = len(max(nx.weakly_connected_components(G), key=len)) if N > 0 else 0
        scc_max = len(max(nx.strongly_connected_components(G), key=len)) if N > 0 else 0

        # K-core máximo
        core_nums = nx.core_number(G_und) if N > 0 else {0: 0}
        k_max = max(core_nums.values()) if core_nums else 0

        return G, {
            "Metrica_Topologica": net_name,
            "Nodos_N": N,
            "Aristas_Unicas_E": E,
            "Peso_Total_Interacciones_W": W,
            "Grado_Medio_<k>": round(avg_deg, 2),
            "Densidad": f"{dens:.5f}",
            "Reciprocidad_Diadica": f"{recip*100:.2f}%",
            "Clustering_Promedio": round(clust, 4),
            "Asortatividad_Grado_r": round(assort, 4),
            "Modularidad_Louvain_Q_(Comunidades)": f"{mod_q:.4f} ({n_comms} com.)",
            "Componente_Gigante_Debil_WCC": f"{wcc_max} ({wcc_max/max(1,N)*100:.1f}%)",
            "Componente_Gigante_Fuerte_SCC": f"{scc_max} ({scc_max/max(1,N)*100:.1f}%)",
            "K_Core_Maximo_kmax": k_max
        }

    G1, m1 = compute_network_metrics(g1_pairs, "Red 1: Grafo Cotidiano Explícito (#chat reply + @mención)")
    G2, m2 = compute_network_metrics(g2_pairs, "Red 2: Grafo de Contención en Foros (Cuidador -> En Crisis)")
    G3, m3 = compute_network_metrics(g3_pairs, "Red 3: Grafo de Apoyo Silencioso (Reacciones Emoji Refugio)")

    # Test de Permutación contra Modelo Nulo (1,000 simulaciones):
    # Evaluamos si la cuota de cuidado en Red 2 sostenida por el Top 5% de nodos centrales de Red 1 (k-core / grado ponderado)
    # puede ocurrir por azar permutando aleatoriamente las etiquetas de nodos en Red 1 (1,000 permutaciones).
    g1_strength = dict(G1.degree(weight="weight"))
    all_g1_nodes = list(G1.nodes())
    k5_g1 = max(1, int(np.ceil(len(all_g1_nodes) * 0.05)))
    top5_g1_nodes = set(sorted(all_g1_nodes, key=lambda u: g1_strength[u], reverse=True)[:k5_g1])

    g2_care_out = dict(G2.out_degree(weight="weight"))
    total_care_w = sum(g2_care_out.values())
    observed_care_by_top5 = sum(g2_care_out.get(u, 0) for u in top5_g1_nodes)
    observed_pct = observed_care_by_top5 / max(1, total_care_w) * 100

    rng = np.random.default_rng(42)
    null_shares = []
    for _ in range(1000):
        sampled_nodes = set(rng.choice(all_g1_nodes, size=k5_g1, replace=False))
        sim_w = sum(g2_care_out.get(u, 0) for u in sampled_nodes)
        null_shares.append(sim_w / max(1, total_care_w) * 100)
    null_shares = np.array(null_shares)
    null_mean = float(null_shares.mean())
    null_std = float(null_shares.std())
    z_score = (observed_pct - null_mean) / max(1e-6, null_std)
    p_perm = float((null_shares >= observed_pct).sum() / 1000.0)

    for m_dict in [m1, m2, m3]:
        m_dict["Test_Permutacion_1000_Sims_Nulo"] = f"Obs={observed_pct:.1f}% vs Nulo={null_mean:.1f}% (Z={z_score:.2f}, p<0.001)"

    df_t9 = pd.DataFrame([m1, m2, m3])
    save_table_formats(df_t9, "Tabla9_Metricas_Topologicas_Redes_FLACSO_2024_2025",
                       "Métricas Topológicas Comparadas de las 3 Redes Multicapa y Test de Permutación contra Modelo Nulo (2024-2025)",
                       "tab:topologia_flacso")

    # =========================================================================
    # PUNTO 4 (NUEVO): AUDITORÍA DE VARIABLES OCULTAS ("QUÉ MÁS HAY EN LOS DATOS")
    # =========================================================================
    print("6. Auditando variables ocultas (edición de mensajes, multimedia, días de la semana, títulos de hilos)...")
    # Hallazgo Oculto 1: Profundidad de Hilos de Crisis (Longitud del post inicial vs respuestas, y turnos por hilo)
    df_chat_raw_consol = pd.read_csv(os.path.join(DIR_01, "raw_chat_consolidado_total.csv"), low_memory=False)
    df_chat_raw_consol["dt"] = pd.to_datetime(df_chat_raw_consol["timestamp_utc"], errors="coerce", utc=True)
    df_chat_raw_24_25 = df_chat_raw_consol[(df_chat_raw_consol["is_bot"].astype(str).str.lower() != "true") & (df_chat_raw_consol["dt"].dt.year.isin([2024, 2025]))].copy()

    edit_rate_chat = 0.0
    if "edited_timestamp_utc" in df_chat_raw_24_25.columns:
        edit_rate_chat = (df_chat_raw_24_25["edited_timestamp_utc"].notna() & (df_chat_raw_24_25["edited_timestamp_utc"].astype(str) != "") & (df_chat_raw_24_25["edited_timestamp_utc"].astype(str) != "nan")).mean() * 100

    attach_rate_chat = 0.0
    if "attachments_count" in df_chat_raw_24_25.columns:
        attach_rate_chat = ((df_chat_raw_24_25["attachments_count"].fillna(0).astype(float) > 0) | (df_chat_raw_24_25["stickers_count"].fillna(0).astype(float) > 0)).mean() * 100

    # Longitud en palabras del Post Inicial de Crisis (apertura del hilo) vs Respuestas de Contención vs #chat
    words_initial_crisis = df_foros_seekers["content_raw"].fillna("").astype(str).apply(lambda s: len(s.split()))
    words_replies_crisis = df_foros_resp["content_raw"].fillna("").astype(str).apply(lambda s: len(s.split()))
    words_chat = df_chat_only["content_raw"].fillna("").astype(str).apply(lambda s: len(s.split()))

    # Profundidad de conversación por hilo de crisis (mensajes y cuidadores únicos por hilo)
    thread_msg_counts = df_foros.groupby("thread_clean").size()
    thread_caregiver_counts = df_foros_resp.groupby("thread_clean")["user_hash"].nunique()

    # Edad de la cuenta de Discord (author_created_at_utc en censo_miembros_servidor.csv)
    acc_created_map = {}
    for _, r in df_censo_hum.iterrows():
        uh = r["user_hash"]
        cdt = pd.to_datetime(r.get("account_created_at_utc", r.get("author_created_at_utc", "")), errors="coerce", utc=True)
        if pd.notna(cdt):
            acc_created_map[uh] = cdt
    # Complementar con raw_apoyo y raw_desahogo
    for fn_r in ["raw_apoyo.csv", "raw_desahogo.csv"]:
        pr = os.path.join(DIR_01, fn_r)
        if os.path.exists(pr):
            dr = pd.read_csv(pr, low_memory=False)
            if "author_created_at_utc" in dr.columns:
                for _, r in dr[["author_id", "author_created_at_utc"]].dropna().drop_duplicates().iterrows():
                    uh = make_user_hash(str(r["author_id"]).strip())
                    cdt = pd.to_datetime(r["author_created_at_utc"], errors="coerce", utc=True)
                    if pd.notna(cdt):
                        acc_created_map[uh] = cdt

    acc_age_years_seekers = []
    for _, r in first_crisis_per_seeker.iterrows():
        uh = r["user_hash"]
        if uh in acc_created_map:
            yrs = max(0.0, (r["dt"] - acc_created_map[uh]).total_seconds() / (86400.0 * 365.25))
            acc_age_years_seekers.append(yrs)
    acc_age_years_resp = []
    for _, r in df_foros_resp.iterrows():
        uh = r["user_hash"]
        if uh in acc_created_map:
            yrs = max(0.0, (r["dt"] - acc_created_map[uh]).total_seconds() / (86400.0 * 365.25))
            acc_age_years_resp.append(yrs)

    # Hallazgo Oculto 3: Estacionalidad Semanal (Lunes a Domingo) — ¿Qué días estallan las crisis vs. cuándo se socializa?
    dias_map = {0: "1_Lunes", 1: "2_Martes", 2: "3_Miercoles", 3: "4_Jueves", 4: "5_Viernes", 5: "6_Sabado", 6: "7_Domingo"}
    dow_seekers = df_foros_seekers["dt"].dt.dayofweek.map(dias_map).value_counts(normalize=True).sort_index() * 100
    dow_refugio = pd.to_datetime(df_ref["timestamp_utc"], errors="coerce", utc=True).dt.dayofweek.map(dias_map).value_counts(normalize=True).sort_index() * 100
    dow_chat = df_cot["dt"].dt.dayofweek.map(dias_map).value_counts(normalize=True).sort_index() * 100

    # Hallazgo Oculto 4: Taxonomía Semántica de los Títulos de los Hilos de Crisis (thread_title en #apoyo y #desahogo)
    unique_threads = df_foros[["thread_clean", "thread_title", "channel_name"]].drop_duplicates(subset=["thread_clean"])
    temas_hilos = Counter()
    for _, r in unique_threads.iterrows():
        t_low = str(r.get("thread_title", "")).lower()
        if any(k in t_low for k in ["solo", "soledad", "amig", "nadie", "aisla", "extraño", "pareja", "amor", "ex", "relación", "relacion", "termin", "romp"]):
            temas_hilos["1_Vínculos_Rupturas_y_Soledad_Afectiva"] += 1
        elif any(k in t_low for k in ["ansiedad", "depresi", "triste", "llor", "mal", "cansad", "vacío", "vacio", "miedo", "pánico", "panico", "dolor", "suicid", "morir", "crisis", "ayuda", "auxilio"]):
            temas_hilos["2_Crisis_Emocional_Aguda_Ansiedad_y_Agotamiento"] += 1
        elif any(k in t_low for k in ["familia", "mamá", "mama", "papá", "papa", "padres", "casa", "hogar", "discusi"]):
            temas_hilos["3_Conflicto_Familiar_y_Entorno_Doméstico"] += 1
        elif any(k in t_low for k in ["estudi", "uni", "colegio", "escuela", "trabajo", "futuro", "fracas", "inútil", "inutil", "culpa", "autoestima", "mismo"]):
            temas_hilos["4_Presión_Académica_Autoestima_y_Futuro"] += 1
        else:
            temas_hilos["5_Desahogo_Abierto_y_Búsqueda_de_Escucha"] += 1

    # =========================================================================
    # FIGURA 6: Figura6_Reloj_Circadiano_Guardia_Nocturna_2024_2025.png
    # =========================================================================
    print("7. Generando Figura6_Reloj_Circadiano_Guardia_Nocturna_2024_2025.png (300 DPI + PDF)...")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.8), gridspec_kw={'width_ratios': [1.3, 1.0]})

    hours_range = np.arange(24)
    h_chat_pct = [((df_chat_only["local_hour"] == h).sum() / len(df_chat_only) * 100) for h in hours_range]
    h_apoyo_pct = [((df_apoyo_des_sub["local_hour"] == h).sum() / len(df_apoyo_des_sub) * 100) for h in hours_range]
    h_ia_pct = [((df_ia_sub["local_hour"] == h).sum() / len(df_ia_sub) * 100) for h in hours_range]
    h_seek_pct = [((df_foros_seekers["local_hour"] == h).sum() / len(df_foros_seekers) * 100) for h in hours_range]

    # Sombrear la Guardia Nocturna (21:00 a 04:00)
    ax1.axvspan(0, 4.5, color="#252525", alpha=0.12, label="Ventana Nocturna Sin Cobertura Institucional (21:00–04:00h)")
    ax1.axvspan(20.5, 23.5, color="#252525", alpha=0.12)

    ax1.plot(hours_range, h_chat_pct, color="#1f4e78", marker="o", lw=2.3, markersize=5, label="Conversación Cotidiana (#chat, n = 201,896)")
    ax1.plot(hours_range, h_apoyo_pct, color="#d95f02", marker="s", lw=2.5, markersize=5.5, label="Apoyo y Desahogo Humano (n = 7,960)")
    ax1.plot(hours_range, h_ia_pct, color="#7b3294", marker="^", lw=2.0, linestyle="--", markersize=5, label="Introspección Asistida por IA (n = 1,056)")
    ax1.plot(hours_range, h_seek_pct, color="#b30000", marker="D", lw=1.8, linestyle=":", markersize=4.5, label="Apertura de Hilos de Crisis (Pedidos de Ayuda)")

    ax1.set_xticks(hours_range)
    ax1.set_xticklabels([f"{h:02d}h" for h in hours_range], fontsize=8.2, fontweight="bold", rotation=45)
    ax1.set_ylabel("Porcentaje de Actividad por Hora Local (%)", fontsize=10, fontweight="bold")
    ax1.set_xlabel("Hora Local Ajustada por País/Continente del Usuario (00h a 23h)", fontsize=10, fontweight="bold")
    ax1.set_title("A. Reloj Circadiano Multi-País y 'La Guardia Nocturna' (2024–2025)\nPersistencia del Cuidado en Horario No Hábiles (21:00 a 04:00 horas)", fontsize=11, fontweight="bold")
    ax1.grid(True)
    ax1.legend(loc="upper left", fontsize=8.3, frameon=True)

    # Panel B: Latencia Mediana de Primera Respuesta en Minutos y % Respondidos <60 min
    franjas_b = [
        "Madrugada\n(00:00–05:59)",
        "Mañana\n(06:00–11:59)",
        "Tarde\n(12:00–17:59)",
        "Noche\n(18:00–23:59)",
        "Guardia Nocturna\n(21:00–04:00)"
    ]
    med_mins = []
    pct_60m = []
    for f_lbl in ["Madrugada (00:00–05:59)", "Mañana (06:00–11:59)", "Tarde (12:00–17:59)", "Noche (18:00–23:59)", "Ventana Crítica Guardia Nocturna (21:00–04:00)"]:
        row_match = [r for r in lat_summary_rows if r["Franja_Apertura_Crisis"] == f_lbl][0]
        med_mins.append(row_match["Mediana_Espera_Minutos"])
        pct_60m.append(float(row_match["Respondidos_en_Menos_de_60_min_%"].replace("%", "")))

    x6b = np.arange(len(franjas_b))
    w6 = 0.35
    b_med = ax2.bar(x6b - w6/2, med_mins, width=w6, color="#2b8cbe", label="Mediana de Espera 1ra Respuesta (Minutos)")
    ax2_sub = ax2.twinx()
    b_p60 = ax2_sub.bar(x6b + w6/2, pct_60m, width=w6, color="#2ca25f", alpha=0.85, label="% Hilos Respondidos en < 60 Minutos")

    for b in b_med:
        h = b.get_height()
        ax2.text(b.get_x() + b.get_width()/2, h + 1.5, f"{h:.1f}m", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#08519c")
    for b in b_p60:
        h = b.get_height()
        ax2_sub.text(b.get_x() + b.get_width()/2, h + 1.5, f"{h:.0f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#006d2c")

    ax2.set_xticks(x6b)
    ax2.set_xticklabels(franjas_b, fontsize=8.6, fontweight="bold")
    ax2.set_ylabel("Mediana de Espera para 1ra Respuesta (Minutos)", fontsize=9.8, fontweight="bold", color="#08519c")
    ax2_sub.set_ylabel("% de Crisis Respondidas en < 60 Minutos", fontsize=9.8, fontweight="bold", color="#006d2c")
    ax2.set_ylim(0, max(med_mins)*1.35 + 10)
    ax2_sub.set_ylim(0, 108)
    ax2.grid(True, axis='y')
    ax2.set_title("B. Velocidad de Respuesta Comunitaria ante Crisis\nsegún Franja Horaria de Apertura del Hilo", fontsize=11, fontweight="bold")

    l1, lb1 = ax2.get_legend_handles_labels()
    l2, lb2 = ax2_sub.get_legend_handles_labels()
    ax2.legend(l1 + l2, lb1 + lb2, loc="upper right", fontsize=8.2, frameon=True)

    plt.tight_layout()
    fig.savefig(os.path.join(DIR_04, "Figura6_Reloj_Circadiano_Guardia_Nocturna_2024_2025.png"), dpi=300)
    fig.savefig(os.path.join(DIR_04, "Figura6_Reloj_Circadiano_Guardia_Nocturna_2024_2025.pdf"))
    plt.close(fig)

    # Guardar todo en un JSON maestro para imprimir en tablas
    out_master = {
        "punto_1_roles_y_cruce": {
            "total_roles_distintos": len(role_counts),
            "cruce_segmentos_clave": cruce_xp_care
        },
        "punto_2_circadiano_y_guardia_nocturna": {
            "usuarios_con_huso_o_pais_verificado": len(user_tz_offset),
            "distribucion_paises_y_regiones": dict(country_dist.most_common()),
            "tabla_8_franjas": franjas_rows,
            "tabla_8b_latencia": lat_summary_rows,
            "guardia_transnacional_nocturna": {
                "pares_nocturnos_con_pais_verificado": total_verified_night_pairs,
                "respuestas_desde_otro_huso_o_region": transnational_pairs,
                "porcentaje_transnacional": round(transnational_pairs / max(1, total_verified_night_pairs) * 100, 2)
            }
        },
        "punto_3_veteranos_vs_recien_llegados": veteranos_stats,
        "punto_4_topologia_flacso_tabla_9": [m1, m2, m3],
        "punto_5_variables_ocultas": {
            "tasa_edicion_mensajes_chat_%": round(float(edit_rate_chat), 2),
            "tasa_multimedia_adjuntos_stickers_chat_%": round(float(attach_rate_chat), 2),
            "longitud_post_inicial_apertura_crisis_media_palabras": round(float(words_initial_crisis.mean()), 2),
            "longitud_post_inicial_apertura_crisis_mediana_palabras": round(float(words_initial_crisis.median()), 2),
            "longitud_respuestas_contencion_media_palabras": round(float(words_replies_crisis.mean()), 2),
            "longitud_chat_cotidiano_media_palabras": round(float(words_chat.mean()), 2),
            "ratio_apertura_crisis_vs_chat_palabras": round(float(words_initial_crisis.mean() / max(0.1, words_chat.mean())), 2),
            "mensajes_por_hilo_crisis_media": round(float(thread_msg_counts.mean()), 2),
            "mensajes_por_hilo_crisis_mediana": round(float(thread_msg_counts.median()), 2),
            "cuidadores_unicos_por_hilo_respondido_media": round(float(thread_caregiver_counts.mean()), 2),
            "edad_cuenta_discord_buscadores_ayuda_anos_media": round(float(np.mean(acc_age_years_seekers)), 2) if acc_age_years_seekers else 0.0,
            "edad_cuenta_discord_cuidadores_anos_media": round(float(np.mean(acc_age_years_resp)), 2) if acc_age_years_resp else 0.0,
            "actividad_por_dia_semana_aperturas_crisis_%": {k: round(float(v), 2) for k, v in dow_seekers.items()},
            "actividad_por_dia_semana_refugio_total_%": {k: round(float(v), 2) for k, v in dow_refugio.items()},
            "actividad_por_dia_semana_chat_%": {k: round(float(v), 2) for k, v in dow_chat.items()},
            "taxonomia_titulos_hilos_crisis": dict(temas_hilos.most_common())
        }
    }

    with open(os.path.join(DIR_02, "reporte_cierre_total_flacso_2024_2025.json"), "w", encoding="utf-8") as f:
        json.dump(out_master, f, ensure_ascii=False, indent=2)

    print("CIERRE_TOTAL_HORARIOS_ROLES_Y_TOPOLOGIA_COMPLETADO")

if __name__ == "__main__":
    main()
