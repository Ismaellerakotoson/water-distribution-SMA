"""
simulateur_comparatif.py -- replique fidele (en Python pur, sans NetLogo) des
regles de simulation_eau.nls, pour produire des statistiques comparatives
REELLEMENT calculees plutot que des estimations.

IMPORTANT (a lire avant d'utiliser les resultats) :
Ce simulateur n'est PAS une execution du fichier .nls -- NetLogo n'est pas
disponible dans cet environnement. C'est une reimplementation independante
des memes regles metier (FIFO, plafond 40L, aleas JIRAMA/robinet, redirection
decentralisee), en Python simplifie sans geometrie reelle (pas de coordonnees
ni de distances physiques -- "le point le plus proche" est approxime par
"le point d'origine assigne s'il a de l'eau, sinon celui avec le plus d'eau
disponible parmi les autres"). Les chiffres qui en sortent sont donc
indicatifs de l'ordre de grandeur des effets, pas une garantie que le fichier
NetLogo produirait des valeurs identiques au tick pres.
"""

import random
from dataclasses import dataclass, field


TICKS_PAR_JOUR = 1440
PLAFOND_40L = 40


@dataclass
class Reservoir:
    id_point: str
    niveau: float
    capacite_max: float
    robinet_ouvert: bool = True


@dataclass
class Menage:
    id: int
    point_attache: str
    besoin_total: float
    besoin_restant: float
    capacite_bidon: float = 20.0
    statut: str = "pas_arrive"          # pas_arrive / en_attente / satisfait_ce_jour
    arrivee_programmee: int = 0
    ticket_arrivee: int = 0
    nombre_visites: int = 0
    nombre_changements_borne: int = 0


def horaire_arrivee(rng):
    r = rng.random()
    if r < 0.40:
        return rng.randint(0, 180)
    elif r < 0.75:
        return rng.randint(600, 780)
    else:
        return rng.randint(180, 600)


def construire_scenario(nb_menages, niveaux_initiaux, proba_panne_par_tick,
                          proba_retard_jirama, proba_panne_totale_jirama, seed):
    rng = random.Random(seed)
    reservoirs = {
        pt: Reservoir(id_point=pt, niveau=niv, capacite_max=1500.0)
        for pt, niv in zip("ABC", niveaux_initiaux)
    }
    menages = []
    for i in range(nb_menages):
        besoin = 20 + (i % 3) * 10
        pt = "ABC"[i % 3]
        m = Menage(
            id=i, point_attache=pt, besoin_total=besoin, besoin_restant=besoin,
            arrivee_programmee=horaire_arrivee(rng),
        )
        menages.append(m)
    return rng, reservoirs, menages


def meilleur_point(reservoirs, point_prefere):
    """Approxime la logique NetLogo 'plus proche avec de l'eau' : on prefere
    le point d'origine s'il a de l'eau et un robinet ouvert, sinon celui avec
    le plus d'eau disponible parmi les autres (proxy sans geometrie reelle)."""
    pref = reservoirs[point_prefere]
    if pref.niveau > 0 and pref.robinet_ouvert:
        return point_prefere
    candidats = [r for r in reservoirs.values() if r.niveau > 0 and r.robinet_ouvert]
    if not candidats:
        return None
    return max(candidats, key=lambda r: r.niveau).id_point


