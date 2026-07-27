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


def generer_bloc_go(species_list, observer_procedures):
    lignes = ["to go"]
    for spec in species_list:
        if spec.main_reflex:
            lignes.append(f"  ask {spec.name} [ {spec.main_reflex} ]")
    for obs in observer_procedures:
        if obs.reporter:
            continue  # les to-report ne se lancent pas seuls dans go ; on les
            # appelle a la demande (print stat-xyz) depuis le command center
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

    # Parametre du nombre de menages : `python generate_netlogo_code.py 300`
    # genere une simulation avec 300 foyers (plus d'affluence -> files
    # d'attente plus longues). Sans argument, comportement inchange (100).
    nb_menages = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    fokontany = construire_fokontany_exemple(nb_menages=nb_menages)

    try:
        species_sma, globals_sma, observers_sma = transform_fokontany_to_netlogo(fokontany)
    except ViolationContrainte as e:
        print("Transformation refusee -- modele source invalide :", e)
        raise SystemExit(1)

    code_netlogo = generate_netlogo_code(species_sma, globals_sma, observers_sma)

    print("Verification de l'equilibre des crochets/parentheses...")
    verifier_equilibre(code_netlogo)
    print("  -> equilibre correct.")

    print("Verification de l'absence de virgules dans les listes NetLogo...")
    verifier_pas_de_virgules_dans_listes(code_netlogo)
    print("  -> aucune virgule parasite.\n")

    with open("simulation_eau.nls", "w", encoding="utf-8") as f:
        f.write(code_netlogo)

    print("Fichier genere : simulation_eau.nls")
    print(f"Nombre de lignes : {len(code_netlogo.splitlines())}")
    print(f"Breeds : {[s.name for s in species_sma]}")
    print(f"Instances totales : {sum(len(s.instances) for s in species_sma)}")