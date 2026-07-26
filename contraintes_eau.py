from metamodele_eau import (
    Fokontany, Reservoir, Menage, FileAttente, Enregistrement,
    prelever, remplir, file_ajouter, preleverEau
)


class ViolationContrainte(Exception):
    """Equivalent d'une violation d'invariant OCL."""
    pass


# ---------------------------------------------------------------------------
# Les invariants, un par regle metier identifiee dans le MC
# (equivalent conceptuel d'un "context ... inv: ..." en OCL)
# ---------------------------------------------------------------------------

def inv_cardinalite_reservoirs(fokontany):
    # context Fokontany inv: self.reservoirs->size() >= 1 and <= 3
    n = len(fokontany.reservoirs)
    if not (1 <= n <= 3):
        raise ViolationContrainte(
            f"Fokontany {fokontany.nomFokontany}: {n} reservoirs, attendu entre 1 et 3")


def inv_niveau_reservoir_valide(reservoir):
    # context Reservoir inv: self.niveauActuel >= 0 and self.niveauActuel <= self.capaciteMax
    if reservoir.niveauActuel < 0:
        raise ViolationContrainte("Niveau du reservoir negatif")
    if reservoir.niveauActuel > reservoir.capaciteMax:
        raise ViolationContrainte("Niveau du reservoir superieur a sa capacite max")


def inv_regle_fifo_uniquement(fokontany):
    # context Fokontany inv: self.regleDistribution = 'FIFO'
    if fokontany.regleDistribution != "FIFO":
        raise ViolationContrainte(
            f"Regle '{fokontany.regleDistribution}' non autorisee : seul FIFO est permis "
            "(decision de cadrage : pas de priorite)")


def inv_plafond_40L(enregistrement):
    # context Enregistrement inv: self.quantite <= 40
    if enregistrement.quantite > 40.0:
        raise ViolationContrainte(
            f"Prelevement de {enregistrement.quantite}L depasse le plafond de 40L/foyer")


def valider_fokontany(fokontany):
    """Verifie l'ensemble des invariants sur un Fokontany et son sous-modele.
    Leve ViolationContrainte a la premiere regle non respectee."""
    inv_cardinalite_reservoirs(fokontany)
    inv_regle_fifo_uniquement(fokontany)
    for reservoir in fokontany.reservoirs:
        inv_niveau_reservoir_valide(reservoir)
    return True


if __name__ == "__main__":
    # --- Cas valide ---
    f1 = Fokontany(id=1, nomFokontany="Ambalavao", regleDistribution="FIFO")
    f1.reservoirs.append(Reservoir(niveauActuel=1500.0, capaciteMax=1500.0))
    f1.reservoirs.append(Reservoir(niveauActuel=800.0, capaciteMax=1500.0))
    print("Cas valide ->", valider_fokontany(f1))

    # --- Cas invalide : 4 reservoirs ---
    f2 = Fokontany(id=2, nomFokontany="Test4Reservoirs", regleDistribution="FIFO")
    for _ in range(4):
        f2.reservoirs.append(Reservoir(niveauActuel=100.0, capaciteMax=1500.0))
    try:
        valider_fokontany(f2)
        print("ERREUR: aurait du etre rejete")
    except ViolationContrainte as e:
        print("Rejet attendu (cardinalite) ->", e)

    # --- Cas invalide : regle de priorite reintroduite ---
    f3 = Fokontany(id=3, nomFokontany="TestPriorite", regleDistribution="Priorite")
    f3.reservoirs.append(Reservoir())
    try:
        valider_fokontany(f3)
        print("ERREUR: aurait du etre rejete")
    except ViolationContrainte as e:
        print("Rejet attendu (regle) ->", e)

    # --- Cas invalide : niveau negatif apres un prelevement mal controle ---
    r = Reservoir(niveauActuel=10.0, capaciteMax=1500.0)
    try:
        prelever(r, 50.0)   # la fonction metier bloque deja ce cas
    except ValueError as e:
        print("Bloque au niveau metier avant meme la validation ->", e)

    # --- Cas invalide : plafond de 40L depasse sur un enregistrement ---
    enr = Enregistrement(id=1, menageId=1, pointEauId=1, quantite=55.0)
    try:
        inv_plafond_40L(enr)
        print("ERREUR: aurait du etre rejete")
    except ViolationContrainte as e:
        print("Rejet attendu (plafond) ->", e)