"""Généraux de référence. Interface attendue par l'arbitre : decider(unites_vivantes) -> liste d'ordres."""


def _est_batiment(u):
    return getattr(u, "est_batiment", False)

    def jouer_tour(self , arbitre):
        mes_unites = [ u for u in arbitre.battlefield.get_units_by_team(self.mon_equipe) if u.is_alive]
        if not mes_unites:
            return
        directions = [(0,1) , (0 ,-1) , (1,0) , (0,-1) , (1,1) ]
        dx , dy = random.choice(directions)
        for unite in mes_unites:
            arbitre.deplacer_unite(unite , dx , dy)

# Attaque l'enemi le plus proche
class nextIA:
    def __init__(self, mon_equipe):
        self.mon_equipe = mon_equipe

    def decider(self , unites_vivantes):
        mes_unites = [u for u in unites_vivantes if u.team == self.mon_equipe]
        ennemis = [u for u in unites_vivantes if u.team != self.mon_equipe]
        ordres = []
        if not ennemis:
            return ordres

        for unite in mes_unites:
            if unite.is_attacking:
                continue
            cible = self.nextennemi(unite, ennemis)
            ordres.extend(self.ordres_contre(unite, cible))
        return ordres
    def nextennemi(self, unite, ennemis):
        return min(ennemis, key=unite.distance)
    def ordres_contre(self, unite, cible):
        if unite.est_a_portee(cible):
            ordres = []
            if unite.destination != (unite.x, unite.y):
                ordres.append({"unit_id": unite.uid, "type": "move",
                              "destination": (unite.x, unite.y)})
            ordres.append({"unit_id": unite.uid, "type": "attack",
                           "target_id": cible.uid})
            return ordres

            # Sinon on avance vers un point d'arrêt sur la ligne unité -> cible
        if unite.range <= 0:
            marge_bord = 0.05  # corps à corps : presque au contact
        else:
            marge_bord = unite.range * 0.9  # à distance : on s'arrête un peu avant la portée max
        distance_arret = unite.radius + cible.radius + marge_bord

        d = unite.distance(cible)
        if d == 0:
            return []
        dest_x = cible.x + (unite.x - cible.x) / d * distance_arret
        dest_y = cible.y + (unite.y - cible.y) / d * distance_arret
        return [{"unit_id": unite.uid, "type": "move", "destination": (dest_x, dest_y)}]
