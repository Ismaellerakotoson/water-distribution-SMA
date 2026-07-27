"""
transformation_m2m_netlogo.py -- transformation M2M reelle : instance Fokontany
(M1, conforme au metamodele Ecore de metamodele_eau.py) -> PSM NetLogo
(species_list, globals_list, observer_procedures de metamodele_agent.py).

- "from metamodele_eau import fokontany" plantait (ImportError) : fokontany
  n'existait qu'en local dans le bloc __main__ de metamodele_eau.py, pas au
  niveau module. On importe desormais les CLASSES et on recoit l'INSTANCE en
  argument, comme une vraie transformation M2M (le PIM en entree est un
  parametre, pas une variable globale figee).
- "from metamodele_agent import ..." plantait car ce module n'existait pas :
  il est fourni a cote (metamodele_agent.py).
- La fonction ignorait fokontany_instance : elle ne lisait ni le nombre de
  reservoirs, ni les gestionnaires/robinets/menages. Desormais chaque breed
  est rempli avec les VRAIES instances du modele source (species.instances),
  et la generation de code (generate_netlogo_code.py) les utilise pour
  produire un setup fidele -- plus de "create-reservoirs 1" fige.
- Seules 2 classes sur ~9 etaient mappees. Les 9 classes du metamodele sont
  desormais couvertes (voir tableau de correspondance) :
    Fokontany                 -> globals (regle-distribution, plafond-40L)
    Reservoir (1..3)          -> breed reservoirs
    RobinetBorneFontaine      -> breed robinets
    GestionnaireBorneFontaine -> breed gestionnaires
    Menage + Bidon            -> breed menages (capacite-bidon en attribut simple)
    FileAttente               -> pas de breed ; agentset trie par ticket-arrivee
                                 (procedure observer gerer-file-fifo)
    Enregistrement/Registre   -> global "registre" (liste)
    Fournisseur               -> ObserverProcedure (pas un agent)
- Les invariants de contraintes_eau.py sont verifies AVANT toute transformation
  (valider_fokontany) : on ne genere jamais de code a partir d'un modele source
  qui violerait la cardinalite 1..3, la regle FIFO ou un niveau invalide. Le
  plafond 40L est repris comme constante globale, jamais comme une valeur en
  dur dans les reflexes (fini le "do-prelever 20" arbitraire de l'ancienne
  version, qui contournait inv_plafond_40L).
"""

import random

from metamodele_eau import Fokontany, Reservoir, RobinetBorneFontaine, GestionnaireBorneFontaine, Menage
from metamodele_agent import Species, Global, Var, Reflex, ObserverProcedure
from contraintes_eau import valider_fokontany, ViolationContrainte

random.seed(42)  # reproductibilite : deux generations donnent le meme scenario


def _horaire_arrivee(i, total):
    """Genere un tick d'arrivee qui respecte les pics du MC (section 1.2
    Dynamiques : "pics le matin et le soir, creux en journee") plutot qu'un
    etalement uniforme -- necessaire pour observer de vraies files aux heures
    de pointe. Journee simulee = 1440 ticks (1 tick = 1 minute)."""
    r = random.random()
    if r < 0.40:
        return random.randint(0, 180)        # pic du matin (0h-3h de la journee simulee)
    elif r < 0.75:
        return random.randint(600, 780)       # pic du soir
    else:
        return random.randint(180, 600)       # creux de journee, plus clairseme


def _lettre_point_eau(index):
    """A, B, C... -- correspond aux 3 points d'eau du MC."""
    return chr(ord("A") + index)


