### Métricas Topológicas Comparadas de las 3 Redes Multicapa y Test de Permutación contra Modelo Nulo (2024-2025)

| Metrica_Topologica | Nodos_N | Aristas_Unicas_E | Peso_Total_Interacciones_W | Grado_Medio_<k> | Densidad | Reciprocidad_Diadica | Clustering_Promedio | Asortatividad_Grado_r | Modularidad_Louvain_Q_(Comunidades) | Componente_Gigante_Debil_WCC | Componente_Gigante_Fuerte_SCC | K_Core_Maximo_kmax | Test_Permutacion_1000_Sims_Nulo |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Red 1: Grafo Cotidiano Explícito (#chat reply + @mención) | 1877 | 8925 | 57123 | 9.51 | 0.00253 | 63.98% | 0.4117 | -0.332 | 0.4613 (19 com.) | 1861 (99.1%) | 906 (48.3%) | 18 | Obs=54.6% vs Nulo=4.6% (Z=9.52, p<0.001) |
| Red 2: Grafo de Contención en Foros (Cuidador -> En Crisis) | 371 | 540 | 3583 | 2.91 | 0.00393 | 2.96% | 0.0614 | -0.5242 | 0.5193 (7 com.) | 371 (100.0%) | 15 (4.0%) | 4 | Obs=54.6% vs Nulo=4.6% (Z=9.52, p<0.001) |
| Red 3: Grafo de Apoyo Silencioso (Reacciones Emoji Refugio) | 241 | 645 | 1054 | 5.35 | 0.01115 | 8.06% | 0.5389 | -0.4304 | 0.3253 (8 com.) | 237 (98.3%) | 36 (14.9%) | 7 | Obs=54.6% vs Nulo=4.6% (Z=9.52, p<0.001) |
