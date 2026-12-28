from time import perf_counter
import Arbitre
from Battlefield import Battlefield
from SimpleIA import MajorBedlam
from placement import creer_carrhae

class IAChronometree:
    """Mesure le temps passé dans les décisions de l'IA."""

    def __init__(self, ia):
        self.ia = ia
        self.cumul_ms = 0.0
        self.total_ms = 0.0

    def decider(self, unites):
        debut = perf_counter()
        ordres = self.ia.decider(unites)
        duree = (perf_counter() - debut) * 1000

        self.cumul_ms += duree
        self.total_ms += duree
        return ordres

def Carrhae(
        roman_ai=None,
        parthian_ai=None,
        n_legionaires = 60,
        n_cataphracts= 20,
        n_trebuchets = 3,
        n_Archers = 20,
        roman_start_positions = "W",
        headless = True,
        speed = 1,
):
    battlefield = Battlefield()
    creer_carrhae(battlefield, n_legionaires, n_trebuchets, n_cataphracts, n_Archers, roman_start_positions)
    ia_r = IAChronometree(
        roman_ai if roman_ai is not None else MajorBedlam("romain")
    )
    ia_p = IAChronometree(
        parthian_ai if parthian_ai is not None else MajorBedlam("parthe")
    )
    arbitre = Arbitre.Arbitre(battlefield, ia_r, ia_p)
    
    if headless:
        # Simulation sans affichage, sans attente réelle
        dt = 0.1
        while arbitre.resultat is None:
            arbitre.update(dt)

    else:
        # Import uniquement si l'affichage est demandé
        from Affichage_temp import main as afficher
        afficher(battlefield, arbitre, speed=speed)

    afficher_resultat(arbitre)
    # Données retournées par le scénario
    return {
        "resultat": arbitre.resultat,
        "temps": arbitre.temps,
        "tours": arbitre.tour,
        "unites": [
            {
                "uid": u.uid,
                "type": type(u).__name__,
                "equipe": u.team,
                "hp": u.hp,
                "vivant": u.is_alive,
                "x": u.x,
                "y": u.y,
            }
            for u in battlefield.unites
        ],
        "temps_ia_ms": {
            "romains": ia_r.total_ms,
            "parthes": ia_p.total_ms,
        },
    }


def afficher_resultat(arbitre):
    """Affiche le bilan final de la partie dans le terminal."""
    print("\n========== FIN DE PARTIE ==========")
    if arbitre.resultat == "romain":
        print("Vainqueur : Romains")
    elif arbitre.resultat == "parthe":
        print("Vainqueur : Parthes")
    elif arbitre.resultat == "nul":
        print("Résultat : match nul")
    else:
        print("Partie interrompue avant la fin.")
    print(f"Temps de simulation : {arbitre.temps:.1f} secondes")
    print(f"Nombre de tours : {arbitre.tour}")
    print(f"Temps IA romaine : {arbitre.ia_romaine.total_ms:.2f} ms")
    print(f"Temps IA parthe : {arbitre.ia_parthe.total_ms:.2f} ms")
    print("===================================\n")


# Compatibilité avec un éventuel appel à main()
main = Carrhae


if __name__ == "__main__":
    Carrhae(headless=False)
