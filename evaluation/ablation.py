"""Les variantes d'ablation de la section 23.

RÈGLES, FIXÉES PAR LA SECTION 23
================================
- On part de la **configuration gelée** — après D-032, le jeu **B** (70/15/5/10),
  et pas forcément 60/20/10/10.
- **Aucun nouveau réglage** : ni τ, ni bornes, ni poids ne sont retouchés.
- Le poids du composant retiré est **redistribué proportionnellement** aux
  autres, afin que les poids somment toujours à 1 et que la variante reste
  comparable. Retirer un poids sans redistribuer changerait l'échelle de
  `S_match` et pas seulement sa composition.

LES QUATRE VARIANTES
====================
| variante | changement | priorité |
|---|---|---|
| `complet` | aucun | obligatoire |
| `- normalization` | identifiants canoniques et alias retirés | obligatoire |
| `- S_global` | poids redistribué | obligatoire |
| `- S_projects` | poids redistribué | si le temps le permet |

POURQUOI CE MODULE EST DANS `evaluation/` ET NON DANS LE MOTEUR
===============================================================
Une ablation est un dispositif expérimental, pas une fonctionnalité du produit :
l'application ne doit jamais pouvoir tourner sans normalisation. Mais **aucune
formule n'est recopiée** (section 15) : `MoteurSansNormalisation` hérite de
`scoring.Moteur` et ne redéfinit que la **cascade d'appariement** de la section 8.
S_skills, S_projects, S_education, S_global, la calibration et le score final
restent ceux du moteur.
"""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "ai-engine"))

import numpy as np  # noqa: E402

from matching_engine import config, embeddings as mod_embeddings  # noqa: E402
from matching_engine import scoring, skills as mod_skills  # noqa: E402


