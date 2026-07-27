"""
metamodele_agent.py

Métamodèle cible (PSM) pour une simulation NetLogo.

Il sert de cible à la transformation M2M :

    Modèle Eau (PIM)
            ↓
transformation_m2m_netlogo.py
            ↓
Métamodèle Agent (PSM)
            ↓
Génération NetLogo
"""

from dataclasses import dataclass, field
from typing import List, Optional, Any


# ==========================================================
# Variables
# ==========================================================

@dataclass
class Var:
    """
    Variable d'une espèce NetLogo.
    Exemple :
        niveau-actuel
        capacite-max
        statut
    """
    name: str
    default: Any = None


# ==========================================================
# Réflexe
# ==========================================================

@dataclass
class Reflex:
    """
    Comportement d'un agent.

    Exemple :
        demander-eau
        do-prelever
    """
    name: str

    params: List[str] = field(default_factory=list)

    code_action: str = ""

    reporter: bool = False


# ==========================================================
# Espèce (breed)
# ==========================================================

@dataclass
class Species:
    """
    Correspond à une breed NetLogo.

    Exemple :

        breed [menages menage]

    """

    name: str

    variables: List[Var] = field(default_factory=list)

    reflexes: List[Reflex] = field(default_factory=list)

    instances: List[dict] = field(default_factory=list)

    main_reflex: Optional[str] = None


# ==========================================================
# Variables globales
# ==========================================================

@dataclass
class Global:
    """
    Variable globale NetLogo.

    Exemple :

        globals [
            plafond-40L
            registre
        ]
    """

    name: str

    default: Any = None


# ==========================================================
# Procédures observer
# ==========================================================

@dataclass
class ObserverProcedure:
    """
    Procédure exécutée par l'observer.

    Exemple :

        to gerer-file-fifo
        ...
        end
    """

    name: str

    params: List[str] = field(default_factory=list)

    code_action: str = ""

    reporter: bool = False  # True -> genere "to-report" au lieu de "to"


# ==========================================================
# Modèle complet
# ==========================================================

@dataclass
class AgentModel:
    """
    Représentation complète du modèle NetLogo généré.

    Elle regroupe :

        - les breeds
        - les globals
        - les procédures observer
    """

    species: List[Species] = field(default_factory=list)

    globals: List[Global] = field(default_factory=list)

    observer_procedures: List[ObserverProcedure] = field(default_factory=list)

    def add_species(self, species: Species):
        self.species.append(species)

    def add_global(self, global_var: Global):
        self.globals.append(global_var)

    def add_observer(self, procedure: ObserverProcedure):
        self.observer_procedures.append(procedure)