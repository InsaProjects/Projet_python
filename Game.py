import Affichage_temp
from time import perf_counter
import Arbitre
from Battlefield import Battlefield
from SimpleIA import MajorBedlam
from placement import creer_carrhae


def Carrhae(
        n_legionaires = 60,
        n_cataphracts= 20,
        n_trebuchets = 3,
        n_Archers = 20,
        roman_start_positions = "W",
        headless = False,
        speed = 1,
):
    battlefield = Battlefield()
    creer_carrhae(battlefield, n_legionaires, n_trebuchets, n_cataphracts, n_Archers, roman_start_positions)
    ia_r, ia_p = MajorBedlam("romain"), MajorBedlam("parthe")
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


# Compatibilité avec un éventuel appel à main()
main = Carrhae


if __name__ == "__main__":
    Carrhae()
    

        