class MoteurSansNormalisation(scoring.Moteur):
    """L'hybride privé de la normalisation (variante `- normalization`).

    CE QUI EST RETIRÉ, EXACTEMENT
    -----------------------------
    La section 23 dit : « identifiants canoniques et alias retirés ; comparaison
    du texte brut en minuscules ; branche sémantique, τ, poids inchangés ».

    On retire donc l'**étape 4 du pipeline** (section 7) : le passage de l'alias à
    l'identifiant canonique. Une compétence de l'offre n'est plus reconnue dans le
    CV que si son **libellé brut, en minuscules, apparaît tel quel** dans le texte
    du CV. « Postgres » dans le CV et « PostgreSQL » dans l'offre ne se
    rencontrent plus, et doivent passer par la branche sémantique — ce qui est
    précisément l'apport que cette ablation mesure.

    CE QUI N'EST PAS RETIRÉ, ET POURQUOI
    ------------------------------------
    La **détection** des compétences de l'offre reste celle du dictionnaire. Sans
    elle il n'y aurait plus de liste de compétences du tout, donc plus de
    S_skills, et la variante ne mesurerait plus la normalisation mais la
    disparition de la branche compétences — ce que la section 23 ne demande pas.
    τ, les poids, les bornes et les trois autres sous-scores sont inchangés.

    CONSÉQUENCE SUR LES ÉTIQUETTES
    ------------------------------
    `ALIAS` ne peut plus apparaître : c'est l'étiquette que la normalisation
    produit. Ne restent que `EXACT`, `SEMANTIC` et `MISSING`. Un décompte des
    étiquettes entre le complet et cette variante dit donc directement combien de
    correspondances la normalisation apportait.
    """

    nom = "- normalization"

    @staticmethod
    def _apparait_tel_quel(terme: str, texte_minuscules: str) -> bool:
        """`terme` apparaît-il dans le texte, aux frontières de mot près ?

        POURQUOI PAS UN SIMPLE `terme in texte`
        ---------------------------------------
        Parce que « c » apparaît dans « accès », « r » dans « serveur » et
        « go » dans « algorithme ». Une comparaison par sous-chaîne nue
        reconnaîtrait ces compétences dans presque tous les CV, gonflerait les
        étiquettes EXACT, relèverait S_skills — et ferait donc paraître la
        normalisation **inutile**. L'ablation conclurait l'inverse de la vérité.

        La section 23 retire la **normalisation** (étape 4 du pipeline :
        alias → identifiant canonique), pas la règle de frontière de mot de
        l'étape 3. On réutilise donc celle du dictionnaire, sans la recopier :
        une seconde implémentation de cette règle divergerait, et c'est
        précisément le cas `C` / `C#` / `C++` que la section 26 protège.
        """
        if not terme:
            return False
        depart = texte_minuscules.find(terme)
        while depart != -1:
            fin = depart + len(terme)
            gauche = mod_skills.Dictionnaire._frontiere_libre(
                texte_minuscules, depart - 1, -1
            )
            droite = mod_skills.Dictionnaire._frontiere_libre(
                texte_minuscules, fin, +1
            )
            if gauche and droite:
                return True
            depart = texte_minuscules.find(terme, depart + 1)
        return False

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._texte_cv_minuscules: str = ""

    def apparier(self, cv, texte_cv, offre, texte_offre, *args, **kwargs):
        # La comparaison porte sur le texte brut du CV : on le retient le temps
        # de l'appariement. Le moteur reste sans état entre deux appels, puisque
        # la valeur est écrasée à chaque fois.
        self._texte_cv_minuscules = texte_cv.lower()
        return super().apparier(cv, texte_cv, offre, texte_offre, *args, **kwargs)

    def _apparier_competences(
        self,
        offre: mod_skills.ExtractionOffre,
        cv: mod_skills.ExtractionCV,
    ) -> tuple[scoring.ResultatCompetence, ...]:
        tau = self.cfg.seuil_semantique
        poids = offre.poids(self.cfg.skill_weights)

        def libelle(sid: str) -> str:
            comp = self.dico.competences.get(sid)
            return comp.label if comp else sid

        # LE POINT DÉLICAT DE CETTE VARIANTE.
        #
        # Côté CV, on prend les TERMES BRUTS écrits dans le CV, pas les
        # identifiants canoniques. Une première version gardait les
        # identifiants : la branche sémantique comparait alors le libellé
        # canonique de l'offre au libellé canonique du CV, donc deux chaînes
        # IDENTIQUES dès que l'identifiant était le même. Le cosinus valait 1,0,
        # dépassait τ, et chaque ALIAS redevenait un SEMANTIC à mᵢ = 1 : le score
        # était inchangé et l'ablation concluait, à tort, que la normalisation
        # n'apporte rien. Mesuré le 2026-12-03 : 43 ALIAS sur 46 basculaient
        # ainsi en SEMANTIC sans rien perdre.
        #
        # En prenant les termes bruts, « Postgres » du CV n'est plus « PostgreSQL »
        # de l'offre, et c'est au modèle d'embeddings — non à `skills.yaml` — de
        # les rapprocher s'il le peut. C'est exactement ce que cette variante doit
        # mesurer.
        termes_cv: list[str] = []
        vus: set[str] = set()
        for comp in cv.competences:
            for brut in comp.termes:
                if brut.lower() not in vus:
                    vus.add(brut.lower())
                    termes_cv.append(brut)
        vecteurs_cv = (
            self.encodeur.encoder(termes_cv)
            if termes_cv
            else np.zeros((0, mod_embeddings.DIMENSIONS_ATTENDUES), dtype=np.float32)
        )

        resultats: list[scoring.ResultatCompetence] = []
        for comp_offre in offre.competences:
            sid = comp_offre.skill_id
            w = poids[sid]
            terme = libelle(sid).lower()

            # Sans normalisation : le libellé brut doit apparaître tel quel.
            if self._apparait_tel_quel(terme, self._texte_cv_minuscules):
                resultats.append(
                    scoring.ResultatCompetence(
                        job_skill=sid,
                        weight=w,
                        label=scoring.EXACT,
                        m=1.0,
                        cv_term=libelle(sid),
                        evidence=(),
                    )
                )
                continue

            sim, meilleur = 0.0, None
            if termes_cv:
                vecteur_offre = self.encodeur.encoder_un(libelle(sid))
                cosinus = self.encodeur.cosinus_matrice(
                    vecteur_offre.reshape(1, -1), vecteurs_cv
                )[0]
                j = int(np.argmax(cosinus))
                sim, meilleur = float(cosinus[j]), termes_cv[j]

            if sim >= tau:
                resultats.append(
                    scoring.ResultatCompetence(
                        job_skill=sid,
                        weight=w,
                        label=scoring.SEMANTIC,
                        m=sim,
                        cv_term=meilleur,
                        similarity=sim,
                        evidence=(),
                    )
                )
            else:
                resultats.append(
                    scoring.ResultatCompetence(
                        job_skill=sid,
                        weight=w,
                        label=scoring.MISSING,
                        m=0.0,
                        similarity=sim if sim > 0 else None,
                        evidence=(),
                    )
                )

        return tuple(
            sorted(
                resultats,
                key=lambda r: (scoring.ORDRE_ETIQUETTES[r.label], -r.weight, r.job_skill),
            )
        )


