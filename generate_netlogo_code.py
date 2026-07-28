"""
generate_netlogo_code.py -- transformation M2T : PSM (species_list, globals_list,
observer_procedures produits par transformation_m2m_netlogo.py) -> code NetLogo executable.

Corrections apportees par rapport a la version precedente :
- La fonction ignorait totalement globals_list et observer_procedures (signature
  a un seul parametre) : ni les variables globales, ni gerer-file-fifo, ni
  jirama-remplir-reservoirs n'apparaissaient jamais dans le code genere. La
  regle FIFO et le remplissage JIRAMA -- le coeur de la simulation -- etaient
  donc totalement absents du fichier produit.
- Le setup ignorait les instances reelles du modele ("create-reservoirs 1",
  "create-menages 15" fixes en dur) : desormais un bloc create-<breed> est
  genere par instance reelle de species.instances, avec les vraies valeurs
  issues du modele source.
- 2 des 4 breeds (robinets, gestionnaires) n'etaient jamais instanciees dans
  setup (seulement declarees). Corrige : toutes les breeds avec instances sont
  couvertes.
- "set xy-coords 0 0" utilisait un nom de variable jamais declare et une
  syntaxe invalide (NetLogo utilise le primitif "setxy", pas "set xy-coords").
  Supprime.
- "set niveauPatience 1.0" ne correspondait a aucune variable declaree
  ("niveau-patience" avec un tiret, pas un camelCase) : provoquait une erreur
  de compilation NetLogo. Corrige en generant "set" a partir des noms de Var
  reellement declares.
- Les Reflex ignoraient completement les champs "params" et "reporter" :
  do-prelever (qui a besoin de [quantite] et doit etre un to-report puisqu'il
  fait "report") etait genere comme "to do-prelever" sans parametre, invalide.
  Corrige : reporter=True -> "to-report", params -> "[params]".
- go() n'appelait jamais gerer-file-fifo ni jirama-remplir-reservoirs :
  meme presentes dans le fichier, ces procedures n'auraient jamais ete
  executees pendant la simulation. Corrige.
- go() tournait indefiniment (le forever button de NetLogo ne s'arretait
  jamais), sans notion de "fin de journee". Ajout en tete de go() d'un test
  sur journee-terminee? (defini dans transformation_m2m_netlogo.py) qui
  declenche finaliser-journee puis "stop" une seule fois la journee finie.
- Le setup ne renseignait jamais nb-menages-prevus (utilise par
  journee-terminee? pour savoir quand "tous les menages prevus ont ete
  traites") : ajout dans POST_ALL_INSTANCES, execute juste apres la creation
  de tous les menages.
- Sans exclusion explicite, finaliser-journee/afficher-bilan-journee
  auraient ete rappelees a CHAQUE tick par la boucle generique de go() (comme
  n'importe quel ObserverProcedure sans parametre) au lieu d'une seule fois
  en fin de journee -- idem pour afficher-statistiques, qui aurait sinon
  spamme la console a chaque tick. Corrige par une liste d'exclusion.
- Rien ne permettait de comparer plusieurs situations (affluence normale vs
  forte affluence vs penurie vs panne) : le script ne generait qu'un seul
  scenario fige. Ajout du support des scenarios de
  transformation_m2m_netlogo.SCENARIOS_DISPONIBLES en argument CLI, avec un
  fichier .nls/.nlogo distinct par scenario (mode "tous" pour les generer
  d'un coup).
- Le fichier genere n'etait qu'un .nls (procedures seules), jamais ouvrable
  directement dans NetLogo Desktop, et sans aucun graphique/moniteur pour
  suivre la simulation en direct. Ajout de assembler_fichier_nlogo() /
  generer_widgets_interface() qui produisent un .nlogo complet (boutons
  setup/go, moniteurs des indicateurs cles, graphiques niveau des
  reservoirs / longueur des files / menages servis par tick).
- Le script plantait (NameError: species_sma) car il n'importait/executait
  jamais la transformation M2M en amont. Corrige : appel explicite a
  transform_fokontany_to_netlogo().
"""

from transformation_m2m_netlogo import transform_fokontany_to_netlogo, construire_fokontany_exemple
from contraintes_eau import ViolationContrainte


