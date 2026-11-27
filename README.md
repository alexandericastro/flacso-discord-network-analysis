# Reproducibility Suite: Peer Support & Network Dynamics on Discord (2024–2025)

**Author:** Jaime Alexander Imbaquingo Castro (Alexander Imbaquingo)  
**Institution:** FLACSO Ecuador (Facultad Latinoamericana de Ciencias Sociales)  
**Program:** Especialización en Política, Análisis de Redes y Big Data  

---

## 1. Overview & Research Scope

This repository provides the open-science replication package, high-resolution figures, summary tables, and topological network metrics for the empirical thesis investigating peer emotional support dynamics within a large-scale youth Discord community.

### Key Empirical Findings
- **Observed Volume:** 206,734 everyday conversational messages and 9,472 emotional refuge interactions analyzed across 104 continuous weeks ($N = 2,694$ active users).
- **Participation Inequality:** Daily conversation exhibits an extreme concentration with a **Gini coefficient of 0.9245** (Top 1% generated 52.04%, Top 5% generated 82.25%, and Top 10% generated 90.65% of total volume).
- **The Everyday Paradox:** The top 10% daily conversational core sustained **70.56%** of replies in crisis support threads, disproving isolation between casual chatting and peer support.
- **Pay-It-Forward & Retention:** Users receiving peer support exhibited a post-crisis active retention of **59.4 days** (vs. 27.8 days for unassisted baselines, a 2.14x increase). 29.2% of pure recipients transitioned into providing support to other peers.
- **Affective Regulation:** Crisis threads demonstrated a **2.35x upward emotional regulation ratio**, with acute distress expressions dropping by **-49.77 percentage points** ($p < 0.001$).

---

## 2. Ethical Data Governance & Anonymization

In strict adherence to ethical research protocols and computational social science standards:
1. **Irreversible Cryptographic Hashing:** All user IDs, channel IDs, and message identifiers have been irreversibly mapped via salted SHA-256 tokens (`U_{hash}`).
2. **Zero PII Exposure:** No usernames, real names, avatars, personal phone numbers, or private URLs are retained or published.
3. **Aggregated Topology:** Network graphs and adjacency structures are distributed in edge-list and aggregated topological matrices without raw chat transcripts.

---

## 3. Directory Layout

```text
├── figures/                # 300 DPI PNG and Vector PDF visualizations (Fig 1 to 6)
├── tables/
│   ├── csv/                # Raw empirical tables (Tables 1 through 12)
│   ├── latex/              # Publication-ready LaTeX tables
│   └── markdown/           # Human-readable markdown tables
├── scripts/                # Python scripts for topological and statistical replication
├── requirements.txt        # Python package dependencies
├── CITATION.cff            # Academic citation metadata
└── LICENSE                 # MIT License
```

---

## 4. Replication Instructions

### Prerequisites
Clone the repository and install the verified environment:
```bash
git clone https://github.com/alexandericastro/flacso-discord-network-analysis.git
cd flacso-discord-network-analysis
pip install -r requirements.txt
```

### Reproducing Network Metrics & Figures
To regenerate topological calculations (Z-score against null models, degree distribution, and circadian distributions):
```bash
python scripts/cierre_total_horarios_y_topologia_flacso.py
```

---

## 5. Citation

```bibtex
@misc{imbaquingo2026discord,
  author       = {Imbaquingo Castro, Jaime Alexander},
  title        = {Reproducibility Suite: Peer Support and Network Dynamics on Discord (2024-2025)},
  year         = {2026},
  publisher    = {GitHub},
  howpublished = {\url{https://github.com/alexandericastro/flacso-discord-network-analysis}},
  institution  = {FLACSO Ecuador}
}
```

---

## 6. License
Distributed under the MIT License. Data summaries and aggregated indicators are made available for academic peer review and scientific verification.