def transform_fokontany_to_netlogo(fokontany_instance):
    """Coeur de la transformation M2M. Retourne (species_list, globals_list,
    observer_procedures) : le PSM NetLogo complet derive du PIM en entree."""

    # 0. Garde-fou : on ne transforme jamais un Fokontany qui viole les
    #    invariants OCL. La transformation echoue explicitement plutot que de
    #    produire un modele NetLogo incoherent.
    valider_fokontany(fokontany_instance)

    # --- Fokontany -> globals -------------------------------------------------
    globals_list = [
        Global("regle-distribution", f'"{fokontany_instance.regleDistribution}"'),
        Global("plafond-40L", "40"),
        Global("registre", "[]"),                 # Enregistrement / RegistreDistribution
        Global("menages-servis-total", "0"),
        Global("menages-non-servis-total", "0"),
        Global("menages-sans-solution-total", "0"),  # aucun reservoir disponible nulle part
        Global("somme-temps-attente", "0"),          # pour calculer le temps d'attente moyen
        Global("nb-satisfaits-total", "0"),          # nombre de fois ou besoin-restant a atteint 0
        Global("nombre-changements-borne-total", "0"),  # nombre total de redirections
    ]

    # --- Reservoir (1..3) -> breed reservoirs --------------------------------
    breed_reservoir = Species("reservoirs")
    breed_reservoir.variables = [
        Var("niveau-actuel"), Var("capacite-max"), Var("seuil-critique"), Var("id-point"),
    ]
    for i, r in enumerate(fokontany_instance.reservoirs):
        breed_reservoir.instances.append({
            "id-point": _lettre_point_eau(i),
            "niveau-actuel": r.niveauActuel,
            "capacite-max": r.capaciteMax,
            "seuil-critique": r.seuilCritique,
        })
    breed_reservoir.reflexes.append(Reflex(
        name="do-prelever", params=["quantite"], reporter=True,
        code_action="""
  let effective min (list quantite niveau-actuel)
  set niveau-actuel niveau-actuel - effective
  report effective"""
    ))

    # --- RobinetBorneFontaine -> breed robinets -------------------------------
    breed_robinet = Species("robinets")
    breed_robinet.variables = [Var("etat", '"ouvert"'), Var("debit"), Var("reservoir-associe"), Var("id-point")]
    for i, rb in enumerate(fokontany_instance.reservoirs):
        breed_robinet.instances.append({
            "id-point": _lettre_point_eau(i),
            "etat": '"ouvert"',
            "debit": 1,
            "reservoir-associe": _lettre_point_eau(i),  # BUG CORRIGE : sans cette ligne,
            # gerer-file-fifo ne trouve jamais aucun robinet correspondant (condition
            # "reservoir-associe = point" toujours fausse car jamais initialisee),
            # et aucune distribution n'a jamais lieu.
        })

    # --- GestionnaireBorneFontaine -> breed gestionnaires ---------------------
    breed_gestionnaire = Species("gestionnaires")
    breed_gestionnaire.variables = [Var("reservoir-surveille"), Var("id-point")]
    for i, g in enumerate(fokontany_instance.gestionnaires):
        breed_gestionnaire.instances.append({"id-point": _lettre_point_eau(i)})

    # --- Menage + Bidon -> breed menages ---------------------------------------
    breed_menage = Species("menages")
    breed_menage.variables = [
        Var("niveau-patience"), Var("capacite-bidon"), Var("point-eau-attache"),
        Var("ticket-arrivee"), Var("statut", '"pas arrive"'), Var("arrivee-programmee"),
        Var("besoin-total"), Var("besoin-restant"), Var("compte-a-rebours"),
        Var("nombre-visites", 0),  # BUG CORRIGE : c'etait la chaine Python "0" (pas
        # l'entier 0). _fmt_valeur() la reconnaissait comme une chaine non
        # pre-formatee et la citait -> le code genere ecrivait
        # `set nombre-visites "0"` (une STRING NetLogo). Le premier menage
        # servi declenchait alors "ifelse nombre-visites >= 2 [...]" dans
        # gerer-file-fifo, qui plantait avec "expected input to be a number
        # but got the string "0" instead" (comparaison chaine/nombre).
    ]
    # BUG CORRIGE : cette boucle etait absente -> breed_menage.instances restait
    # toujours vide (0 menage genere), meme si le modele source en contenait.
    for i, m in enumerate(fokontany_instance.menages):
        if m.pointEauAttache is not None and m.pointEauAttache in fokontany_instance.reservoirs:
            idx = list(fokontany_instance.reservoirs).index(m.pointEauAttache)
        else:
            idx = 0
        capacite_totale = sum(b.capacite for b in m.bidons) if m.bidons else 20.0
        # besoin-total : combien de litres ce menage veut au total pour la
        # journee (varie selon la taille du foyer). NB : ce n'est pas un
        # attribut du PIM Ecore (Menage n'a pas ce concept dans le MC) --
        # c'est un parametre synthetise ici, cote PSM/simulation uniquement,
        # meme logique que id-point plus haut.
        besoin_total = 20 + (i % 3) * 10  # cycle 20L / 30L / 40L
        breed_menage.instances.append({
            "niveau-patience": m.niveauPatience,
            "capacite-bidon": capacite_totale,
            "point-eau-attache": _lettre_point_eau(idx),
            "ticket-arrivee": 0,
            "statut": '"pas arrive"',
            # arrivees etalees dans le temps (MC scene 1 : "un premier menage
            # arrive... dans l'heure qui suit, plusieurs autres arrivent") --
            # au lieu de tout le monde present des le tick 0.
            "arrivee-programmee": _horaire_arrivee(i, len(fokontany_instance.menages)),
            "besoin-total": besoin_total,
            "besoin-restant": besoin_total,
            "compte-a-rebours": 0,
        })
    breed_menage.reflexes.append(Reflex(
        name="meilleur-point-avec-eau", reporter=True,
        code_action="""
  ;; le point d'eau non-vide (niveau > 0, robinet ouvert) le plus proche de
  ;; l'appelant -- reporte "aucun" si aucun point n'est disponible nulle part
  let candidats reservoirs with [
    (niveau-actuel > 0) and
    (any? robinets with [(reservoir-associe = [id-point] of myself) and (etat = "ouvert")])
  ]
  ifelse any? candidats [
    report [id-point] of min-one-of candidats [distance myself]
  ] [
    report "aucun"
  ]"""
    ))
    breed_menage.main_reflex = "demander-eau"
    breed_menage.reflexes.append(Reflex(
        name="demander-eau",
        code_action="""
  if statut = "pas arrive" [
    if ticks >= arrivee-programmee [
      let meilleur meilleur-point-avec-eau
      ifelse meilleur = "aucun" [
        ;; aucun reservoir n'a d'eau nulle part : marque non servi, retentera
        ;; plus tard (le lendemain simule) plutot que de rester bloque
        set statut "pas arrive"
        set menages-sans-solution-total menages-sans-solution-total + 1
        set arrivee-programmee ticks + 300 + random 300
      ] [
        set point-eau-attache meilleur
        set statut "en approche"
        set hidden? false
        set color yellow
        let cible one-of reservoirs with [id-point = meilleur]
        if cible != nobody [
          move-to cible
          set heading random 360
          fd 12 + random 6  ;; apparait au loin, pour qu'on le voie approcher ensuite
        ]
      ]
    ]
    stop
  ]
  if statut = "en approche" [
    let mon-point point-eau-attache
    let cible one-of reservoirs with [id-point = mon-point]
    ifelse (cible = nobody) or ([niveau-actuel] of cible <= 0) [
      ;; le point vise s'est vide pendant qu'on marchait vers lui -> on
      ;; cherche ailleurs immediatement, pas la peine de continuer a marcher
      ;; vers un point a sec
      let meilleur meilleur-point-avec-eau
      ifelse meilleur = "aucun" [
        set statut "pas arrive"
        set hidden? true
        set menages-sans-solution-total menages-sans-solution-total + 1
        set arrivee-programmee ticks + 300 + random 300
      ] [
        set point-eau-attache meilleur
        set nombre-changements-borne-total nombre-changements-borne-total + 1
      ]
    ] [
      face cible
      ifelse distance cible > 3 [
        fd 1  ;; se rapproche pas a pas, visible sur plusieurs ticks
      ] [
        set statut "en attente"
        set ticket-arrivee ticks
      ]
    ]
    stop
  ]
  if statut = "en attente" [
    let mon-point point-eau-attache
    let mon-reservoir one-of reservoirs with [id-point = mon-point]
    ifelse (mon-reservoir != nobody) and ([niveau-actuel] of mon-reservoir <= 0) [
      ;; le reservoir attendu vient de se vider : depart immediat vers le
      ;; point non-vide le plus proche, pas la peine d'attendre en vain
      let meilleur meilleur-point-avec-eau
      ifelse meilleur = "aucun" [
        set statut "pas arrive"
        set hidden? true
        set menages-sans-solution-total menages-sans-solution-total + 1
        set arrivee-programmee ticks + 300 + random 300
      ] [
        set point-eau-attache meilleur
        set statut "en approche"
        set color orange
        set nombre-changements-borne-total nombre-changements-borne-total + 1
      ]
    ] [
      ;; le point a encore de l'eau, juste une file longue : abandon classique
      ;; par impatience si l'attente devient trop longue
      set niveau-patience niveau-patience - 0.001
      if niveau-patience <= 0 [
        let meilleur meilleur-point-avec-eau
        ifelse meilleur = "aucun" [
          set statut "pas arrive"
          set hidden? true
          set menages-sans-solution-total menages-sans-solution-total + 1
          set arrivee-programmee ticks + 300 + random 300
        ] [
          set point-eau-attache meilleur
          set statut "en approche"
          set color orange  ;; retour visuel : ce menage a du se rediriger
          set niveau-patience 0.5
          set menages-non-servis-total menages-non-servis-total + 1
          set nombre-changements-borne-total nombre-changements-borne-total + 1
        ]
      ]
    ]
  ]
  if statut = "reparti" [
    ;; s'eloigne visiblement du point d'eau avant de disparaitre -- sans ca,
    ;; le passage vert/rouge -> invisible se faisait dans le meme tick que le
    ;; service, donc jamais vu a l'ecran
    fd 1
    set compte-a-rebours compte-a-rebours - 1
    if compte-a-rebours <= 0 [
      set statut "pas arrive"
      set hidden? true
    ]
  ]"""
    ))
    # Ordre important : les reservoirs doivent etre crees avant les menages,
    # car le rendu visuel (M2T) positionne chaque menage sur son reservoir de
    # rattachement au moment de sa creation.
    species_list = [breed_reservoir, breed_robinet, breed_gestionnaire, breed_menage]

    # --- FileAttente -> pas de breed, procedure observer sur agentset trie ---
    # --- Fournisseur -> pas un agent, procedure observer --------------------
    observer_procedures = [
        ObserverProcedure(
            name="gerer-file-fifo", params=["point"],
            code_action="""
  let r one-of reservoirs with [id-point = point]
  if r = nobody [ stop ]

  let file menages with [point-eau-attache = point and statut = "en attente"]

  ;; -- positionnement visuel de la file, ordonnee par ticket-arrivee (FIFO
  ;; visible = FIFO reel), execute a chaque tick meme si personne n'est servi
  let dir-sortante atan ([xcor] of r) ([ycor] of r)
  let file-triee sort-by [ [m1 m2] -> (([ticket-arrivee] of m1) < ([ticket-arrivee] of m2)) ] file
  let rang 0
  foreach file-triee [ m ->
    ask m [
      set heading dir-sortante
      move-to r
      fd 2 + rang * 1.2
    ]
    set rang rang + 1
  ]

  let rb one-of robinets with [reservoir-associe = point and etat = "ouvert"]
  if (rb != nobody) and (([niveau-actuel] of r) > 0) [
    if any? file [
      let premier min-one-of file [ticket-arrivee]
      let besoin-premier [besoin-restant] of premier
      ;; borne par 3 facteurs : la capacite physique du bidon, la regle des
      ;; 40L/visite, et ce qu'il lui reste reellement a obtenir
      let quantite-demandee min (list ([capacite-bidon] of premier) plafond-40L besoin-premier)
      let servi 0
      ask r [ set servi do-prelever quantite-demandee ]
      set menages-servis-total menages-servis-total + 1
      set somme-temps-attente somme-temps-attente + (ticks - [ticket-arrivee] of premier)
      set registre lput (list ([who] of premier) point servi ticks "servi") registre

      ask premier [
        set besoin-restant besoin-restant - servi
        set nombre-visites nombre-visites + 1
        ifelse nombre-visites >= 2 [
          ;; deja venu au moins une fois avant : rouge, qu'il soit satisfait
          ;; cette fois-ci ou non (BUG CORRIGE : avant, le rouge dependait du
          ;; plafond de 40L atteint en un seul passage -- or le bidon (20L)
          ;; est plus restrictif que le plafond et le declenchait des le tout
          ;; premier passage, jamais un vrai "2eme passage")
          set color red
        ] [
          set color green
        ]
        ifelse besoin-restant <= 0 [
          ;; besoin comble : revient longtemps apres (jour suivant), avec un
          ;; nouveau besoin plein -- sinon un menage satisfait une fois ne
          ;; redemanderait plus jamais d'eau de toute la simulation
          set besoin-restant besoin-total
          set arrivee-programmee ticks + 300 + random 300
          set nb-satisfaits-total nb-satisfaits-total + 1
        ] [
          ;; pas encore comble : revient vite dans la journee pour le reste
          ;; (cf MC 4.4 "tentative de second passage")
          set arrivee-programmee ticks + 30 + random 30
        ]
        set statut "reparti"
        set compte-a-rebours 5
        set heading (heading + 180)  ;; repart en sens inverse du point d'eau
      ]
    ]
  ]"""
        ),
        ObserverProcedure(
            name="gerer-pannes-robinet", params=[],
            code_action="""
  ask robinets [
    if etat = "ouvert" [
      if random 10000 < 2 [ set etat "panne" ]
    ]
    if etat = "panne" [
      if random 100 < 5 [ set etat "ouvert" ]
    ]
  ]"""
        ),
        ObserverProcedure(
            name="jirama-remplir-reservoirs", params=[],
            code_action="""
  ask reservoirs [
    if ((remainder ticks 1440) = 0) and (ticks > 0) [
      let alea random 100
      ifelse alea < 70 [
        ;; livraison normale
        set niveau-actuel capacite-max
      ] [
        ifelse alea < 90 [
          ;; retard de livraison : remplissage partiel seulement (cf scenario 3.2 du MC)
          set niveau-actuel min (list capacite-max (niveau-actuel + capacite-max * 0.5))
        ] [
          ;; panne totale de livraison : aucun remplissage ce jour -- le
          ;; retour a la normale se joue tout seul au tirage du jour suivant
          set niveau-actuel niveau-actuel
        ]
      ]
    ]
  ]"""
        ),
        ObserverProcedure(
            name="temps-attente-moyen", reporter=True,
            code_action="""
  ifelse menages-servis-total > 0 [
    report somme-temps-attente / menages-servis-total
  ] [
    report 0
  ]"""
        ),
        ObserverProcedure(
            name="taux-satisfaction", reporter=True,
            code_action="""
  ;; part des services qui ont comble le besoin du menage du premier coup
  ifelse menages-servis-total > 0 [
    report (nb-satisfaits-total / menages-servis-total) * 100
  ] [
    report 0
  ]"""
        ),
        ObserverProcedure(
            name="afficher-statistiques", params=[],
            code_action="""
  print (word "Ticks ecoules : " ticks)
  print (word "Menages servis (evenements) : " menages-servis-total)
  print (word "Jamais servis (aucun point disponible) : " menages-sans-solution-total)
  print (word "Redirections par impatience : " menages-non-servis-total)
  print (word "Changements de borne (total) : " nombre-changements-borne-total)
  print (word "Temps d'attente moyen (ticks) : " temps-attente-moyen)
  print (word "Taux de satisfaction (%) : " taux-satisfaction)"""
        ),
    ]

    return species_list, globals_list, observer_procedures


