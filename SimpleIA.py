"""Généraux de référence. Interface attendue par l'arbitre : decider(unites_vivantes) -> liste d'ordres."""


def _est_batiment(u):
    return getattr(u, "est_batiment", False)


def _plus_proche(unite, cibles):
    return min(cibles, key=unite.distance_bord, default=None)


class MajorBedlam:
    def __init__(self, team):
        self.team = team

    def decider(self, unites):
        mes_unites = [u for u in unites if u.team == self.team and not _est_batiment(u)]
        ennemis = [u for u in unites if u.team != self.team]
        mobiles = [e for e in ennemis if not _est_batiment(e)]
        batiments = [e for e in ennemis if _est_batiment(e)]
        ordres = []
        for u in mes_unites:
            if u.is_attacking:
                continue
            est_trebuchet = hasattr(u, "deplier")
            cible = _plus_proche(u, batiments) if est_trebuchet and batiments else _plus_proche(u, mobiles)
            if cible is None:
                continue
            ordres += self._ordres_vers(u, cible, est_trebuchet)
        return ordres

    @staticmethod
    def _ordres_vers(u, cible, est_trebuchet):
        if u.est_a_portee(cible):
            if est_trebuchet and not u.est_depaquete:
                return [] if u.en_transition() else [{"type": "deploy", "unit_id": u.uid}]
            return [{"type": "stop", "unit_id": u.uid},
                    {"type": "attack", "unit_id": u.uid, "target_id": cible.uid}]
        return [{"type": "move", "unit_id": u.uid, "destination": (cible.x, cible.y)}]
