"""IA parthe Surena : harcèlement mobile et percée vers les trébuchets."""

from math import cos, hypot, sin


class Surena:
    #avec init le general definit son camp qui est parthes par defaut , son niveau d  aggressivite et mode d'attaque qui
    # est harcelement
    def __init__(self, team="parthe", aggressiveness=55):
        self.team = team
        self.aggressiveness = max(0, min(100, aggressiveness))
        self._dernier_mode = "harcelement"


    # trier les troupes a chaque tour distinguer les unites vivantes allies et enemis cette fonction permet aussi de separer les roles
    #et de deleguer les ordres
    def decider(self, unites):
        allies = [
            u for u in unites
            if u.is_alive and u.team == self.team and not getattr(u, "est_batiment", False)
        ]
        ennemis = [
            u for u in unites
            if u.is_alive and u.team != self.team and not getattr(u, "est_batiment", False)
        ]
        if not allies or not ennemis:
            return []

        archers = [u for u in allies if self._est_archer(u)]
        cataphractaires = [u for u in allies if u not in archers]

        trebs = [u for u in ennemis if self._est_trebuchet(u)]
        legionnaires = [u for u in ennemis if u not in trebs]

        ordres = []
        if archers:
            ordres.extend(self._decider_archers(archers, trebs, legionnaires, ennemis))
        if cataphractaires:
            ordres.extend(self._decider_cataphractaires(cataphractaires, trebs, legionnaires, ennemis))
        return ordres

    #decider archers permet de mettre en place la tactique tirer sans se faire attrapoer

    def _decider_archers(self, archers, trebs, legionnaires, ennemis):
        ordres = []
        prioritaires = trebs if trebs else ennemis
        seuil_fuite = 3.2 + (100 - self.aggressiveness) * 0.02

        for archer in archers:
            if archer.is_attacking:
                continue

                #ici on calcule la distence du legionaire par rapport a l archer si le le legionaire est trop proche
                #l archer doit fuire

            dist_leg = self._min_distance_bord(archer, legionnaires)
            if dist_leg is not None and dist_leg < seuil_fuite:
                dest = self._point_fuite(archer, legionnaires, distance=4.5)
                ordre = self._ordre_move(archer, dest, tolerance=0.45)
                if ordre:
                    ordres.append(ordre)
                continue

            cible = self._choisir_cible_archer(archer, trebs, legionnaires, ennemis)
            if cible is not None and archer.peut_attaquer(cible):
                ordres.append({"type": "stop", "unit_id": archer.uid})
                ordres.append({"type": "attack", "unit_id": archer.uid, "target_id": cible.uid})
                continue

            # Si le cooldown bloque le tir mais qu'on est déjà à portée, on évite de s'exposer
            if cible is not None:
                continue

            ancre = min(prioritaires, key=archer.distance_bord)
            ux, uy = self._vecteur_unitaire(ancre.x - archer.x, ancre.y - archer.y)
            portee_utile = max(2.0, archer.range - 1.5)
            cote = (-uy, ux)
            biais = 1.2 if archer.uid % 2 == 0 else -1.2
            dest = (
                ancre.x - ux * portee_utile + cote[0] * biais,
                ancre.y - uy * portee_utile + cote[1] * biais,
            )
            ordre = self._ordre_move(archer, dest, tolerance=0.5)
            if ordre:
                ordres.append(ordre)

        return ordres