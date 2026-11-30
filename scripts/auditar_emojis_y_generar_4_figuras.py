import os
import sys
import json
import hashlib
import asyncio
from collections import Counter, defaultdict
import numpy as np
import pandas as pd
import discord
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

TOKEN = os.getenv("DISCORD_BOT_TOKEN", "YOUR_DISCORD_BOT_TOKEN_HERE")
GUILD_ID = 934856329317736490
SALT = "BIVEC_Q1_TESINA_2024_2025_SALT"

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

def classify_emoji(em: str) -> str:
    em_clean = em.strip()
    em_low = em_clean.lower()
    # 1. Hostilidad / Burla / Desprecio
    hostiles = {"🤡", "🤮", "🤢", "🖕", "💩", "👎"}
    if any(h in em_clean for h in hostiles):
        return "5_Hostil_o_Burla"

    # 2. Empatía / Tristeza compartida / Acompañamiento vulnerable
    empatia_sub = [
        "🥺", "😢", "😭", "😔", "😞", "😟", "😥", "😰", "💔", "🙏", "🕯", "🕊", "😦", "✝",
        "sad", "cry", "tears", "pray", "lloron", "aaaa"
    ]
    if any(e in em_low for e in empatia_sub):
        return "3_Empatia_Tristeza_Compartida"

    # 3. Afecto / Abrazo / Corazón / Cariño / Cuidado
    afecto_sub = [
        "❤", "🩷", "🧡", "💛", "💚", "💙", "🩵", "💜", "🖤", "🩶", "🤍", "🤎",
        "💖", "💗", "💓", "💞", "💕", "💘", "💝", "💟", "❣️", "🫂", "🫶", "🫰",
        "🥰", "😍", "😘", "🦦", "🐱", "🐾", "🌸", "🌷", "🌹", "🌺", "🌻", "🌼", "💐", "🪷", "💌",
        "heart", "hug", "love", "abrazo", "corazon", "cariño", "beso", "wuv", "uwu", "owo",
        "bandage", "sweetbunny", "gato"
    ]
    # Nota: tt_clapCat_OwO es aplauso/ánimo pero también ternura; lo clasificamos en Ánimo/Celebración o Afecto.
    if "clapcat" in em_low:
        return "2_Animo_Fuerza_Validacion_Positiva"
    if any(a in em_low for a in afecto_sub):
        return "1_Afecto_Abrazo_Corazon"

    # 4. Ánimo / Fuerza / Validación positiva / Celebración / Bienvenida
    animo_sub = [
        "⭐", "🌟", "✨", "💫", "💪", "🙌", "👏", "👍", "👌", "🔥", "🎉", "🎊", "🎂", "🎈", "☀️", "🌞",
        "🌱", "🍀", "🌿", "🍃", "🫡", "💯", "🏆", "🥇", "✅", "☑️", "🆙", "👆", "👋", "🙋",
        "😎", "😊", "🙂", "😁", "😄", "🥳", "🤩", "😇", "☺️", "🌈", "🦋", "💡", "🧠", "👑", "☄",
        "star", "fire", "clap", "check", "ok", "up", "fiesta", "jump", "blurplejoin",
        "happy", "salute", "aplausos", "royal", "sparkles"
    ]
    if any(an in em_low for an in animo_sub):
        return "2_Animo_Fuerza_Validacion_Positiva"

    return "4_Otros_Expresivos_Cotidianos"