def simuler(nb_menages, niveaux_initiaux, proba_panne_par_tick,
            proba_retard_jirama, proba_panne_totale_jirama, duree_ticks, seed):
    rng, reservoirs, menages = construire_scenario(
        nb_menages, niveaux_initiaux, proba_panne_par_tick,
        proba_retard_jirama, proba_panne_totale_jirama, seed)

    somme_attente = 0
    nb_services = 0
    nb_satisfaits = 0
    nb_jamais_servis_evenements = 0
    nb_changements_borne = 0

    for tick in range(duree_ticks):
        # --- pannes robinet (probabilistes, reparation aussi probable) ---
        for r in reservoirs.values():
            if r.robinet_ouvert:
                if rng.random() < proba_panne_par_tick:
                    r.robinet_ouvert = False
            else:
                if rng.random() < 0.05:
                    r.robinet_ouvert = True

        # --- JIRAMA : remplissage journalier stochastique ---
        if tick % TICKS_PAR_JOUR == 0 and tick > 0:
            for r in reservoirs.values():
                alea = rng.random()
                if alea < (1 - proba_retard_jirama - proba_panne_totale_jirama):
                    r.niveau = r.capacite_max
                elif alea < (1 - proba_panne_totale_jirama):
                    r.niveau = min(r.capacite_max, r.niveau + r.capacite_max * 0.5)
                # sinon : panne totale, niveau inchange

        # --- menages : transition pas_arrive -> en_attente ---
        for m in menages:
            if m.statut == "pas_arrive" and tick >= m.arrivee_programmee:
                cible = meilleur_point(reservoirs, m.point_attache)
                if cible is None:
                    nb_jamais_servis_evenements += 1
                    m.arrivee_programmee = tick + 300 + rng.randint(0, 300)
                    continue
                if cible != m.point_attache:
                    nb_changements_borne += 1
                m.point_attache = cible
                m.statut = "en_attente"
                m.ticket_arrivee = tick

        # --- service FIFO par point d'eau ---
        for pt, r in reservoirs.items():
            if not r.robinet_ouvert or r.niveau <= 0:
                continue
            file_pt = [m for m in menages if m.statut == "en_attente" and m.point_attache == pt]
            if not file_pt:
                continue
            premier = min(file_pt, key=lambda m: m.ticket_arrivee)
            quantite_demandee = min(premier.capacite_bidon, PLAFOND_40L, premier.besoin_restant)
            servi = min(quantite_demandee, r.niveau)
            r.niveau -= servi
            premier.besoin_restant -= servi
            premier.nombre_visites += 1
            nb_services += 1
            somme_attente += (tick - premier.ticket_arrivee)
            if premier.besoin_restant <= 0:
                premier.besoin_restant = premier.besoin_total
                premier.arrivee_programmee = tick + 300 + rng.randint(0, 300)
                nb_satisfaits += 1
            else:
                premier.arrivee_programmee = tick + 30 + rng.randint(0, 30)
            premier.statut = "pas_arrive"

    return {
        "temps_attente_moyen": (somme_attente / nb_services) if nb_services else 0,
        "taux_satisfaction_pct": (nb_satisfaits / nb_services * 100) if nb_services else 0,
        "nb_services": nb_services,
        "nb_changements_borne": nb_changements_borne,
        "nb_jamais_servis_evenements": nb_jamais_servis_evenements,
        "menages_jamais_servis_du_tout": sum(1 for m in menages if m.nombre_visites == 0),
        "nb_menages": nb_menages,
    }


# ---------------------------------------------------------------------------
# 4 scenarios comparatifs
# ---------------------------------------------------------------------------

SCENARIOS = {
    "S1 - Journee normale equilibree": dict(
        nb_menages=100, niveaux_initiaux=[1500, 1500, 1500],
        proba_panne_par_tick=0.0002, proba_retard_jirama=0.20, proba_panne_totale_jirama=0.10,
    ),
    "S2 - Penurie severe asymetrique (C=200L)": dict(
        nb_menages=100, niveaux_initiaux=[1500, 1500, 200],
        proba_panne_par_tick=0.0002, proba_retard_jirama=0.20, proba_panne_totale_jirama=0.10,
    ),
    "S3 - Forte affluence (200 menages)": dict(
        nb_menages=200, niveaux_initiaux=[1500, 1500, 1500],
        proba_panne_par_tick=0.0002, proba_retard_jirama=0.20, proba_panne_totale_jirama=0.10,
    ),
    "S4 - Pannes robinet frequentes": dict(
        nb_menages=100, niveaux_initiaux=[1500, 1500, 1500],
        proba_panne_par_tick=0.002, proba_retard_jirama=0.20, proba_panne_totale_jirama=0.10,
    ),
}

DUREE = 4 * TICKS_PAR_JOUR  # 4 jours simules
SEED = 42


if __name__ == "__main__":
    resultats = {}
    for nom, params in SCENARIOS.items():
        res = simuler(duree_ticks=DUREE, seed=SEED, **params)
        resultats[nom] = res

    print(f"{'Scenario':45s} {'Attente moy.':>13s} {'Satisfaction':>13s} {'Services':>10s} {'Changements':>12s} {'Jamais servis':>14s}")
    for nom, r in resultats.items():
        print(f"{nom:45s} {r['temps_attente_moyen']:13.1f} {r['taux_satisfaction_pct']:12.1f}% "
              f"{r['nb_services']:10d} {r['nb_changements_borne']:12d} {r['menages_jamais_servis_du_tout']:14d}")

    import json
    with open("resultats_scenarios.json", "w") as f:
        json.dump(resultats, f, indent=2, ensure_ascii=False)
    print("\nResultats detailles sauvegardes dans resultats_scenarios.json")