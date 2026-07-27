"""
experimentation.py -- reproduit fidelement la logique metier de demander-eau /
gerer-file-fifo / jirama-remplir-reservoirs (simulation_eau.nls) en Python pur,
pour pouvoir lancer des batteries de scenarios sans dependre d'un runtime
NetLogo. Sert uniquement a l'analyse de sensibilite (le modele de reference
reste le .nls / NetLogo).

Simplifications assumees (documentees, pas cachees) :
- Le trajet d'approche (fd 12+rand(6) puis approche pas a pas) n'est pas
  modelise geometriquement : un menage qui trouve un point avec de l'eau
  rejoint directement la file (ticket-arrivee = tick de la decision). Cela
  ignore quelques ticks de marche, negligeable sur les metriques agregees
  (temps d'attente, taux de service) mais PAS negligeable sur le rendu visuel
  -- raison pour laquelle le NetLogo garde le modele spatial complet.
- meilleur-point-avec-eau (distance reelle) est approxime par : rester a son
  point d'eau attache tant qu'il a de l'eau, sinon prendre l'autre point non
  vide avec le plus haut niveau. C'est une approximation raisonnable puisque
  les menages sont positionnes des la creation sur leur point d'origine.
- Pannes robinet (gerer-pannes-robinet) : incluses avec les memes probabilites
  (2/10000 par tick de tomber en panne, 5/100 par tick de reparation).
"""

import random