async def fetch_missing_reactors(df_ref_react, existing_map):
    # Identificar mensajes con reacciones que no están en existing_map
    missing_rows = []
    for _, r in df_ref_react.iterrows():
        mid = str(r["message_id"]).strip()
        if mid not in existing_map and not mid.startswith("HIST_"):
            missing_rows.append(r)

    if not missing_rows:
        print("Todos los mensajes con reacciones ya tienen reactor_user_ids mapeados.")
        return existing_map

    print(f"Consultando Discord en vivo para obtener los reactor_user_ids exactos de {len(missing_rows)} mensajes con reacciones...")
    intents = discord.Intents.default()
    intents.guilds = True
    intents.members = True
    intents.message_content = True
    client = discord.Client(intents=intents)

    @client.event
    async def on_ready():
        try:
            guild = client.get_guild(GUILD_ID)
            # Agrupar por thread_id (si existe) o channel_id
            by_target = defaultdict(list)
            for r in missing_rows:
                tid = str(r.get("thread_id", "")).strip().replace(".0", "")
                cid = str(r.get("channel_id_str", "")).strip().replace(".0", "")
                target_id = int(tid) if (tid and tid != "nan" and tid.isdigit()) else int(cid)
                by_target[target_id].append(int(str(r["message_id"]).strip()))

            fetched_count = 0
            for target_id, msg_ids in by_target.items():
                ch_or_th = guild.get_channel_or_thread(target_id)
                if ch_or_th is None:
                    try:
                        ch_or_th = await client.fetch_channel(target_id)
                    except Exception:
                        continue
                for mid in msg_ids:
                    try:
                        msg = await ch_or_th.fetch_message(mid)
                        r_entries = []
                        for react in msg.reactions:
                            em_str = str(react.emoji)
                            users = [str(u.id) async for u in react.users() if not u.bot]
                            if users:
                                r_entries.append(f"{em_str}:{','.join(users)}")
                        existing_map[str(mid)] = "|".join(r_entries)
                        fetched_count += 1
                    except Exception:
                        pass
            print(f"Recuperados reactor_user_ids en vivo de {fetched_count}/{len(missing_rows)} mensajes.")
        finally:
            await client.close()

    await client.start(TOKEN)
    return existing_map

