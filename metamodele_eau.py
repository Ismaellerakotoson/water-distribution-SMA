from pyecore.ecore import EPackage, EClass, EAttribute, EReference
from pyecore.ecore import EString, EFloat, EInt

# ---------------------------------------------------------------------------
# 1. LE METAMODELE (niveau M2) -- toutes les EClass, sans methodes metier
#    (en dynamique, la logique metier se rajoute a part, voir plus bas)
# ---------------------------------------------------------------------------

eaupack = EPackage('eaupack', nsURI='http://eau.fokontany/1.0', nsPrefix='eau')

Bidon = EClass('Bidon')
Enregistrement = EClass('Enregistrement')
RobinetBorneFontaine = EClass('RobinetBorneFontaine')
Reservoir = EClass('Reservoir')
Fournisseur = EClass('Fournisseur')
GestionnaireBorneFontaine = EClass('GestionnaireBorneFontaine')
Fokontany = EClass('Fokontany')
RegistreDistribution = EClass('RegistreDistribution')
Menage = EClass('Menage')
FileAttente = EClass('FileAttente')

eaupack.eClassifiers.extend([
    Bidon, Enregistrement, RobinetBorneFontaine, Reservoir, Fournisseur,
    GestionnaireBorneFontaine, Fokontany, RegistreDistribution, Menage, FileAttente
])

# --- attributs ---
Bidon.eStructuralFeatures.append(EAttribute('id', EInt))
Bidon.eStructuralFeatures.append(EAttribute('capacite', EFloat, default_value=20.0))

Enregistrement.eStructuralFeatures.extend([
    EAttribute('id', EInt),
    EAttribute('menageId', EInt),
    EAttribute('pointEauId', EInt),
    EAttribute('quantite', EFloat),
    EAttribute('heure', EString),
    EAttribute('statut', EString, default_value="servi"),
])

RobinetBorneFontaine.eStructuralFeatures.extend([
    EAttribute('id', EInt),
    EAttribute('etat', EString, default_value="ferme"),
    EAttribute('debit', EFloat, default_value=1.0),
])

Reservoir.eStructuralFeatures.extend([
    EAttribute('niveauActuel', EFloat, default_value=1500.0),
    EAttribute('capaciteMax', EFloat, default_value=1500.0),
    EAttribute('seuilCritique', EFloat, default_value=200.0),
])

Fournisseur.eStructuralFeatures.append(EAttribute('calendrierLivraison', EString))

GestionnaireBorneFontaine.eStructuralFeatures.extend([
    EAttribute('id', EInt),
    EAttribute('nom', EString),
])

Fokontany.eStructuralFeatures.extend([
    EAttribute('id', EInt),
    EAttribute('nomFokontany', EString),
    EAttribute('regleDistribution', EString, default_value="FIFO"),
])

Menage.eStructuralFeatures.extend([
    EAttribute('id', EInt),
    EAttribute('nom', EString),
    EAttribute('niveauPatience', EFloat, default_value=1.0),
])

FileAttente.eStructuralFeatures.append(EAttribute('id', EInt))

# --- references (cardinalites tirees du diagramme de classes) ---
Menage.eStructuralFeatures.append(
    EReference('bidons', Bidon, upper=-1, lower=1, containment=True))

FileAttente.eStructuralFeatures.append(
    EReference('habitantsEnAttente', Menage, upper=-1))

RegistreDistribution.eStructuralFeatures.append(
    EReference('enregistrements', Enregistrement, upper=-1, containment=True))

Fokontany.eStructuralFeatures.append(
    EReference('reservoirs', Reservoir, upper=3, lower=1, containment=True))
Fokontany.eStructuralFeatures.append(
    EReference('gestionnaires', GestionnaireBorneFontaine, upper=3, lower=1, containment=True))
Fokontany.eStructuralFeatures.append(
    EReference(
        'menages',
        Menage,
        upper=-1,
        containment=True
    )
)

Menage.eStructuralFeatures.append(
    EReference('pointEauAttache', Reservoir, upper=1))  # rattachement par defaut (MC section 2.5)

