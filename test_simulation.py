# Simulation complète sans interface graphique
from Arbirtre import Arbirtre
from Battlefield import Battlefield
from placement import creer_carrhae
from SimpleIA import MajorBedlam

DT = 0.05

battlefield = Battlefield()
creer_carrhae(battlefield)
arbitre = Arbirtre(battlefield, MajorBedlam("romain"), MajorBedlam("parthe"))

while arbitre.resultat is None:
    arbitre.update(DT)

vivants = {t: len(battlefield.get_units_by_team(t)) for t in ("romain", "parthe")}
print(f"Résultat : {arbitre.resultat} à t={arbitre.temps:.1f}s, survivants {vivants}")
assert arbitre.resultat in ("romain", "parthe", "nul")