def main():
    df_ref = pd.read_csv(os.path.join(DIR_02, "Macro_Ecosistema_Refugio_y_Contencion_2024_2025.csv"), low_memory=False)
    df_cot = pd.read_csv(os.path.join(DIR_02, "Macro_Espacio_Cotidiano_Social_2024_2025.csv"), low_memory=False)
    df_censo = pd.read_csv(os.path.join(DIR_01, "censo_miembros_servidor.csv"), low_memory=False)
    bot_ids = set(df_censo[df_censo["is_bot"].astype(str).str.lower() == "true"]["user_id"].astype(str).str.strip())

    # Cargar reactor_user_ids ya descargados en raw_apoyo, raw_desahogo, raw_gratitud
    existing_reactor_map = {}
    cache_path = os.path.join(DIR_01, "cache_reactor_user_ids_refugio.json")
    if os.path.exists(cache_path):
        with open(cache_path, "r", encoding="utf-8") as f:
            existing_reactor_map = json.load(f)

    for raw_fn in ["raw_apoyo.csv", "raw_desahogo.csv", "raw_gratitud.csv"]:
        p = os.path.join(DIR_01, raw_fn)
        if os.path.exists(p):
            d = pd.read_csv(p, low_memory=False)
            if "reactor_user_ids" in d.columns:
                sub = d[d["reactor_user_ids"].notna() & (d["reactor_user_ids"].astype(str) != "") & (d["reactor_user_ids"].astype(str) != "nan")]
                for _, r in sub.iterrows():
                    mid = str(r["message_id"]).strip()
                    if mid not in existing_reactor_map:
                        existing_reactor_map[mid] = str(r["reactor_user_ids"]).strip()

    df_ref["reactions_total_count_num"] = df_ref["reactions_total_count"].fillna(0).astype(float).astype(int)
    df_ref_react = df_ref[df_ref["reactions_total_count_num"] > 0].copy()

    # Consultar los que falten en Discord solo si cache no existe aún
    if len(existing_reactor_map) < 300:
        existing_reactor_map = asyncio.run(fetch_missing_reactors(df_ref_react, existing_reactor_map))
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(existing_reactor_map, f, ensure_ascii=False, indent=2)

    # =========================================================================
    # 1. AUDITORÍA DE LOS EMOJIS Y REACCIONES EN EL REFUGIO (2024-2025)
    # =========================================================================
    emoji_counter = Counter()
    category_counter = Counter()
    hostile_inspect = []

    for _, r in df_ref_react.iterrows():
        summ = str(r.get("reactions_summary", "")).strip()
        if not summ or summ == "nan":
            continue
        for item in summ.split("|"):
            if ":" in item:
                em, cnt_s = item.rsplit(":", 1)
                try:
                    c = int(float(cnt_s))
                except ValueError:
                    c = 1
                em_clean = em.strip()
                emoji_counter[em_clean] += c
                cat = classify_emoji(em_clean)
                category_counter[cat] += c
                if cat == "5_Hostil_o_Burla":
                    hostile_inspect.append({
                        "channel_name": r["channel_name"],
                        "emoji": em_clean,
                        "count": c,
                        "message_id": r["message_id"]
                    })

    total_reactions_counted = sum(emoji_counter.values())
    top15_emojis = []
    for rank, (em, cnt) in enumerate(emoji_counter.most_common(15), 1):
        top15_emojis.append({
            "Rank": rank,
            "Emoji": em,
            "Categoria_Afectiva": classify_emoji(em),
            "Cantidad": cnt,
            "Porcentaje": round(cnt / total_reactions_counted * 100, 2)
        })

    # Analizar usuarios únicos que reaccionaron y Observadores Silenciosos
    # Escritores por canal y escritores globales en el refugio
    writers_by_channel = defaultdict(set)
    all_refuge_writers = set(df_ref["user_hash"].unique())
    for _, r in df_ref.iterrows():
        writers_by_channel[str(r["channel_id_str"]).strip()].add(r["user_hash"])

    all_reactors_hashes = set()
    reactors_by_channel = defaultdict(set)
    directed_reaction_edges = []

    for _, r in df_ref_react.iterrows():
        mid = str(r["message_id"]).strip()
        cid = str(r["channel_id_str"]).strip()
        ch_name = r["channel_name"]
        author_h = r["user_hash"]
        r_str = existing_reactor_map.get(mid, "")
        if not r_str or r_str == "nan":
            continue
        # Formato en raw_apoyo/gratitud/desahogo: puede ser "emoji:uid1,uid2|emoji2:uid3" o "uid1|uid2"
        for part in r_str.split("|"):
            part = part.strip()
            if not part:
                continue
            if ":" in part:
                em_p, uids_p = part.rsplit(":", 1)
                uid_list = [u.strip() for u in uids_p.split(",") if u.strip()]
            else:
                em_p = "reaction"
                uid_list = [u.strip() for u in part.split(",") if u.strip()]
            for uid in uid_list:
                if uid in bot_ids or not uid.isdigit():
                    continue
                rh = make_user_hash(uid)
                all_reactors_hashes.add(rh)
                reactors_by_channel[cid].add(rh)
                if rh != author_h:
                    directed_reaction_edges.append({
                        "reactor_hash": rh,
                        "receiver_hash": author_h,
                        "channel_id": cid,
                        "channel_name": ch_name,
                        "emoji": em_p
                    })

    # Observadores silenciosos a nivel de canal: dieron reacción en un canal de refugio donde NUNCA escribieron texto
    silent_in_at_least_one_channel = set()
    silent_channel_pairs = 0
    total_reactor_channel_pairs = 0
    for cid, r_set in reactors_by_channel.items():
        w_set = writers_by_channel[cid]
        for rh in r_set:
            total_reactor_channel_pairs += 1
            if rh not in w_set:
                silent_in_at_least_one_channel.add(rh)
                silent_channel_pairs += 1

    # Observadores silenciosos puros de todo el ecosistema de refugio: dieron reacción en el refugio pero NUNCA escribieron en ningún canal de refugio
    silent_global_refuge = all_reactors_hashes - all_refuge_writers

    # Guardar aristas dirigidas de reacciones
    df_dir_react = pd.DataFrame(directed_reaction_edges)
    if not df_dir_react.empty:
        df_dir_react_grp = (
            df_dir_react.groupby(["reactor_hash", "receiver_hash", "channel_name"])
            .size()
            .reset_index(name="num_reacciones")
            .sort_values("num_reacciones", ascending=False)
        )
        df_dir_react_grp.to_csv(os.path.join(DIR_03, "aristas_dirigidas_reacciones_refugio.csv"), index=False, encoding="utf-8")

    audit_results = {
        "total_mensajes_con_reaccion_2024_2025": len(df_ref_react),
        "total_reacciones_contabilizadas": total_reactions_counted,
        "total_tipos_emojis_distintos": len(emoji_counter),
        "top_15_emojis": top15_emojis,
        "clasificacion_afectiva": {
            k: {
                "cantidad": v,
                "porcentaje": round(v / total_reactions_counted * 100, 2)
            }
            for k, v in sorted(category_counter.items())
        },
        "inspeccion_hostiles": hostile_inspect,
        "usuarios_reacciones_y_observadores_silenciosos": {
            "usuarios_unicos_que_dieron_reaccion_en_refugio": len(all_reactors_hashes),
            "observadores_silenciosos_en_el_canal_donde_reaccionaron_n": len(silent_in_at_least_one_channel),
            "observadores_silenciosos_en_el_canal_donde_reaccionaron_pct": round(len(silent_in_at_least_one_channel) / max(1, len(all_reactors_hashes)) * 100, 2),
            "pares_usuario_canal_silenciosos": f"{silent_channel_pairs}/{total_reactor_channel_pairs} ({round(silent_channel_pairs / max(1, total_reactor_channel_pairs) * 100, 2)}%)",
            "observadores_silenciosos_globales_nunca_escribieron_en_ningun_canal_refugio_n": len(silent_global_refuge),
            "observadores_silenciosos_globales_pct": round(len(silent_global_refuge) / max(1, len(all_reactors_hashes)) * 100, 2),
            "total_aristas_dirigidas_reaccion_distintas": len(df_dir_react_grp) if not df_dir_react.empty else 0
        }
    }

    with open(os.path.join(DIR_02, "auditoria_emojis_refugio_2024_2025.json"), "w", encoding="utf-8") as f:
        json.dump(audit_results, f, ensure_ascii=False, indent=2)

    pd.DataFrame(top15_emojis).to_csv(os.path.join(DIR_04, "Tabla7_Top15_Emojis_Refugio_2024_2025.csv"), index=False, encoding="utf-8-sig")

    # =========================================================================
    # 2. GENERACIÓN DE LAS 4 FIGURAS MAESTRAS EXACTAS EN 04_Tablas_y_Figuras_Tesina/
    # =========================================================================
    plt.rcParams['font.sans-serif'] = 'DejaVu Sans'
    plt.rcParams['axes.edgecolor'] = '#333333'
    plt.rcParams['axes.linewidth'] = 0.9
    plt.rcParams['grid.alpha'] = 0.28
    plt.rcParams['grid.linestyle'] = '--'

    # -------------------------------------------------------------------------
    # FIGURA 1: Figura1_Curva_Lorenz_y_Gini_Cotidiano.png
    # -------------------------------------------------------------------------
    print("Generando Figura1_Curva_Lorenz_y_Gini_Cotidiano.png...")
    fig, ax = plt.subplots(figsize=(8.8, 6.4))
    cot_counts = df_cot.groupby("user_hash").size().sort_values(ascending=True).values
    n_u = len(cot_counts)
    cum_users = np.linspace(0, 100, n_u + 1)
    cum_msgs = np.concatenate([[0], np.cumsum(cot_counts) / cot_counts.sum() * 100])

    ax.plot(cum_users, cum_msgs, color="#1f4e78", lw=3.0, label="Curva de Lorenz Real — Espacio Cotidiano (Gini = 0.9245)")
    ax.plot([0, 100], [0, 100], color="#777777", linestyle="--", lw=1.6, label="Línea de Equidad Absoluta (Gini = 0.0000)")
    ax.fill_between(cum_users, cum_msgs, cum_users, color="#1f4e78", alpha=0.13, label="Área de Concentración de Gini")

    pts = [
        (90.0, 100 - 90.65, "Top 10% Cotidiano (270 usuarios)\nconcentra el 90.65% de los mensajes", (42, 18)),
        (95.0, 100 - 82.25, "Top 5% Cotidiano (135 usuarios)\nconcentra el 82.25% de los mensajes", (44, 38)),
        (99.0, 100 - 52.04, "Top 1% Microélite (27 usuarios)\nconcentra el 52.04% de los mensajes", (46, 62))
    ]
    for px, py, txt, xytext in pts:
        ax.scatter([px], [py], color="#d95f02", zorder=6, s=55)
        ax.annotate(txt, xy=(px, py), xytext=xytext,
                    arrowprops=dict(arrowstyle="->", color="#d95f02", lw=1.5),
                    fontsize=9.5, fontweight="bold", color="#222222",
                    bbox=dict(boxstyle="round,pad=0.3", fc="#fff8eb", ec="#d95f02", lw=1.0))

    ax.set_title("Figura 1. Hiper-Concentración de la Participación en el Espacio Cotidiano\n(N = 2,694 Usuarios Humanos Activos | 206,734 Mensajes | Índice de Gini = 0.9245)", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Porcentaje Acumulado de Usuarios del Espacio Cotidiano (%)", fontsize=10.5, fontweight="bold")
    ax.set_ylabel("Porcentaje Acumulado del Volumen de Mensajes (%)", fontsize=10.5, fontweight="bold")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.grid(True)
    ax.legend(loc="upper left", frameon=True, fontsize=9.5)

    plt.tight_layout()
    fig.savefig(os.path.join(DIR_04, "Figura1_Curva_Lorenz_y_Gini_Cotidiano.png"), dpi=300)
    fig.savefig(os.path.join(DIR_04, "Figura1_Curva_Lorenz_y_Gini_Cotidiano.pdf"))
    plt.close(fig)

    # -------------------------------------------------------------------------
    # FIGURA 2: Figura2_Paradoja_Cotidianidad_Sostenimiento_Refugio.png
    # -------------------------------------------------------------------------
    print("Generando Figura2_Paradoja_Cotidianidad_Sostenimiento_Refugio.png...")
    fig, ax = plt.subplots(figsize=(10.2, 6.4))
    categories = [
        "1. Respuestas Directas en\nForos de Crisis (n = 3,583)\n[Spearman ρ = 0.228, p = 4.2e-33]",
        "2. Contención Ampliada:\nForos + Diálogo (n = 5,723)\n[Spearman ρ = 0.270, p = 2.3e-46]",
        "3. Los 22 Canales Humanos\nde Refugio Completos (n = 8,416)\n[Spearman ρ = 0.331, p = 8.2e-70]",
        "4. Control Sin Staff: Solo Pares\nOrgánicos en Foros (n = 2,993)\n[Spearman ρ = 0.219, p = 4.7e-30]"
    ]
    top1_shares = [42.42, 33.79, 29.37, 26.86]
    top5_shares = [61.93, 56.32, 52.02, 54.53]
    top10_shares = [70.56, 69.51, 63.64, 64.75]

    x2 = np.arange(len(categories))
    w = 0.25
    b1 = ax.bar(x2 - w, top1_shares, width=w, color="#08519c", label="Sostenido por el Top 1% Cotidiano (27 usuarios)")
    b2 = ax.bar(x2, top5_shares, width=w, color="#3182bd", label="Sostenido por el Top 5% Cotidiano (135 usuarios)")
    b3 = ax.bar(x2 + w, top10_shares, width=w, color="#6baed6", label="Sostenido por el Top 10% Cotidiano (270 usuarios)")

    for bars in [b1, b2, b3]:
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2, h + 1.0, f"{h:.1f}%", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#111111")

    ax.axhline(50, color="#b30000", linestyle=":", linewidth=1.3, label="Umbral de Mayoría Absoluta del Cuidado (50%)")
    ax.set_xticks(x2)
    ax.set_xticklabels(categories, fontsize=9.2, fontweight="bold")
    ax.set_ylabel("Porcentaje del Cuidado y Contención Sostenido (%)", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, 84)
    ax.grid(True, axis='y')
    ax.set_title("Figura 2. La Paradoja de la Cotidianidad: Sostenimiento del Refugio Emocional\npor la Microélite Conversacional de #chat (Corte Oficial 2024–2025)", fontsize=12, fontweight="bold", pad=12)
    ax.legend(loc="upper right", frameon=True, fontsize=9.2)

    plt.tight_layout()
    fig.savefig(os.path.join(DIR_04, "Figura2_Paradoja_Cotidianidad_Sostenimiento_Refugio.png"), dpi=300)
    fig.savefig(os.path.join(DIR_04, "Figura2_Paradoja_Cotidianidad_Sostenimiento_Refugio.pdf"))
    plt.close(fig)

    # -------------------------------------------------------------------------
    # FIGURA 3: Figura3_Ciclo_Reproduccion_Cuidado_PayItForward.png
    # -------------------------------------------------------------------------
    print("Generando Figura3_Ciclo_Reproduccion_Cuidado_PayItForward.png...")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 5.8), gridspec_kw={'width_ratios': [1.05, 1.15]})

    # Panel A: Permanencia media en días (59.4 vs 27.8) y Retención >24h (65.2% vs 52.0%)
    grupos = ["Creadores de Hilos CON\nRespuesta Comunitaria\n(n = 115 | 82.1%)", "Creadores de Hilos Huérfanos\nSIN Respuesta (0 resp.)\n(n = 25 | 17.9%)"]
    dias_perm = [59.4, 27.8]
    ret_24h = [65.22, 52.00]

    x3a = np.arange(len(grupos))
    w3a = 0.34
    bars_d = ax1.bar(x3a - w3a/2, dias_perm, width=w3a, color="#1f4e78", label="Permanencia Media Activa (Días)")
    bars_r = ax1.bar(x3a + w3a/2, ret_24h, width=w3a, color="#2b8cbe", label="Retención en Comunidad >24h Post-Crisis (%)")

    for b in bars_d:
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width()/2, h + 1.2, f"{h:.1f} días", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color="#1f4e78")
    for b in bars_r:
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width()/2, h + 1.2, f"{h:.1f}%", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color="#08519c")

    ax1.annotate("2.14x más tiempo de\nvida comunitaria", xy=(0 - w3a/2, 59.4), xytext=(0.15, 68),
                 arrowprops=dict(arrowstyle="->", color="#b30000", lw=1.6),
                 fontsize=9.2, fontweight="bold", color="#b30000",
                 bbox=dict(boxstyle="round,pad=0.28", fc="#fff5f0", ec="#b30000"))

    ax1.set_xticks(x3a)
    ax1.set_xticklabels(grupos, fontsize=9.5, fontweight="bold")
    ax1.set_ylabel("Días de Permanencia / Porcentaje de Retención (%)", fontsize=10, fontweight="bold")
    ax1.set_ylim(0, 78)
    ax1.grid(True, axis='y')
    ax1.set_title("A. Efecto de la Respuesta Comunitaria en la Retención\n(59.4 vs. 27.8 días de permanencia tras abrir hilo de crisis)", fontsize=11, fontweight="bold")
    ax1.legend(loc="upper right", frameon=True, fontsize=8.8)

    # Panel B: Conversión en Cuidadores (Pay-it-Forward 39.1% - 40.9%) y Horizontalidad (83.5% - 88.7% Pares Orgánicos)
    indicadores_b = [
        "Conversión Pay-it-Forward\nen Foros (t_resp > t_crisis)",
        "Conversión Pay-it-Forward\nen Todo el Refugio",
        "Rol Dual Global\n(Receptor y Cuidador)",
        "Cuidado por Pares Orgánicos\nSin Rol de Staff (Foros)",
        "Cuidado por Pares Orgánicos\nSin Rol de Staff (22 Canales)"
    ]
    vals_b = [39.13, 40.87, 47.86, 83.53, 88.70]
    cols_b = ["#2ca25f", "#2ca25f", "#41ab5d", "#006d2c", "#00441b"]

    y3b = np.arange(len(indicadores_b))
    bars_b = ax2.barh(y3b, vals_b, height=0.55, color=cols_b)
    for b in bars_b:
        w_val = b.get_width()
        ax2.text(w_val + 1.2, b.get_y() + b.get_height()/2, f"{w_val:.2f}%", ha="left", va="center", fontsize=9.2, fontweight="bold", color="#111111")

    ax2.set_yticks(y3b)
    ax2.set_yticklabels(indicadores_b, fontsize=9.0, fontweight="bold")
    ax2.invert_yaxis()
    ax2.set_xlabel("Porcentaje de Usuarios / Respuestas de Cuidado (%)", fontsize=10, fontweight="bold")
    ax2.set_xlim(0, 104)
    ax2.grid(True, axis='x')
    ax2.set_title("B. Reproducción Social del Cuidado (Pay-it-Forward)\ny Horizontalidad entre Pares vs. Staff (2024–2025)", fontsize=11, fontweight="bold")

    plt.tight_layout()
    fig.savefig(os.path.join(DIR_04, "Figura3_Ciclo_Reproduccion_Cuidado_PayItForward.png"), dpi=300)
    fig.savefig(os.path.join(DIR_04, "Figura3_Ciclo_Reproduccion_Cuidado_PayItForward.pdf"))
    plt.close(fig)

    # -------------------------------------------------------------------------
    # FIGURA 4: Figura4_Ecologia_Refugio_Humanos_vs_IA_y_Emojis.png
    # -------------------------------------------------------------------------
    print("Generando Figura4_Ecologia_Refugio_Humanos_vs_IA_y_Emojis.png...")
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(15.2, 5.6), gridspec_kw={'width_ratios': [1.05, 1.25, 1.15]})

    # Panel A: Distribución de Usuarios entre Canales Humanos, IA y Observadores Silenciosos Emoji
    u_cats = [
        "Solo Canales\nHumanos (Texto)\n(n = 666 | 88.6%)",
        "Híbridos:\nHumanos + IA\n(n = 71 | 9.4%)",
        "Exclusivos\nSolo IA\n(n = 15 | 2.0%)",
        f"Apoyo Emoji\nSilencioso en Canal\n(n = {len(silent_in_at_least_one_channel)} de {len(all_reactors_hashes)})"
    ]
    u_vals = [666, 71, 15, len(silent_in_at_least_one_channel)]
    u_cols = ["#2b8cbe", "#7b3294", "#fdb863", "#e34a33"]

    x4a = np.arange(len(u_cats))
    b4a = ax1.bar(x4a, u_vals, width=0.55, color=u_cols)
    for b in b4a:
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width()/2, h + 12, f"n = {int(h)}", ha="center", va="bottom", fontsize=8.8, fontweight="bold")
    ax1.set_xticks(x4a)
    ax1.set_xticklabels(u_cats, fontsize=8.4, fontweight="bold")
    ax1.set_ylabel("Número de Usuarios Únicos", fontsize=9.8, fontweight="bold")
    ax1.set_ylim(0, 760)
    ax1.grid(True, axis='y')
    ax1.set_title("A. Distribución de Usuarios por Modalidad\n(752 Escritores + Observadores Silenciosos)", fontsize=10.5, fontweight="bold")

    # Panel B: Extensión en palabras (30.1 vs 15.7) y Marcadores Afectivos
    espacios_b = [
        "Foro #apoyo\n(2,888 msgs)",
        "Foros #desahogo\n(1,773 msgs)",
        "Canales IA\n(1,055 msgs)",
        "#gratitud\n(437 msgs)",
        "#en-confianza\n(1,269 msgs)"
    ]
    palabras_m = [30.08, 28.22, 15.67, 11.21, 7.69]
    vuln_m = [21.75, 27.75, 16.02, 5.72, 7.96]
    refl_m = [24.62, 23.35, 15.07, 16.25, 10.01]

    x4b = np.arange(len(espacios_b))
    wb = 0.25
    bw1 = ax2.bar(x4b - wb, palabras_m, width=wb, color="#1f4e78", label="Palabras/Mensaje (Media)")
    bw2 = ax2.bar(x4b, vuln_m, width=wb, color="#d95f02", label="% Léxico Vulnerabilidad")
    bw3 = ax2.bar(x4b + wb, refl_m, width=wb, color="#2ca25f", label="% Léxico Reflexivo")

    for b in bw1:
        h = b.get_height()
        ax2.text(b.get_x() + b.get_width()/2, h + 0.6, f"{h:.1f}", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#1f4e78")
    for b in bw2:
        h = b.get_height()
        ax2.text(b.get_x() + b.get_width()/2, h + 0.6, f"{h:.1f}%", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#b34800")

    ax2.set_xticks(x4b)
    ax2.set_xticklabels(espacios_b, fontsize=8.3, fontweight="bold")
    ax2.set_ylabel("Media de Palabras / % de Mensajes", fontsize=9.8, fontweight="bold")
    ax2.set_ylim(0, 35.5)
    ax2.grid(True, axis='y')
    ax2.set_title("B. Extensión Narrativa (30.1 vs. 15.7 pal.)\ny Tono Emocional: Humanos vs. IA", fontsize=10.5, fontweight="bold")
    ax2.legend(loc="upper right", fontsize=8.0, frameon=True)

    # Panel C: Composición Afectiva de las 1,852 Reacciones Silenciosas en el Refugio
    c_animo = category_counter["2_Animo_Fuerza_Validacion_Positiva"]
    c_afecto = category_counter["1_Afecto_Abrazo_Corazon"]
    c_empatia = category_counter["3_Empatia_Tristeza_Compartida"]
    c_otros = category_counter["4_Otros_Expresivos_Cotidianos"]
    c_hostil = category_counter["5_Hostil_o_Burla"]

    cat_names = [
        f"Ánimo / Luz / Celebración\n(Estrella, Aplauso, Fuerza)\n[{c_animo} | {c_animo/total_reactions_counted*100:.1f}%]",
        f"Afecto / Corazón / Abrazo\n(Corazones, Abrazos, Flores)\n[{c_afecto} | {c_afecto/total_reactions_counted*100:.1f}%]",
        f"Otros Expresivos / Humor\nInocuo (Stickers Comunidad)\n[{c_otros} | {c_otros/total_reactions_counted*100:.1f}%]",
        f"Empatía / Tristeza\nCompartida (Vela, Plegaria)\n[{c_empatia} | {c_empatia/total_reactions_counted*100:.1f}%]",
        f"Hostiles / Burla\n(Bullying / Desprecio)\n[{c_hostil} | {c_hostil/total_reactions_counted*100:.2f}%]"
    ]
    cat_pcts = [
        c_animo / total_reactions_counted * 100,
        c_afecto / total_reactions_counted * 100,
        c_otros / total_reactions_counted * 100,
        c_empatia / total_reactions_counted * 100,
        c_hostil / total_reactions_counted * 100
    ]
    cat_cols = ["#f16913", "#df65b0", "#969696", "#6a51a3", "#cccccc"]

    y4c = np.arange(len(cat_names))
    b4c = ax3.barh(y4c, cat_pcts, height=0.55, color=cat_cols)
    for b in b4c:
        w_val = b.get_width()
        ax3.text(w_val + 1.2, b.get_y() + b.get_height()/2, f"{w_val:.1f}%", ha="left", va="center", fontsize=8.8, fontweight="bold")

    ax3.set_yticks(y4c)
    ax3.set_yticklabels(cat_names, fontsize=8.2, fontweight="bold")
    ax3.invert_yaxis()
    ax3.set_xlabel("% del Total de Reacciones en Refugio (N = 1,852)", fontsize=9.5, fontweight="bold")
    ax3.set_xlim(0, 75)
    ax3.grid(True, axis='x')
    ax3.set_title("C. Auditoría de las 1,852 Reacciones Emoji\n(Validación Afectiva vs. 0% Hostilidad)", fontsize=10.5, fontweight="bold")

    plt.tight_layout()
    fig.savefig(os.path.join(DIR_04, "Figura4_Ecologia_Refugio_Humanos_vs_IA_y_Emojis.png"), dpi=300)
    fig.savefig(os.path.join(DIR_04, "Figura4_Ecologia_Refugio_Humanos_vs_IA_y_Emojis.pdf"))
    plt.close(fig)

    print("AUDITORIA_EMOJIS_Y_4_FIGURAS_COMPLETADA")

if __name__ == "__main__":
    main()