GestionnaireBorneFontaine.eStructuralFeatures.append(
    EReference('reservoirSurveille', Reservoir, upper=1))
GestionnaireBorneFontaine.eStructuralFeatures.append(
    EReference('fileGeree', FileAttente, upper=1, containment=True))
GestionnaireBorneFontaine.eStructuralFeatures.append(
    EReference('registre', RegistreDistribution, upper=1, containment=True))

RobinetBorneFontaine.eStructuralFeatures.append(
    EReference('reservoirAlimente', Reservoir, upper=1))
RobinetBorneFontaine.eStructuralFeatures.append(
    EReference('fileAssociee', FileAttente, upper=1))

Fournisseur.eStructuralFeatures.append(
    EReference('reservoirsRemplis', Reservoir, upper=3))

# ---------------------------------------------------------------------------
# 2. LOGIQUE METIER -- en dynamique, on l'ajoute comme fonctions Python
#    separees plutot que comme methodes de classe (voir section suivante
#    pour les contraintes, meme logique)
# ---------------------------------------------------------------------------

def prelever(reservoir, quantite):
    if quantite > reservoir.niveauActuel:
        raise ValueError("Quantite demandee superieure au niveau disponible")
    reservoir.niveauActuel -= quantite

def remplir(reservoir, quantite):
    reservoir.niveauActuel = min(reservoir.capaciteMax, reservoir.niveauActuel + quantite)

def file_ajouter(file_attente, menage):
    file_attente.habitantsEnAttente.append(menage)

def file_retirer(file_attente, menage):
    if menage in file_attente.habitantsEnAttente:
        file_attente.habitantsEnAttente.remove(menage)

def file_premier(file_attente):
    return file_attente.habitantsEnAttente[0] if file_attente.habitantsEnAttente else None

def preleverEau(menage, reservoir, quantite):
    MAX_PAR_FOYER = 40.0
    if quantite > MAX_PAR_FOYER:
        raise ValueError("Depasse le plafond de 40L/foyer")
    prelever(reservoir, quantite)


# ---------------------------------------------------------------------------
# 3. TEST : instanciation d'un point d'eau complet (M1)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    fokontany = Fokontany(id=1, nomFokontany="Ambalavao", regleDistribution="FIFO")

    reservoir_a = Reservoir(niveauActuel=1500.0, capaciteMax=1500.0, seuilCritique=200.0)
    fokontany.reservoirs.append(reservoir_a)

    robinet_a = RobinetBorneFontaine(id=1, etat="ferme", debit=1.0)
    file_a = FileAttente(id=1)
    robinet_a.reservoirAlimente = reservoir_a
    robinet_a.fileAssociee = file_a

    gestionnaire_a = GestionnaireBorneFontaine(id=1, nom="Rakoto")
    gestionnaire_a.reservoirSurveille = reservoir_a
    gestionnaire_a.fileGeree = file_a
    fokontany.gestionnaires.append(gestionnaire_a)

    menage1 = Menage(id=1, nom="Famille Rasoa", niveauPatience=0.5)
    fokontany.menages.append(menage1)
    menage1.bidons.append(Bidon(id=1, capacite=20.0))
    file_ajouter(file_a, menage1)

    print("Fokontany:", fokontany.nomFokontany, "| Regle:", fokontany.regleDistribution)
    print("Reservoirs rattaches:", len(fokontany.reservoirs))
    print("Premier de la file:", file_premier(file_a).nom)

    robinet_a.etat = "ouvert"
    preleverEau(menage1, reservoir_a, 40.0)
    print("Niveau apres prelevement:", reservoir_a.niveauActuel)

    # conformite
    print("reservoir_a.eClass ==", reservoir_a.eClass.name)
    print("menage1 est bien un Menage:", menage1.eClass is Menage)

    # test de la cardinalite max (doit refuser un 4e reservoir)
    try:
        for _ in range(3):
            fokontany.reservoirs.append(Reservoir())
        print("ATTENTION: la cardinalite max=3 n'a pas ete respectee !")
    except Exception as e:
        print("Cardinalite max=3 bien respectee, erreur attendue:", type(e).__name__)