def simuler(nb_menages, niveaux_initiaux, capacite_max=1500.0, plafond=40.0, capacite_bidon=20.0,
            proba_panne_defaillance=0.0002, proba_panne_reparation=0.05,
            nb_jours=10, seed=42, refill_probs=(0.70, 0.20, 0.10),
            ticks_entre_remplissages=1440):
    random.seed(seed)
    TICKS_PAR_JOUR = 1440
    total_ticks = TICKS_PAR_JOUR * nb_jours

    reservoirs = []
    for niv in niveaux_initiaux:
        reservoirs.append({
            "capacite_max": capacite_max,
            "niveau": niv,
            "robinet_ouvert": True,
        })

    def horaire_arrivee(tick_ref=0):
        r = random.random()
        if r < 0.40:
            return tick_ref + random.randint(0, 180)
        elif r < 0.75:
            return tick_ref + random.randint(600, 780)
        else:
            return tick_ref + random.randint(180, 600)

    menages = []
    for i in range(nb_menages):
        besoin_total = 20 + (i % 3) * 10
        menages.append({
            "point": i % len(reservoirs),
            "statut": "pas_arrive",
            "arrivee_programmee": horaire_arrivee(),
            "besoin_total": besoin_total,
            "besoin_restant": besoin_total,
            "niveau_patience": 0.3 + (i % 8) * 0.1,
            "patience_ref": 0.3 + (i % 8) * 0.1,
            "ticket": 0,
            "nb_visites": 0,
            "litres_recus": 0.0,       # NOUVEAU : cumul reel recu par CE menage
            "tentatives_ratees": 0,    # NOUVEAU : nb de fois que CE menage a echoue
        })

    files = [[] for _ in reservoirs]  # indices des menages en attente, par point

    stats = {
        "menages_servis": 0,
        "sans_solution": 0,
        "non_servis_impatience": 0,
        "changements_borne": 0,
        "somme_temps_attente": 0,
        "nb_satisfaits": 0,
    }

    def meilleur_point(point_origine):
        if reservoirs[point_origine]["niveau"] > 0 and reservoirs[point_origine]["robinet_ouvert"]:
            return point_origine
        candidats = [j for j, r in enumerate(reservoirs) if r["niveau"] > 0 and r["robinet_ouvert"]]
        if not candidats:
            return None
        return max(candidats, key=lambda j: reservoirs[j]["niveau"])

    for tick in range(total_ticks):
        # remplissage JIRAMA : desormais a une frequence PARAMETRABLE (defaut :
        # une fois par jour, comme le modele NetLogo d'origine ; on peut tester
        # ticks_entre_remplissages=720 pour "deux fois par jour", etc.)
        if tick % ticks_entre_remplissages == 0 and tick > 0:
            for r in reservoirs:
                alea = random.random()
                if alea < refill_probs[0]:
                    r["niveau"] = r["capacite_max"]
                elif alea < refill_probs[0] + refill_probs[1]:
                    r["niveau"] = min(r["capacite_max"], r["niveau"] + r["capacite_max"] * 0.5)
                # sinon : rien (panne de livraison)

        # pannes robinet
        for r in reservoirs:
            if r["robinet_ouvert"]:
                if random.random() < proba_panne_defaillance:
                    r["robinet_ouvert"] = False
            else:
                if random.random() < proba_panne_reparation:
                    r["robinet_ouvert"] = True

        for idx, m in enumerate(menages):
            if m["statut"] == "pas_arrive":
                if tick >= m["arrivee_programmee"]:
                    cible = meilleur_point(m["point"])
                    if cible is None:
                        stats["sans_solution"] += 1
                        m["tentatives_ratees"] += 1
                        m["arrivee_programmee"] = tick + 300 + random.randint(0, 300)
                    else:
                        if cible != m["point"]:
                            stats["changements_borne"] += 1
                        m["point"] = cible
                        m["statut"] = "en_attente"
                        m["ticket"] = tick
                        files[cible].append(idx)

            elif m["statut"] == "en_attente":
                r = reservoirs[m["point"]]
                if r["niveau"] <= 0 or not r["robinet_ouvert"]:
                    if idx in files[m["point"]]:
                        files[m["point"]].remove(idx)
                    cible = meilleur_point(m["point"])
                    if cible is None:
                        m["statut"] = "pas_arrive"
                        stats["sans_solution"] += 1
                        m["tentatives_ratees"] += 1
                        m["arrivee_programmee"] = tick + 300 + random.randint(0, 300)
                    else:
                        stats["changements_borne"] += 1
                        m["point"] = cible
                        m["ticket"] = tick
                        files[cible].append(idx)
                else:
                    m["niveau_patience"] -= 0.001
                    if m["niveau_patience"] <= 0:
                        if idx in files[m["point"]]:
                            files[m["point"]].remove(idx)
                        cible = meilleur_point(m["point"])
                        if cible is None:
                            m["statut"] = "pas_arrive"
                            stats["sans_solution"] += 1
                            m["tentatives_ratees"] += 1
                            m["arrivee_programmee"] = tick + 300 + random.randint(0, 300)
                        else:
                            stats["non_servis_impatience"] += 1
                            stats["changements_borne"] += 1
                            m["point"] = cible
                            m["niveau_patience"] = 0.5
                            m["ticket"] = tick
                            files[cible].append(idx)

        # service FIFO : un seul menage servi par point d'eau et par tick
        for j, r in enumerate(reservoirs):
            if not files[j] or r["niveau"] <= 0 or not r["robinet_ouvert"]:
                continue
            premier_idx = min(files[j], key=lambda k: menages[k]["ticket"])
            m = menages[premier_idx]
            quantite_demandee = min(capacite_bidon, plafond, m["besoin_restant"])
            servi = min(quantite_demandee, r["niveau"])
            r["niveau"] -= servi
            m["besoin_restant"] -= servi
            m["litres_recus"] += servi
            files[j].remove(premier_idx)
            stats["menages_servis"] += 1
            stats["somme_temps_attente"] += tick - m["ticket"]
            m["nb_visites"] += 1
            if m["besoin_restant"] <= 0:
                m["besoin_restant"] = m["besoin_total"]
                m["arrivee_programmee"] = tick + 300 + random.randint(0, 300)
                stats["nb_satisfaits"] += 1
            else:
                m["arrivee_programmee"] = tick + 30 + random.randint(0, 30)
            m["statut"] = "pas_arrive"
            m["niveau_patience"] = m["patience_ref"]

    temps_attente_moyen = (stats["somme_temps_attente"] / stats["menages_servis"]
                            if stats["menages_servis"] else 0)
    taux_satisfaction = (stats["nb_satisfaits"] / stats["menages_servis"] * 100
                          if stats["menages_servis"] else 0)
    demandes_totales = stats["menages_servis"] + stats["sans_solution"]
    taux_couverture_tentatives = (stats["menages_servis"] / demandes_totales * 100
                                    if demandes_totales else 0)

    # --- NOUVELLES METRIQUES : au niveau MENAGE, pas au niveau TENTATIVE ---
    # Combien de litres un menage "aurait du" recevoir sur la periode s'il
    # avait ete servi a hauteur de son besoin_total chaque jour :
    besoin_theorique_total = sum(m["besoin_total"] for m in menages) * nb_jours
    litres_recus_total = sum(m["litres_recus"] for m in menages)
    taux_couverture_litres = (litres_recus_total / besoin_theorique_total * 100
                                if besoin_theorique_total else 0)
    # Part des menages qui n'ont RECU AUCUNE goutte sur toute la periode :
    nb_jamais_servis = sum(1 for m in menages if m["litres_recus"] == 0)
    pct_jamais_servis = nb_jamais_servis / nb_menages * 100 if nb_menages else 0

    return {
        "nb_menages": nb_menages,
        "niveaux_initiaux": niveaux_initiaux,
        "capacite_max": capacite_max,
        "plafond": plafond,
        "jours_simules": nb_jours,
        "menages_servis": stats["menages_servis"],
        "sans_solution": stats["sans_solution"],
        "non_servis_impatience": stats["non_servis_impatience"],
        "changements_borne": stats["changements_borne"],
        "temps_attente_moyen_min": round(temps_attente_moyen, 1),
        "taux_satisfaction_%": round(taux_satisfaction, 1),
        "taux_couverture_tentatives_%": round(taux_couverture_tentatives, 1),
        "taux_couverture_litres_%": round(taux_couverture_litres, 1),
        "pct_menages_jamais_servis": round(pct_jamais_servis, 1),
        "niveau_final_reservoirs": [round(r["niveau"], 0) for r in reservoirs],
    }