def redistribuer(poids: dict[str, float], retire: str) -> dict[str, float]:
    """Les poids d'une variante, le composant retiré étant redistribué.

    Redistribution **proportionnelle** (section 23) : chaque poids restant est
    multiplié par 1 / (1 − poids retiré). Les poids somment donc toujours à 1,
    et leurs rapports entre eux sont conservés — c'est ce que « proportionnelle »
    signifie, et c'est ce qui fait que la variante ne diffère du complet que par
    l'absence du composant.

    Exemple, à partir du jeu B (70/15/5/10) sans S_global :
        reste = 0,90 ; facteur = 1/0,90
        skills 0,70 -> 0,7778   projects 0,15 -> 0,1667   education 0,05 -> 0,0556
    """
    if retire not in poids:
        raise KeyError(f"{retire} n'est pas un composant : {sorted(poids)}")
    reste = 1.0 - poids[retire]
    if reste <= 0:
        raise ValueError(
            f"retirer {retire} ne laisse aucun poids : la variante n'aurait "
            "plus aucun score à calculer."
        )
    nouveaux = {
        nom: (0.0 if nom == retire else valeur / reste)
        for nom, valeur in poids.items()
    }
    # Le contrôle de `Config` exige une somme à 1 à 1e-9 près ; on corrige la
    # dérive de l'arithmétique flottante sur le plus gros poids, pas au hasard.
    ecart = 1.0 - sum(nouveaux.values())
    if ecart:
        dominant = max((n for n in nouveaux if n != retire), key=lambda n: nouveaux[n])
        nouveaux[dominant] += ecart
    return nouveaux


def variantes(cfg: config.Config) -> list[tuple[str, config.Config, bool]]:
    """Les variantes à exécuter : (nom, configuration, sans_normalisation).

    L'ordre est celui du tableau de la section 23. `complet` vient en premier :
    c'est la référence à laquelle les autres se comparent.
    """
    sortie: list[tuple[str, config.Config, bool]] = [
        ("complet", cfg, False),
        (
            "- normalization",
            dataclasses.replace(cfg, version=f"{cfg.version}-sans-normalisation"),
            True,
        ),
    ]
    for composant in ("global", "projects"):
        sortie.append(
            (
                f"- S_{composant}",
                dataclasses.replace(
                    cfg,
                    weights=redistribuer(cfg.weights, composant),
                    version=f"{cfg.version}-sans-{composant}",
                ),
                False,
            )
        )
    return sortie


def moteur_de(
    cfg: config.Config,
    sans_normalisation: bool,
    encodeur,
    dico,
) -> scoring.Moteur:
    classe = MoteurSansNormalisation if sans_normalisation else scoring.Moteur
    return classe(cfg=cfg, encodeur=encodeur, dico=dico)
