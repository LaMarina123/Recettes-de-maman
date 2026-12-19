#!/usr/bin/env python3
"""Confiture de poires, vanille, gingembre et citron.

Petit utilitaire en ligne de commande : il adapte les quantités de la recette
au nombre de pots souhaité (la recette de base donne 4 pots de 250 ml) et
affiche les étapes avec leurs durées.

Exemples :
    python3 app.py              # recette de base, 4 pots
    python3 app.py --pots 8     # double quantité
    python3 app.py --pots 2     # demi-quantité
"""

import argparse
import math

BASE_POTS = 4

# (nom, quantité pour 4 pots, unité)
INGREDIENTS = [
    ("poires mûres (Conférence ou Williams), pelées et épépinées", 800, "g"),
    ("pomme acidulée (Boskoop), pelée et épépinée", 200, "g"),
    ("sucre cristallisé", 600, "g"),
    ("jus de citron pressé", 60, "ml"),
    ("gousse de vanille", 1, ""),
    ("gingembre frais râpé", 20, "g"),
]

# (titre, description, durée en minutes ou None)
ETAPES = [
    (
        "Macérer les fruits",
        "Coupez les poires et la pomme en petits dés. Mettez-les dans une grande "
        "bassine avec le sucre, le jus de citron et le gingembre. Fendez la vanille, "
        "grattez les graines et ajoutez-les avec la gousse. Mélangez, couvrez et "
        "laissez macérer au frais (facultatif mais conseillé).",
        120,
    ),
    (
        "Stériliser les pots",
        "Lavez les pots et leurs couvercles à l'eau chaude savonneuse, plongez-les "
        "10 minutes dans l'eau bouillante, puis posez-les à l'envers sur un torchon "
        "propre.",
        10,
    ),
    (
        "Cuire la confiture",
        "Portez à ébullition en remuant, puis laissez cuire à gros bouillons en "
        "écumant et en remuant souvent, jusqu'à ce que les fruits soient "
        "translucides et que la confiture épaississe.",
        25,
    ),
    (
        "Tester la prise",
        "Déposez une cuillerée sur une assiette passée 15 minutes au congélateur. "
        "Après 1 minute, penchez l'assiette : si la confiture ne coule plus, elle "
        "est prête. Sinon, prolongez de 5 minutes et refaites le test.",
        5,
    ),
    (
        "Mettre en pots",
        "Retirez la gousse de vanille. Remplissez les pots bouillants à ras bord, "
        "fermez aussitôt et retournez-les 10 minutes. Remettez-les à l'endroit et "
        "laissez refroidir complètement.",
        10,
    ),
]

NOTES = (
    "Conservation : jusqu'à 12 mois au frais et à l'abri de la lumière. "
    "Une fois ouvert, gardez le pot au frigo et consommez-le sous 3 semaines."
)


def formater(quantite, unite):
    """Met en forme une quantité (entiers, ou arrondi au quart pour les pièces)."""
    if unite:
        return f"{round(quantite)} {unite}"
    # Ingrédient « à la pièce » (ex. gousse de vanille) : au moins 1, arrondi au 1/2.
    pieces = max(1, round(quantite * 2) / 2)
    texte = f"{pieces:g}"
    return texte


def duree_cuisson(pots):
    """La cuisson s'allonge un peu avec la quantité (base : 25 min pour 4 pots)."""
    return round(25 * math.sqrt(pots / BASE_POTS))


def afficher(pots):
    facteur = pots / BASE_POTS
    print(f"\n=== Confiture de poires, vanille, gingembre et citron ({pots} pots de 250 ml) ===\n")

    print("Ingrédients")
    for nom, quantite, unite in INGREDIENTS:
        print(f"  - {formater(quantite * facteur, unite)} {nom}")

    print("\nÉtapes")
    for numero, (titre, texte, minutes) in enumerate(ETAPES, start=1):
        if titre == "Cuire la confiture":
            minutes = duree_cuisson(pots)
        duree = f" ({minutes} min)" if minutes else ""
        print(f"  {numero}. {titre}{duree}\n     {texte}")

    print(f"\n{NOTES}\n")


def main():
    parser = argparse.ArgumentParser(
        description="Adapte la recette de confiture de poires au nombre de pots."
    )
    parser.add_argument(
        "--pots",
        type=int,
        default=BASE_POTS,
        help="nombre de pots de 250 ml (défaut : 4)",
    )
    args = parser.parse_args()
    if args.pots < 1:
        parser.error("le nombre de pots doit être d'au moins 1")
    afficher(args.pots)


if __name__ == "__main__":
    main()
