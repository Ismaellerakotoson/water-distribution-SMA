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

Ajouts (boucle complete du MC : ouverture -> arrivees -> surveillance stock ->
rationnement -> impatience/redirection -> panne -> remplissage -> fin de
journee -> indicateurs) :
- GestionnaireBorneFontaine ne faisait litteralement rien : la breed existait
  et etait instanciee, mais aucun reflex ne lui etait associe. Le maillon
  "Gestionnaire observe le stock -> rationnement automatique" du MC etait donc
  absent du code genere. Ajout du reflex "surveiller-stock" (main_reflex du
  gestionnaire) qui bascule reservoirs.rationnement a true des que le niveau
  descend sous le seuil-critique, et gerer-file-fifo distribue alors un
  plafond reduit (moitie du plafond-40L) plutot que le plafond normal.
- L'impatience d'un menage ne menait qu'a une seule issue (redirection vers
  une autre borne si possible). Le MC distingue pourtant explicitement
  "change de borne" d'un abandon pur : ajout d'un tirage (30% par defaut) qui
  fait sortir le menage de la simulation pour la journee (nombre-abandons-total)
  au lieu de systematiquement rediriger.
- Rien ne faisait jamais s'arreter la simulation : le forever button de
  NetLogo tournait indefiniment, sans notion de "fin de journee" ni de bilan
  final. Ajout de journee-terminee? (vrai a duree-journee-ticks ecoules OU
  quand tous les menages prevus ont ete servis au moins une fois),
  finaliser-journee (declenchee une seule fois par go(), cf
  generate_netlogo_code.py) et afficher-bilan-journee qui imprime le
  pourcentage de menages servis, le temps d'attente moyen, le nombre de
  redirections, le nombre d'abandons et le volume restant par reservoir.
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
        Global("nombre-abandons-total", "0"),         # menages qui quittent sans se rediriger
        Global("nombre-rationnements-total", "0"),    # distributions faites sous plafond reduit
        Global("nombre-pannes-total", "0"),            # nombre de pannes robinet (transitions)
        Global("nombre-remplissages-total", "0"),      # nombre de remplissages JIRAMA reussis (normal+partiel)
        Global("volume-total-distribue", "0"),         # somme des litres effectivement servis
        Global("menages-servis-ce-tick", "0"),          # remis a 0 par go() ; alimente le plot "menages servis/tick"
        Global("duree-journee-ticks", str(getattr(fokontany_instance, "dureeJourneeTicks", 1440))),
        # 1 journee = 1440 ticks (1 tick = 1 minute) par defaut ; surchargeable via
        # construire_fokontany_exemple(duree_journee_ticks=...) -> fk.dureeJourneeTicks,
        # lui-meme expose en CLI par generate_netlogo_code.py (3e argument).
        Global("nb-menages-prevus", "0"),              # fixe dans setup, cf POST_ALL_INSTANCES
        Global("simulation-terminee", "false"),        # empeche de recalculer le bilan a chaque tick
        Global("nb-menages-uniques-servis-total", "0"),  # nombre de MENAGES DISTINCTS
        # ayant eu leur besoin comble au moins une fois aujourd'hui -- a distinguer de
        # menages-servis-total, qui compte des EVENEMENTS de service (un menage qui revient
        # pour un 2e passage y est compte 2 fois). C'est ce compteur-ci qui doit determiner
        # une vraie couverture "100% servis", pas menages-servis-total.
        Global("poids-file-equite", "15"),      # penalite (en L equivalents) par menage deja
        # en train d'attendre a un point : plus sa file est longue, moins ce point est attractif.
        Global("poids-distance-equite", "1.5"), # penalite par unite de distance -- la distance
        # reste un critere, mais secondaire par rapport au stock disponible et a la charge.
    ]

    # --- Reservoir (1..3) -> breed reservoirs --------------------------------
    breed_reservoir = Species("reservoirs")
    breed_reservoir.variables = [
        Var("niveau-actuel"), Var("capacite-max"), Var("seuil-critique"), Var("id-point"),
        Var("rationnement", False),  # bascule a true par surveiller-stock (gestionnaire) quand
        # niveau-actuel <= seuil-critique ; lu par gerer-file-fifo pour reduire le plafond servi.
        Var("nombre-services", 0),   # nombre de distributions reussies a ce point (taux d'utilisation)
        Var("volume-distribue", 0),  # litres cumules servis a ce point (taux d'utilisation)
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
    # BUG CORRIGE : l'etat reel des RobinetBorneFontaine du modele source
    # n'etait jamais lu (la boucle iterait sur fokontany_instance.reservoirs
    # et ecrivait "ouvert" en dur pour tous). Impossible jusqu'ici de faire
    # demarrer un scenario avec un robinet deja en panne. On lit desormais
    # fokontany_instance.etats_robinets si le modele source l'a renseigne
    # (cf construire_fokontany_exemple, scenario "panne_robinet"), sinon on
    # garde le comportement par defaut ("ouvert" partout).
    etats_robinets_source = getattr(fokontany_instance, "etats_robinets", None)
    for i, rb in enumerate(fokontany_instance.reservoirs):
        etat_initial = etats_robinets_source[i] if etats_robinets_source else "ouvert"
        breed_robinet.instances.append({
            "id-point": _lettre_point_eau(i),
            "etat": f'"{etat_initial}"',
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
    breed_gestionnaire.main_reflex = "surveiller-stock"
    breed_gestionnaire.reflexes.append(Reflex(
        name="surveiller-stock",
        code_action="""
  ;; MC : "Gestionnaire observe le stock -> Stock faible ? -> rationnement
  ;; automatique". Chaque gestionnaire ne surveille que son propre point
  ;; d'eau (meme id-point que son reservoir associe).
  let mon-reservoir one-of reservoirs with [id-point = [id-point] of myself]
  if mon-reservoir != nobody [
    let etait-critique [rationnement] of mon-reservoir
    let est-critique ([niveau-actuel] of mon-reservoir <= [seuil-critique] of mon-reservoir)
    ask mon-reservoir [ set rationnement est-critique ]
    ;; notification emise UNE FOIS, au moment ou le stock bascule sous le
    ;; seuil critique (pas a chaque tick tant qu'il y reste) : c'est le
    ;; gestionnaire qui donne l'alerte, pas le reservoir lui-meme.
    if est-critique and not etait-critique [
      print (word "[ALERTE gestionnaire] Stock faible au point " ([id-point] of mon-reservoir)
        " -- niveau " (precision ([niveau-actuel] of mon-reservoir) 1) "L / seuil "
        ([seuil-critique] of mon-reservoir) "L -- rationnement active (tick " ticks ")")
      set registre lput (list ticks "alerte-stock-faible" ([id-point] of mon-reservoir)
        ([niveau-actuel] of mon-reservoir)) registre
    ]
  ]"""
    ))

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
        Var("ticks-service-restants", 0),  # temps (en ticks) qu'il reste a patienter AU
        # ROBINET, en tete de file, avant de repartir -- proportionnel au volume servi et
        # au debit du robinet (cf gerer-file-fifo). C'est ce qui empeche un service instantane
        # et fait apparaitre une vraie file quand plusieurs menages arrivent en meme temps.
        Var("deja-compte-aujourdhui", False),  # evite qu'un menage soit compte deux fois
        # dans nb-menages-uniques-servis-total s'il revient pour un second passage le meme jour.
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
  ;; Choix EQUITABLE, pas seulement "le plus proche" : parmi les points
  ;; non-vides avec robinet ouvert, on privilegie celui qui a le plus de
  ;; marge de stock au-dessus de son seuil critique et la file la plus
  ;; courte -- la distance ne reste qu'un critere secondaire (poids-distance-
  ;; equite). Objectif : que la demande se reequilibre spontanement entre les
  ;; 3 bornes plutot que de laisser les menages s'entasser sur "leur" point
  ;; d'origine pendant que les autres bornes restent sous-utilisees (cf bilan
  ;; ou C se vidait completement pendant que A/B gardaient un large surplus).
  let candidats reservoirs with [
    (niveau-actuel > 0) and
    (any? robinets with [(reservoir-associe = [id-point] of myself) and (etat = "ouvert")])
  ]
  ifelse any? candidats [
    report [id-point] of max-one-of candidats [
      (niveau-actuel - seuil-critique)
      - (poids-file-equite * (count menages with [
           (point-eau-attache = [id-point] of myself) and (statut = "en attente")
         ]))
      - (poids-distance-equite * (distance myself))
    ]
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
      let ancien-point point-eau-attache
      let meilleur meilleur-point-avec-eau
      ifelse meilleur = "aucun" [
        set statut "pas arrive"
        set hidden? true
        set menages-sans-solution-total menages-sans-solution-total + 1
        set arrivee-programmee ticks + 300 + random 300
      ] [
        set point-eau-attache meilleur
        set nombre-changements-borne-total nombre-changements-borne-total + 1
        set registre lput (list ticks "changement-borne" who ancien-point meilleur) registre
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
      let ancien-point point-eau-attache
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
        set registre lput (list ticks "changement-borne" who ancien-point meilleur) registre
      ]
    ] [
      ;; le point a encore de l'eau, juste une file longue : abandon classique
      ;; par impatience si l'attente devient trop longue
      set niveau-patience niveau-patience - 0.001
      if niveau-patience <= 0 [
        ;; MC : "Menage trop impatient ? -> change de borne" -- mais un
        ;; menage a bout de patience ne se redirige pas systematiquement :
        ;; une partie (30%) abandonne purement et simplement pour la
        ;; journee, plutot que d'essayer une autre borne.
        ifelse random-float 1.0 < 0.3 [
          set statut "pas arrive"
          set hidden? true
          set color yellow
          set nombre-abandons-total nombre-abandons-total + 1
          set registre lput (list ticks "abandon" who point-eau-attache) registre
          set arrivee-programmee ticks + 300 + random 300
        ] [
          let ancien-point point-eau-attache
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
            set registre lput (list ticks "changement-borne" who ancien-point meilleur) registre
          ]
        ]
      ]
    ]
  ]
  if statut = "en service" [
    ;; en train d'etre servi au robinet (remplissage progressif selon le
    ;; debit du robinet, cf gerer-file-fifo) -- le menage reste immobile ici
    ;; et "occupe" le robinet pendant ce temps, ce qui bloque les suivants
    ;; dans la file et fait donc apparaitre une vraie duree d'attente.
    set ticks-service-restants ticks-service-restants - 1
    if ticks-service-restants <= 0 [
      set statut "reparti"
      set compte-a-rebours 5
      set heading (heading + 180)  ;; repart en sens inverse du point d'eau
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

  ;; Un seul menage est servi A LA FOIS par robinet (statut "en service") :
  ;; s'il y en a deja un, on ne sert personne de plus ce tick -- c'est ca qui
  ;; cree une vraie file d'attente au lieu de vider toute la file en un tick.
  let deja-en-service any? menages with [point-eau-attache = point and statut = "en service"]

  if (rb != nobody) and (([niveau-actuel] of r) > 0) and (not deja-en-service) [
    if any? file [
      let premier min-one-of file [ticket-arrivee]
      let besoin-premier [besoin-restant] of premier
      ;; MC : "Stock faible ? -> rationnement automatique" -- si le
      ;; gestionnaire a detecte un niveau sous le seuil critique
      ;; (surveiller-stock), le plafond par passage est reduit de moitie
      ;; pour faire durer le reservoir plus longtemps.
      let plafond-effectif ifelse-value ([rationnement] of r) [ plafond-40L / 2 ] [ plafond-40L ]
      if [rationnement] of r [
        set nombre-rationnements-total nombre-rationnements-total + 1
      ]
      ;; borne par 3 facteurs : la capacite physique du bidon, le plafond
      ;; (normal ou reduit par rationnement), et ce qu'il lui reste
      ;; reellement a obtenir
      let quantite-demandee min (list ([capacite-bidon] of premier) plafond-effectif besoin-premier)
      let servi 0
      ask r [ set servi do-prelever quantite-demandee ]
      set menages-servis-total menages-servis-total + 1
      set menages-servis-ce-tick menages-servis-ce-tick + 1
      set volume-total-distribue volume-total-distribue + servi
      set somme-temps-attente somme-temps-attente + (ticks - [ticket-arrivee] of premier)
      set registre lput (list ticks "distribution" point servi ([who] of premier)) registre
      ask r [
        set nombre-services nombre-services + 1
        set volume-distribue volume-distribue + servi
      ]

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
          ;; couverture REELLE (menages distincts, pas evenements) : cf
          ;; nb-menages-uniques-servis-total plus haut
          if not deja-compte-aujourdhui [
            set nb-menages-uniques-servis-total nb-menages-uniques-servis-total + 1
            set deja-compte-aujourdhui true
          ]
        ] [
          ;; pas encore comble : revient vite dans la journee pour le reste
          ;; (cf MC 4.4 "tentative de second passage")
          set arrivee-programmee ticks + 30 + random 30
        ]
        ;; BUG CORRIGE (temps d'attente) : le menage repartait AUSSITOT servi
        ;; (statut "reparti" en un seul tick), donc le robinet etait libere
        ;; immediatement et le suivant en file servi le meme tick -- avec
        ;; ~100 menages et 1440 ticks, quasi personne n'attendait jamais.
        ;; Desormais il "occupe" le robinet pendant un temps proportionnel au
        ;; volume servi et au debit reel du robinet (1 tick par litre/debit),
        ;; ce qui fait s'accumuler une vraie file aux heures de pointe.
        set statut "en service"
        set ticks-service-restants (max (list 1 (ceiling (servi / [debit] of rb))))
      ]
    ]
  ]"""
        ),
        ObserverProcedure(
            name="gerer-pannes-robinet", params=[],
            code_action="""
  ask robinets [
    if etat = "ouvert" [
      if random 10000 < 2 [
        set etat "panne"
        set nombre-pannes-total nombre-pannes-total + 1
        set registre lput (list ticks "panne" id-point) registre
      ]
    ]
    if etat = "panne" [
      if random 100 < 5 [
        set etat "ouvert"
        set registre lput (list ticks "reparation" id-point) registre
      ]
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
        set nombre-remplissages-total nombre-remplissages-total + 1
        set registre lput (list ticks "remplissage" id-point "normal") registre
      ] [
        ifelse alea < 90 [
          ;; retard de livraison : remplissage partiel seulement (cf scenario 3.2 du MC)
          set niveau-actuel min (list capacite-max (niveau-actuel + capacite-max * 0.5))
          set nombre-remplissages-total nombre-remplissages-total + 1
          set registre lput (list ticks "remplissage" id-point "partiel") registre
        ] [
          ;; panne totale de livraison : aucun remplissage ce jour -- le
          ;; retour a la normale se joue tout seul au tirage du jour suivant
          set niveau-actuel niveau-actuel
          set registre lput (list ticks "remplissage" id-point "aucun") registre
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
            name="taux-utilisation-borne", params=["point"], reporter=True,
            code_action="""
  ;; part du volume total distribue qui est passee par ce point d'eau --
  ;; sert a reperer un point sur- ou sous-utilise par rapport aux autres
  let r one-of reservoirs with [id-point = point]
  if r = nobody [ report 0 ]
  ifelse volume-total-distribue > 0 [
    report ([volume-distribue] of r / volume-total-distribue) * 100
  ] [
    report 0
  ]"""
        ),
        ObserverProcedure(
            name="equite-ecart-utilisation", reporter=True,
            code_action="""
  ;; indicateur d'equite simple : ecart entre le point le plus sollicite et
  ;; le moins sollicite (en % du volume total distribue). Plus il est proche
  ;; de 0, plus la charge est repartie equitablement entre les 3 bornes ;
  ;; un ecart eleve signale qu'une borne est sur-utilisee pendant que
  ;; d'autres restent sous-utilisees.
  ifelse volume-total-distribue > 0 [
    let taux [taux-utilisation-borne id-point] of reservoirs
    report (max taux) - (min taux)
  ] [
    report 0
  ]"""
        ),
                ObserverProcedure(
            name="longueur-file", params=["point"], reporter=True,
            code_action="""
  ;; nombre de menages actuellement "en attente" a ce point -- alimente le
  ;; plot "longueur des files d'attente"
  report count menages with [point-eau-attache = point and statut = "en attente"]"""
        ),
        ObserverProcedure(
            name="afficher-statistiques", params=[],
            code_action="""
  print (word "Ticks ecoules : " ticks)
  print (word "Menages servis (evenements) : " menages-servis-total)
  print (word "Jamais servis (aucun point disponible) : " menages-sans-solution-total)
  print (word "Redirections par impatience : " menages-non-servis-total)
  print (word "Changements de borne (total) : " nombre-changements-borne-total)
  print (word "Abandons : " nombre-abandons-total)
  print (word "Distributions sous rationnement : " nombre-rationnements-total)
  print (word "Pannes robinet : " nombre-pannes-total)
  print (word "Remplissages JIRAMA : " nombre-remplissages-total)
  print (word "Volume total distribue (L) : " volume-total-distribue)
  print (word "Temps d'attente moyen (ticks) : " temps-attente-moyen)
  print (word "Taux de satisfaction (%) : " taux-satisfaction)"""
        ),
        ObserverProcedure(
            name="journee-terminee?", reporter=True,
            code_action="""
  ;; fin de journee des que la duree simulee est ecoulee, OU des que tous les
  ;; menages prevus ont ete servis au moins une fois -- le premier des deux
  ;; criteres qui survient (cf MC : "Fin de journee").
  ;; BUG CORRIGE (equite/couverture) : la condition comparait auparavant
  ;; menages-servis-total (un compteur d'EVENEMENTS, incremente aussi pour un
  ;; 2e passage du meme menage) a nb-menages-prevus (un nombre de MENAGES).
  ;; Un jour pouvait donc se terminer avec "100% servis" affiche alors que
  ;; certains menages n'avaient jamais ete servis, masques par d'autres
  ;; comptes deux fois. On utilise desormais nb-menages-uniques-servis-total,
  ;; qui ne compte chaque menage qu'une seule fois par jour simule.
  ifelse (ticks >= duree-journee-ticks) or
         ((nb-menages-prevus > 0) and (nb-menages-uniques-servis-total >= nb-menages-prevus)) [
    report true
  ] [
    report false
  ]"""
        ),
        ObserverProcedure(
            name="finaliser-journee", params=[],
            code_action="""
  ;; declenchee une seule fois (garde simulation-terminee) par go(), voir
  ;; generate_netlogo_code.py : evite de recalculer/reimprimer le bilan a
  ;; chaque tick une fois la journee terminee
  set simulation-terminee true
  afficher-bilan-journee"""
        ),
        ObserverProcedure(
            name="afficher-bilan-journee", params=[],
            code_action="""
  print "=========================================="
  print "BILAN DE FIN DE JOURNEE"
  print "=========================================="
  print (word "Ticks ecoules : " ticks "/" duree-journee-ticks)
  ifelse nb-menages-prevus > 0 [
    ;; nb-menages-uniques-servis-total (menages DISTINCTS), plus fiable que
    ;; menages-servis-total (evenements) pour juger la couverture reelle --
    ;; les deux sont affiches pour que l'ecart entre les deux soit visible.
    print (word "Menages servis (distincts) : " nb-menages-uniques-servis-total "/" nb-menages-prevus
      " (" (precision ((nb-menages-uniques-servis-total / nb-menages-prevus) * 100) 1) "%)")
    print (word "  dont evenements de service (visites + 2e passages) : " menages-servis-total)
  ] [
    print "Menages servis : n/d (aucun menage prevu)"
  ]
  print (word "Temps d'attente moyen (ticks) : " (precision temps-attente-moyen 1))
  print (word "Taux de satisfaction (%) : " (precision taux-satisfaction 1))
  print (word "Volume total distribue (L) : " (precision volume-total-distribue 1))
  print (word "Distributions sous rationnement : " nombre-rationnements-total)
  print (word "Pannes robinet : " nombre-pannes-total)
  print (word "Changements de borne (redirections) : " nombre-changements-borne-total)
  print (word "Abandons : " nombre-abandons-total)
  print (word "Remplissages JIRAMA : " nombre-remplissages-total)
  print (word "Ecart d'utilisation entre bornes (max - min, indicateur d'equite, %) : "
    (precision equite-ecart-utilisation 1))
  print "Detail par point d'eau :"
  ask reservoirs [
    print (word "  Point " id-point " : " (precision niveau-actuel 1) " / " capacite-max
      " L restants -- " nombre-services " distribution(s) ; " volume-distribue
      " L servis ; taux d'utilisation " (precision (taux-utilisation-borne id-point) 1) "%"
      (ifelse-value rationnement [" [rationnement actif]"] [""]))
  ]"""
        ),
    ]

    return species_list, globals_list, observer_procedures


# ---------------------------------------------------------------------------
# Demonstration : construction d'un Fokontany a 3 points d'eau (conforme au
# MC), puis transformation. metamodele_eau.py n'expose qu'un Fokontany a 1
# point dans son propre __main__ ; on en construit un complet ici sans
# modifier ce fichier.
#
# Scenarios experimentaux (pour comparer les resultats entre plusieurs
# executions NetLogo du meme modele) :
#   "normal"            : distribution courante, comportement d'origine
#   "forte_affluence"   : nb_menages est porte a 300 par defaut (au lieu de
#                         100) -- plus d'arrivees par heure de pointe, files
#                         d'attente plus longues et plus visibles
#   "penurie_reservoir"  : le point C demarre tres en-dessous de son seuil
#                         critique (au lieu d'un simple "un peu bas") --
#                         rationnement, redirections et abandons doivent
#                         apparaitre des les premieres minutes simulees
#   "panne_robinet"     : le robinet du point B demarre deja en panne --
#                         teste la suspension temporaire de distribution
#                         (et le rationnement en cascade sur A et C) des le
#                         debut de la journee
# ---------------------------------------------------------------------------
SCENARIOS_DISPONIBLES = ["normal", "forte_affluence", "penurie_reservoir", "panne_robinet"]


def construire_fokontany_exemple(nb_menages=100, scenario="normal", duree_journee_ticks=1440):
    """nb_menages est un PARAMETRE (au lieu d'une constante figee a 100) :
    plus de menages -> plus d'arrivees par heure de pointe (cf
    _horaire_arrivee) -> files d'attente plus longues et plus visibles a
    gerer-file-fifo, sans toucher au code. scenario choisit lequel des 4
    scenarios experimentaux de SCENARIOS_DISPONIBLES construire (voir
    commentaire ci-dessus pour le detail de chacun)."""
    if scenario not in SCENARIOS_DISPONIBLES:
        raise ValueError(f"scenario inconnu : {scenario!r} (valides : {SCENARIOS_DISPONIBLES})")

    if scenario == "forte_affluence" and nb_menages == 100:
        # nb_menages n'a pas ete explicitement augmente par l'appelant :
        # applique le multiplicateur par defaut du scenario
        nb_menages = 300

    niveaux = [1500.0, 1500.0, 750.0]       # borne C en penurie moderee, cf scenario 3.2 du MC
    seuils = [200.0, 200.0, 200.0]
    if scenario == "penurie_reservoir":
        niveaux = [1500.0, 1500.0, 50.0]    # bien en-dessous du seuil critique des le depart

    etats_robinets = ["ouvert", "ouvert", "ouvert"]
    if scenario == "panne_robinet":
        etats_robinets = ["ouvert", "panne", "ouvert"]

    fk = Fokontany(id=1, nomFokontany="Ambalavao", regleDistribution="FIFO")
    fk.etats_robinets = etats_robinets  # lu par transform_fokontany_to_netlogo (voir plus haut)
    fk.dureeJourneeTicks = duree_journee_ticks  # idem, cf Global("duree-journee-ticks", ...)

    for i in range(3):
        r = Reservoir(niveauActuel=niveaux[i], capaciteMax=1500.0, seuilCritique=seuils[i])
        fk.reservoirs.append(r)
        rb = RobinetBorneFontaine(id=i + 1, etat=etats_robinets[i], debit=1.0)
        rb.reservoirAlimente = r
        g = GestionnaireBorneFontaine(id=i + 1, nom=f"Gestionnaire {_lettre_point_eau(i)}")
        g.reservoirSurveille = r
        fk.gestionnaires.append(g)

    for i in range(nb_menages):
        m = Menage(id=i + 1, nom=f"Foyer {i + 1}",
                    niveauPatience=0.3 + (i % 8) * 0.1)  # varie entre 0.3 et 1.0
        m.pointEauAttache = fk.reservoirs[i % 3]  # repartition round-robin sur les 3 points
        fk.menages.append(m)

    return fk


if __name__ == "__main__":
    fokontany = construire_fokontany_exemple(scenario="normal")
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