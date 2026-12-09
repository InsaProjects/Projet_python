from Unite import Unite

class Chateau(Unite):
    est_batiment = True
    def __init__(self, uid, x, y):
        super().__init__(
            uid = uid,
            team = "parthe",
            x = x,
            y = y,
            hp = 10000,
            max_hp = 10000,
            attack=15,
            attack_type="piercing",
            reload_time=2.0,
            melee_armor=0,
            piercing_armor=13,
            range=11,
            speed=0.0,
            radius=2.0,
            attack_duration=1.0,  
        )

    def appliquer_attaque(self, cible):  # salve de 5 flèches
        for _ in range(5):
            cible.take_damage(self.attack, self.attack_type_en_cours, self.bonus_en_cours)