def simuler_multiseed(n_seeds=5, seed_depart=0, **kwargs):
    """Moyenne + ecart-type sur plusieurs seeds -- indispensable pour ne pas
    confondre un vrai effet avec du bruit d'un seul tirage aleatoire (cf. le
    cas E vs A qui semblait contre-intuitif avec un seul seed)."""
    resultats = [simuler(seed=seed_depart + k, **kwargs) for k in range(n_seeds)]
    cles_numeriques = [
        "menages_servis", "sans_solution", "changements_borne",
        "temps_attente_moyen_min", "taux_satisfaction_%",
        "taux_couverture_tentatives_%", "taux_couverture_litres_%",
        "pct_menages_jamais_servis",
    ]
    moyennes = {}
    for cle in cles_numeriques:
        valeurs = [r[cle] for r in resultats]
        moyenne = sum(valeurs) / len(valeurs)
        ecart_type = (sum((v - moyenne) ** 2 for v in valeurs) / len(valeurs)) ** 0.5
        moyennes[cle] = f"{moyenne:.1f} (+/- {ecart_type:.1f})"
    moyennes["n_seeds"] = n_seeds
    moyennes["nb_menages"] = kwargs.get("nb_menages")
    return moyennes


if __name__ == "__main__":
    print("Chaque ligne = moyenne sur 8 seeds (+/- ecart-type), 10 jours simules\n")

    comparaisons = [
        ("A - Baseline (100 menages, C a 750/1500L)",
         dict(nb_menages=100, niveaux_initiaux=[1500, 1500, 750], capacite_max=1500)),
        ("E - Reservoirs equilibres (100 menages, 1500/1500/1500)",
         dict(nb_menages=100, niveaux_initiaux=[1500, 1500, 1500], capacite_max=1500)),
        ("B - Forte affluence (300 menages, memes reservoirs)",
         dict(nb_menages=300, niveaux_initiaux=[1500, 1500, 750], capacite_max=1500)),
        ("F - 300 menages + reservoirs renforces (2000/2000/2000)",
         dict(nb_menages=300, niveaux_initiaux=[2000, 2000, 2000], capacite_max=2000)),
        ("H - 300 menages, livraison JIRAMA fiabilisee (95% pleine)",
         dict(nb_menages=300, niveaux_initiaux=[1500, 1500, 750], capacite_max=1500,
              refill_probs=(0.95, 0.05, 0.0))),
        ("I - 300 menages, remplissage 2x/jour (au lieu de 1x/jour)",
         dict(nb_menages=300, niveaux_initiaux=[1500, 1500, 750], capacite_max=1500,
              ticks_entre_remplissages=720)),
        ("J - 300 menages, remplissage 2x/jour + reservoirs equilibres",
         dict(nb_menages=300, niveaux_initiaux=[1500, 1500, 1500], capacite_max=1500,
              ticks_entre_remplissages=720)),
    ]

    for nom, kwargs in comparaisons:
        print("=" * 70)
        print(nom)
        res = simuler_multiseed(n_seeds=8, seed_depart=0, **kwargs)
        for k, v in res.items():
            print(f"  {k}: {v}")