# ---------------------------------------------------------------------------
# Demonstration : construction d'un Fokontany a 3 points d'eau (conforme au
# MC), puis transformation. metamodele_eau.py n'expose qu'un Fokontany a 1
# point dans son propre __main__ ; on en construit un complet ici sans
# modifier ce fichier.
# ---------------------------------------------------------------------------
def construire_fokontany_exemple(nb_menages=100):
    """nb_menages est desormais un PARAMETRE (au lieu d'une constante figee a
    100) : plus de menages -> plus d'arrivees par heure de pointe (cf
    _horaire_arrivee) -> files d'attente plus longues et plus visibles a
    gerer-file-fifo, sans toucher au code. Appeler par ex.
    construire_fokontany_exemple(nb_menages=300) pour simuler une forte
    affluence."""
    fk = Fokontany(id=1, nomFokontany="Ambalavao", regleDistribution="FIFO")
    niveaux = [1500.0, 1500.0, 750.0]  # borne C en penurie, cf scenario 3.2 du MC
    for i in range(3):
        r = Reservoir(niveauActuel=niveaux[i], capaciteMax=1500.0, seuilCritique=200.0)
        fk.reservoirs.append(r)
        rb = RobinetBorneFontaine(id=i + 1, etat="ouvert", debit=1.0)
        rb.reservoirAlimente = r
        g = GestionnaireBorneFontaine(id=i + 1, nom=f"Gestionnaire {_lettre_point_eau(i)}")
        g.reservoirSurveille = r
        fk.gestionnaires.append(g)

    # BUG CORRIGE : aucun menage n'etait cree, la simulation resultante etait
    # donc vide de tout agent principal.
    NB_MENAGES = nb_menages
    for i in range(NB_MENAGES):
        m = Menage(id=i + 1, nom=f"Foyer {i + 1}",
                    niveauPatience=0.3 + (i % 8) * 0.1)  # varie entre 0.3 et 1.0
        m.pointEauAttache = fk.reservoirs[i % 3]  # repartition round-robin sur les 3 points
        fk.menages.append(m)

    return fk


if __name__ == "__main__":
    fokontany = construire_fokontany_exemple()
    try:
        species_sma, globals_sma, observers_sma = transform_fokontany_to_netlogo(fokontany)
        print("Transformation M2M reussie.")
        print("Breeds generes:", [s.name for s in species_sma])
        print("Instances par breed:", {s.name: len(s.instances) for s in species_sma})
        print("Globals:", [g.name for g in globals_sma])
        print("Procedures observer:", [o.name for o in observers_sma])
    except ViolationContrainte as e:
        print("Transformation refusee -- modele source invalide :", e)

    # --- demonstration du garde-fou : un Fokontany invalide est bien rejete ---
    fk_invalide = Fokontany(id=2, nomFokontany="TestInvalide", regleDistribution="Priorite")
    fk_invalide.reservoirs.append(Reservoir())
    try:
        transform_fokontany_to_netlogo(fk_invalide)
        print("ERREUR : la transformation aurait du etre refusee")
    except ViolationContrainte as e:
        print("Garde-fou invariants OK, transformation refusee ->", e)