# ---------------------------------------------------------------------------
# Formatage des valeurs Python -> litteraux NetLogo
# ---------------------------------------------------------------------------

def _fmt_valeur(v):
    """NetLogo n'a pas de virgules dans ses listes et exige des guillemets
    explicites pour les chaines. Les valeurs deja pre-formatees par la
    transformation M2M (ex: '"ouvert"') sont laissees telles quelles ;
    les chaines brutes (ex: 'A') sont automatiquement mises entre guillemets."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, str):
        if v.startswith('"') and v.endswith('"'):
            return v
        return f'"{v}"'
    return str(v)


# ---------------------------------------------------------------------------
# Generation par blocs
# ---------------------------------------------------------------------------

def generer_bloc_globals(globals_list):
    noms = "\n".join(f"  {g.name}" for g in globals_list)
    return f"globals [\n{noms}\n]"


def generer_bloc_breeds(species_list):
    lignes = []
    for spec in species_list:
        singulier = spec.name[:-1] if spec.name.endswith('s') else spec.name
        lignes.append(f"breed [{spec.name} {singulier}]")
    return "\n".join(lignes)


def generer_bloc_own(species_list):
    lignes = []
    for spec in species_list:
        vars_str = " ".join(v.name for v in spec.variables)
        lignes.append(f"{spec.name}-own [ {vars_str} ]")
    return "\n".join(lignes)


# ---------------------------------------------------------------------------
# Rendu visuel (couche M2T uniquement -- ne fait pas partie du PSM produit
# par transformation_m2m_netlogo.py, car ce sont des choix de presentation,
# pas des choix de modelisation). Objectif : rendre la simulation lisible
# sans avoir a interroger le command center pour comprendre ce qui se passe.
# ---------------------------------------------------------------------------

POST_CREATION = {
    # les reservoirs sont l'ancrage visuel : forme distincte, couleur qui
    # reflete leur niveau d'eau (bleu vif = plein, bleu fonce = presque vide),
    # et un label id-point (A/B/C) affiche a cote de chaque reservoir -- c'est
    # necessaire pour verifier visuellement le scenario 3.2 du MC (penurie
    # ASYMETRIQUE : c'est specifiquement le point A qui souffre, B et C
    # continuant normalement -- sans label, impossible de distinguer les 3
    # reservoirs a l'oeil sur la vue).
    "reservoirs": [
        'set shape "cylinder"',
        "set size 3",
        "set color scale-color blue niveau-actuel 0 capacite-max",
        "set label id-point",
        "set label-color black",
    ],
    # robinets et gestionnaires sont fusionnes visuellement avec leur
    # reservoir associe (cf. mapping documente : 1-a-1 strict) -> masques
    # pour ne pas encombrer la vue, mais toujours actifs en arriere-plan
    "robinets": ["set hidden? true"],
    "gestionnaires": ["set hidden? true"],
    # chaque menage n'a plus besoin d'etre positionne a la creation : il est
    # cree masque, et c'est sa transition "pas arrive" -> "en approche" (dans
    # demander-eau) qui le fait apparaitre au loin puis marcher vers son point
    # d'eau -- l'ancien positionnement immediat ici masquait justement le
    # probleme signale (aucune approche visible).
    # BUG CORRIGE : les menages restaient a la position par defaut (0,0) de
    # NetLogo jusqu'a leur premiere approche. Comme "meilleur-point-avec-eau"
    # choisit par distance reelle, TOUS les menages evaluaient cette distance
    # depuis (0,0) -- exactement le meme point pour tout le monde -- et donc
    # convergeaient tous vers le MEME reservoir le plus proche de l'origine,
    # peu importe leur propre affectation d'origine. Positionner chacun pres
    # de son point d'eau assigne des la creation (meme masque) donne a chacun
    # une position de depart realiste, cout de cette premiere decision.
    "menages": [
        'set shape "person"',
        "set color yellow",
        "set hidden? true",  # reste masque tant que statut = "pas arrive"
        "let mon-point-natal point-eau-attache",
        "let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]",
        "if reservoir-natal != nobody [ move-to reservoir-natal ]",
    ],
}

POST_ALL_INSTANCES = {
    # positionne les points d'eau en cercle une fois qu'ils existent tous --
    # doit s'executer apres la boucle de creation, pas a l'interieur
    "reservoirs": ["layout-circle reservoirs 8"],
    # nb-menages-prevus sert de reference a journee-terminee? ("tous les
    # menages prevus ont ete traites") -- doit etre lu apres coup (count
    # menages), pas fixe en dur, pour rester valide quel que soit nb_menages
    "menages": ["set nb-menages-prevus count menages"],
}


def generer_bloc_setup(species_list, globals_list):
    lignes = ["to setup", "  clear-all", ""]

    for g in globals_list:
        lignes.append(f"  set {g.name} {g.default}")
    lignes.append("")

    for spec in species_list:
        if not spec.instances:
            continue
        lignes.append(f"  ;; -- {spec.name} ({len(spec.instances)} instance(s) du modele) --")
        for inst in spec.instances:
            lignes.append(f"  create-{spec.name} 1 [")
            for var in spec.variables:
                if var.name in inst:
                    lignes.append(f"    set {var.name} {_fmt_valeur(inst[var.name])}")
                elif var.default is not None:
                    lignes.append(f"    set {var.name} {_fmt_valeur(var.default)}")
            for ligne_rendu in POST_CREATION.get(spec.name, []):
                lignes.append(f"    {ligne_rendu}")
            lignes.append("  ]")
        for ligne_post in POST_ALL_INSTANCES.get(spec.name, []):
            lignes.append(f"  {ligne_post}")
        lignes.append("")

    lignes.append("  reset-ticks")
    lignes.append("end")
    return "\n".join(lignes)


#: procedures observer sans parametre qui ne doivent PAS etre rappelees a
#: chaque tick par la boucle generique ci-dessous : elles ne s'executent
#: qu'une fois, au moment de la fin de journee (cf bloc ajoute en tete de
#: go()), ou a la demande depuis le command center.
PROCEDURES_HORS_BOUCLE_PAR_TICK = {"finaliser-journee", "afficher-bilan-journee", "afficher-statistiques"}


def generer_bloc_go(species_list, observer_procedures):
    lignes = [
        "to go",
        "",
        "  ;; -- MC : \"Fin de journee\" -- des que la journee simulee est",
        "  ;; terminee (duree ecoulee ou tous les menages prevus traites), on",
        "  ;; calcule le bilan UNE SEULE FOIS (garde simulation-terminee) puis",
        "  ;; on arrete la simulation.",
        "  if journee-terminee? [",
        "    if not simulation-terminee [",
        "      finaliser-journee",
        "    ]",
        "    stop",
        "  ]",
        "",
        "  ;; remis a 0 CHAQUE tick (avant toute distribution) : alimente le plot",
        "  ;; \"menages servis par tick\", contrairement a menages-servis-total qui",
        "  ;; est cumulatif sur toute la journee",
        "  set menages-servis-ce-tick 0",
        "",
    ]
    for spec in species_list:
        if spec.main_reflex:
            lignes.append(f"  ask {spec.name} [ {spec.main_reflex} ]")
    for obs in observer_procedures:
        if obs.reporter:
            continue  # les to-report ne se lancent pas seuls dans go ; on les
            # appelle a la demande (print stat-xyz) depuis le command center
        if obs.name in PROCEDURES_HORS_BOUCLE_PAR_TICK:
            continue
        if obs.params:
            # convention : un observer parametre par un identifiant de point
            # d'eau est appele une fois par reservoir existant (id-point)
            lignes.append(f"  foreach [id-point] of reservoirs [ pt -> {obs.name} pt ]")
        else:
            lignes.append(f"  {obs.name}")
    if any(spec.name == "reservoirs" for spec in species_list):
        # recolore chaque reservoir a chaque tick pour que la couleur reste
        # fidele au niveau d'eau courant (fixee une seule fois a la creation,
        # elle deviendrait fausse des le premier prelevement sinon)
        lignes.append("  ask reservoirs [")
        lignes.append("    set color scale-color blue niveau-actuel 0 capacite-max")
        lignes.append("    set size (1 + 2 * (niveau-actuel / capacite-max))")
        lignes.append('    set label (word id-point " " (round niveau-actuel) "L")')
        lignes.append("  ]")
    if any(spec.name == "robinets" for spec in species_list):
        # indicateur visuel de panne : le reservoir devient gris tant que son
        # robinet associe est en panne, par-dessus la couleur de niveau
        lignes.append('  ask robinets with [etat = "panne"] [')
        lignes.append("    let mon-reservoir reservoir-associe")
        lignes.append('    ask reservoirs with [id-point = mon-reservoir] [ set color gray ]')
        lignes.append("  ]")
    lignes.append("  tick")
    lignes.append("end")
    return "\n".join(lignes)


def generer_bloc_procedures(species_list, observer_procedures):
    blocs = []
    for spec in species_list:
        for r in spec.reflexes:
            entete = "to-report" if r.reporter else "to"
            params = f" [{' '.join(r.params)}]" if r.params else ""
            blocs.append(f"{entete} {r.name}{params}{r.code_action}\nend")
    for obs in observer_procedures:
        entete = "to-report" if obs.reporter else "to"
        params = f" [{' '.join(obs.params)}]" if obs.params else ""
        blocs.append(f"{entete} {obs.name}{params}{obs.code_action}\nend")
    return "\n\n".join(blocs)


def generate_netlogo_code(species_list, globals_list, observer_procedures):
    parties = [
        ";; ===============================================",
        ";; Code genere automatiquement par la chaine IDM",
        ";; PIM (Ecore, metamodele_eau.py)",
        ";;   -> M2M (transformation_m2m_netlogo.py)",
        ";;   -> PSM (metamodele_agent.py)",
        ";;   -> M2T (ce fichier)",
        ";; ===============================================",
        "",
        generer_bloc_globals(globals_list),
        "",
        generer_bloc_breeds(species_list),
        generer_bloc_own(species_list),
        "",
        ";; --- INITIALISATION ---",
        generer_bloc_setup(species_list, globals_list),
        "",
        ";; --- BOUCLE DE SIMULATION ---",
        generer_bloc_go(species_list, observer_procedures),
        "",
        ";; --- PROCEDURES ET COMPORTEMENTS ---",
        generer_bloc_procedures(species_list, observer_procedures),
        "",
    ]
    return "\n".join(parties)


# ---------------------------------------------------------------------------
# Interface NetLogo (.nlogo complet : boutons + moniteurs + graphiques) --
# couche M2T optionnelle, en plus du fichier .nls (procedures seules)
# genere plus haut. Un .nlogo est le format natif "ouvrable directement" par
# NetLogo Desktop (double-clic) ; un .nls ne contient que le code et doit
# normalement etre inclus (__includes) dans un .nlogo deja muni de son
# interface -- ce que cette section automatise desormais.
#
# ATTENTION : cette section n'a pas pu etre validee contre une installation
# NetLogo reelle dans cet environnement de generation (aucun binaire NetLogo
# disponible ici, seulement Python). Si un widget s'affiche mal a
# l'ouverture, ouvrir le fichier dans NetLogo Desktop puis le re-sauvegarder
# normalise generalement le format ; sinon, le rapporteur/la commande de
# chaque widget concerne (visible dans la colonne de droite de l'onglet
# Interface) peut etre recopie a la main dans un widget cree manuellement.
# ---------------------------------------------------------------------------

def _bloc_bouton(x1, y1, x2, y2, label, commande, forever=False):
    return "\n".join([
        "BUTTON", str(x1), str(y1), str(x2), str(y2),
        label, commande,
        "T" if forever else "NIL",
        "1", "T", "OBSERVER", "NIL", "NIL", "NIL", "NIL", "1",
    ])


def _bloc_moniteur(x1, y1, x2, y2, label, reporter, decimales=1):
    return "\n".join([
        "MONITOR", str(x1), str(y1), str(x2), str(y2),
        label, reporter, str(decimales), "1", "11",
    ])


def _bloc_plot(x1, y1, x2, y2, titre, x_label, y_label, pens):
    """pens : liste de (nom, couleur_netlogo, code_a_tracer)."""
    lignes = [
        "PLOT", str(x1), str(y1), str(x2), str(y2),
        titre, x_label, y_label,
        "0.0", "10.0", "0.0", "10.0",
        "true", "true", '"" ""',
        "PENS",
    ]
    for nom, couleur, code in pens:
        lignes.append(f'"{nom}" 1.0 0 {couleur} true "" "{code}"')
    return "\n".join(lignes)


def generer_widgets_interface():
    """Boutons setup/go, moniteurs des principaux indicateurs, et 3
    graphiques : niveau des reservoirs, longueur des files d'attente,
    menages servis par tick (les 3 explicitement demandes)."""
    widgets = ["\n".join([
        "GRAPHICS-WINDOW", "210", "10", "647", "448",
        "-1", "-1", "13.0", "1", "10", "1", "1", "1", "0", "1", "1", "1",
        "-16", "16", "-16", "16", "0", "0", "1", "ticks", "30.0",
    ])]

    widgets.append(_bloc_bouton(10, 10, 100, 43, "NIL", "setup"))
    widgets.append(_bloc_bouton(10, 48, 100, 81, "NIL", "go", forever=True))

    widgets.append(_bloc_moniteur(10, 90, 190, 135, "Temps attente moyen (ticks)", "temps-attente-moyen"))
    widgets.append(_bloc_moniteur(10, 140, 190, 185, "Taux de satisfaction (%)", "taux-satisfaction"))
    widgets.append(_bloc_moniteur(10, 190, 190, 235, "Volume total distribue (L)", "volume-total-distribue", 0))
    widgets.append(_bloc_moniteur(10, 240, 190, 285, "Distributions sous rationnement", "nombre-rationnements-total", 0))
    widgets.append(_bloc_moniteur(10, 290, 190, 335, "Pannes robinet", "nombre-pannes-total", 0))
    widgets.append(_bloc_moniteur(10, 340, 190, 385, "Abandons", "nombre-abandons-total", 0))
    widgets.append(_bloc_moniteur(10, 390, 190, 435, "Remplissages JIRAMA", "nombre-remplissages-total", 0))

    widgets.append(_bloc_plot(
        205, 460, 555, 660, "Niveau des reservoirs", "ticks", "litres",
        [
            ("A", "-13345367", 'plot [niveau-actuel] of one-of reservoirs with [id-point = "A"]'),
            ("B", "-2674135", 'plot [niveau-actuel] of one-of reservoirs with [id-point = "B"]'),
            ("C", "-10899396", 'plot [niveau-actuel] of one-of reservoirs with [id-point = "C"]'),
        ],
    ))
    widgets.append(_bloc_plot(
        560, 460, 910, 660, "Longueur des files d'attente", "ticks", "menages en attente",
        [
            ("A", "-13345367", 'plot longueur-file "A"'),
            ("B", "-2674135", 'plot longueur-file "B"'),
            ("C", "-10899396", 'plot longueur-file "C"'),
        ],
    ))
    widgets.append(_bloc_plot(
        915, 460, 1200, 660, "Menages servis par tick", "ticks", "menages",
        [("servis", "-13840069", "plot menages-servis-ce-tick")],
    ))

    return "\n\n".join(widgets)


def assembler_fichier_nlogo(code_netlogo):
    """Assemble un .nlogo complet (code + interface) a partir du code genere
    par generate_netlogo_code(). Sections info/shapes/version/etc. laissees
    vides ou par defaut -- NetLogo les recree/les ignore sans probleme a la
    prochaine sauvegarde si necessaire."""
    sections = [
        code_netlogo,
        generer_widgets_interface(),
        "",                  # info (onglet Info, documentation du modele)
        "",                  # formes de tortues personnalisees (vide = formes par defaut)
        "NetLogo 6.4.0",
        "",                  # preview commands
        "",                  # system dynamics modeler (non utilise ici)
        "",                  # BehaviorSpace (experiments a definir dans NetLogo, voir scenarios)
        "",                  # HubNet client interface (non utilise)
        "",                  # link shapes (non utilise, pas de liens dans ce modele)
        "0",                 # model settings
        "0",                 # ticks affiches au demarrage
    ]
    return "\n@#$#$#$#$\n".join(sections)


# ---------------------------------------------------------------------------
# Verifications syntaxiques minimales (idem transform_to_netlogo.py) :
# n'attrape pas toutes les erreurs NetLogo possibles, mais bloque les plus
# frequentes generees automatiquement (crochets non fermes, virgules
# parasites dans les listes).
# ---------------------------------------------------------------------------

def _retirer_commentaires(code):
    lignes = []
    for ligne in code.split("\n"):
        idx = ligne.find(";;")
        lignes.append(ligne if idx == -1 else ligne[:idx])
    return "\n".join(lignes)


def verifier_equilibre(code):
    code = _retirer_commentaires(code)
    paires = {'[': ']', '(': ')'}
    pile = []
    for i, ch in enumerate(code):
        if ch in paires:
            pile.append((ch, i))
        elif ch in paires.values():
            if not pile:
                raise SyntaxError(f"Fermeture inattendue '{ch}' a la position {i}")
            ouvert, _ = pile.pop()
            if paires[ouvert] != ch:
                raise SyntaxError(f"Desequilibre : '{ouvert}' ferme par '{ch}' a la position {i}")
    if pile:
        raise SyntaxError(f"Non ferme(s) : {pile}")
    return True


def verifier_pas_de_virgules_dans_listes(code):
    code = _retirer_commentaires(code)
    profondeur = 0
    for i, ch in enumerate(code):
        if ch == '[':
            profondeur += 1
        elif ch == ']':
            profondeur -= 1
        elif ch == ',' and profondeur > 0:
            raise SyntaxError(f"Virgule invalide dans une liste NetLogo a la position {i}")
    return True


# ---------------------------------------------------------------------------
# Execution
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys

    from transformation_m2m_netlogo import SCENARIOS_DISPONIBLES

    # Usage : python generate_netlogo_code.py [nb_menages] [scenario]
    # scenario in {"normal", "forte_affluence", "penurie_reservoir",
    #              "panne_robinet", "tous"} -- "tous" genere les 4 scenarios
    # d'affilee (un couple .nls/.nlogo chacun) pour pouvoir comparer leurs
    # resultats une fois executes dans NetLogo.
    nb_menages_arg = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    scenario_arg = sys.argv[2] if len(sys.argv) > 2 else "normal"
    duree_ticks_arg = int(sys.argv[3]) if len(sys.argv) > 3 else 1440  # 1440 = 1 journee (1 tick = 1 minute)

    if scenario_arg == "tous":
        scenarios_a_generer = SCENARIOS_DISPONIBLES
    elif scenario_arg in SCENARIOS_DISPONIBLES:
        scenarios_a_generer = [scenario_arg]
    else:
        print(f"Scenario inconnu : {scenario_arg!r} (valides : {SCENARIOS_DISPONIBLES + ['tous']})")
        raise SystemExit(1)

    for scenario in scenarios_a_generer:
        print(f"\n=== Scenario : {scenario} ===")
        fokontany = construire_fokontany_exemple(nb_menages=nb_menages_arg, scenario=scenario,
                                                  duree_journee_ticks=duree_ticks_arg)

        try:
            species_sma, globals_sma, observers_sma = transform_fokontany_to_netlogo(fokontany)
        except ViolationContrainte as e:
            print("Transformation refusee -- modele source invalide :", e)
            continue

        code_netlogo = generate_netlogo_code(species_sma, globals_sma, observers_sma)

        print("Verification de l'equilibre des crochets/parentheses...")
        verifier_equilibre(code_netlogo)
        print("  -> equilibre correct.")

        print("Verification de l'absence de virgules dans les listes NetLogo...")
        verifier_pas_de_virgules_dans_listes(code_netlogo)
        print("  -> aucune virgule parasite.")

        nom_base = f"simulation_eau_{scenario}"

        with open(f"{nom_base}.nls", "w", encoding="utf-8") as f:
            f.write(code_netlogo)

        fichier_nlogo = assembler_fichier_nlogo(code_netlogo)
        with open(f"{nom_base}.nlogo", "w", encoding="utf-8") as f:
            f.write(fichier_nlogo)

        print(f"Fichiers generes : {nom_base}.nls (code seul) / {nom_base}.nlogo (modele complet, a ouvrir directement dans NetLogo)")
        print(f"Nombre de lignes (code) : {len(code_netlogo.splitlines())}")
        print(f"Breeds : {[s.name for s in species_sma]}")
        print(f"Instances totales : {sum(len(s.instances) for s in species_sma)}")

    if scenario_arg == "tous":
        print("\nPour comparer : ouvrir chaque simulation_eau_<scenario>.nlogo dans NetLogo, "
              "lancer setup puis go (la simulation s'arrete seule en fin de journee et "
              "affiche le bilan dans le command center), et relever les indicateurs affiches.")