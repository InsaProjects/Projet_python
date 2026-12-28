from Unite import Unite

class UniteCataphract(Unite):
    def __init__(self, uid: int, x: float, y: float):
        super().__init__(
            uid=uid,
            team="parthe",
            x=x,
            y=y,
            hp=150,
            max_hp=150,
            attack=14,
            attack_type="melee",
            reload_time=1.7,
            melee_armor=5,
            piercing_armor=5,
            range=0,
            speed=1.35,
            radius=0.25,
            attack_duration=1.36,
        )
        self.trample_damage_zone = 0.5
    
    def appliquer_attaque(self, cible):  # appelée à la FIN de l'animation (Unite.finir_attaque)
        cible.take_damage(self.attack, "melee")
        if self.battlefield is None:
            return
        for u in self.battlefield.get_alive_units():  # trample : tout ennemi à <= 0.75 du centre
            if u is cible or u.team == self.team or getattr(u, "est_batiment", False):
                continue
            if self.distance(u) <= self.radius + self.trample_damage_zone:
                u.take_damage(self.attack, "melee")


class UniteArchers(Unite):
    def __init__(self, uid: int, x: float, y: float):
        super().__init__(
            uid=uid,
            team="parthe",
            x=x,
            y=y,
            hp=80,
            max_hp=80,
            attack=12,
            attack_type="piercing",
            reload_time=1.8,
            melee_armor=5,
            piercing_armor=6,
            range=8,
            speed=1.44,
            radius=0.25,
            attack_duration=1.17,
        )
