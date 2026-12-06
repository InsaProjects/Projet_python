from UniteRomaine import Legionnaire
from UniteParthes import UniteArchers

DT = 0.05


def avancer(u, secondes):
    for _ in range(round(secondes / DT)):
        pas = u.update(DT)
        if pas:
            u.x += pas[0]
            u.y += pas[1]


a = UniteArchers(1, 0, 0)
l = Legionnaire(2, 5, 0)

assert a.attaquer(l) and l.hp == 75, "dégâts trop tôt"
avancer(a, a.attack_duration - 0.2)
assert l.hp == 75, "dégâts avant la fin de l'animation"
avancer(a, 1.0)
assert l.hp == 75 - 6, "dégâts pas appliqués"
assert not a.attaquer(Legionnaire(3, 30, 0)), "hors portée accepté"

a2 = UniteArchers(4, 0, 0)
a2.destination = (0, 10)
a2.attaquer(Legionnaire(5, 5, 0))
avancer(a2, 0.5)
assert a2.y == 0, "bouge pendant l'attaque"

l.take_damage(9999, "melee")
assert not l.is_alive and not a.attaquer(l), "mort mal gérée"
print("Partie 1 OK ✅")
