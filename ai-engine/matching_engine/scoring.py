"""Le matching hybride, les quatre sous-scores et l'explication (sections 8, 9, 13).

RAISON D'ÊTRE
=============
C'est le cœur scientifique du projet : la combinaison que les questions QR1 et
QR2 mettent à l'épreuve. Tout ce qui précède — extraction, normalisation,
embeddings — n'existe que pour alimenter ce module.

Il est aussi l'unique endroit où les formules sont écrites. La section 15
l'impose : `evaluation/` importe ce module, ne recopie jamais une formule. Une
formule dupliquée finit toujours par diverger de l'autre, et l'on ne sait plus
laquelle a produit les chiffres du rapport.

LA CASCADE (section 8), DU PLUS SÛR AU MOINS SÛR
================================================
    EXACT     même identifiant canonique, même écriture        mᵢ = 1
    ALIAS     même identifiant canonique, écriture différente   mᵢ = 1
    SEMANTIC  pas d'identifiant commun, simᵢ >= τ               mᵢ = simᵢ
    MISSING   simᵢ < τ                                          mᵢ = 0

**Aucun crédit partiel sous τ.** sim = 0,62 avec τ = 0,70 donne MISSING et
mᵢ = 0, pas 0,62. C'est le point le plus facile à implémenter de travers, et
l'erreur serait invisible : les scores resteraient dans [0,1] et paraîtraient
raisonnables. Un test l'encadre des deux côtés du seuil.

CE QUE LE MODULE NE FAIT PAS
============================
- il ne déduit aucune compétence : si le CV ne nomme pas Kafka, Kafka est
  MISSING, même si le CV nomme RabbitMQ (section 7.3) ;
- il n'affiche aucun niveau de maîtrise : « Java : 95 % » est interdit (13) ;
- il ne touche pas aux conditions d'éligibilité : elles ne modifient JAMAIS
  S_match (section 14). Aucun paramètre de ce module ne les mentionne, ce qui
  rend la règle structurelle plutôt que respectée par discipline ;
- il ne lit ni `gold_skills` ni `gold_conditions` (section 6.3).

ALTERNATIVES « X ou Y » : D-017
===============================
Les compétences listées au choix dans une offre ne sont PAS regroupées. Chacune
compte séparément, avec son poids. Le biais va vers la sous-estimation sur ces
offres-là, et seulement sur celles-là.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import config as mod_config
from . import embeddings as mod_embeddings
from . import skills as mod_skills

EXACT = "EXACT"
ALIAS = "ALIAS"
SEMANTIC = "SEMANTIC"
MISSING = "MISSING"

#: Ordre d'affichage des étiquettes dans l'explication (section 13 : présentes,
#: proches, manquantes).
ORDRE_ETIQUETTES = {EXACT: 0, ALIAS: 1, SEMANTIC: 2, MISSING: 3}


# =============================================================================
# Calibration (section 9.5)
# =============================================================================


def calibrer(s: float, bornes: tuple[float, float] | None) -> float:
    """cal(s) = min(1, max(0, (s − a) / (b − a))).

    `bornes=None` — cas du développement avant l'étape 1 de la section 11 — rend
    la valeur brute bornée à [0, 1]. On ne met PAS 0 : un sous-score
    artificiellement nul fausserait le réglage des poids qui vient après.

    La calibration est monotone, donc elle ne change aucun classement produit
    par un seul sous-score. C'est ce qui permet à la section 20 de dire que B2
    (embeddings seuls) équivaut à `S_global` seul.
    """
    if bornes is None:
        return float(min(1.0, max(0.0, s)))
    a, b = bornes
    return float(min(1.0, max(0.0, (s - a) / (b - a))))


# =============================================================================
# Résultat d'une compétence de l'offre
# =============================================================================


@dataclass(frozen=True)
class ResultatCompetence:
    """Le sort d'une compétence de l'offre face au CV (section 13)."""

    job_skill: str
    weight: int
    label: str
    m: float
    """La contribution mᵢ de la section 8. Jamais une valeur sous τ."""

    cv_skill: str | None = None
    cv_term: str | None = None
    similarity: float | None = None
    evidence: tuple[str, ...] = field(default=())

    def __post_init__(self) -> None:
        if self.label not in ORDRE_ETIQUETTES:
            raise ValueError(f"étiquette inconnue : {self.label}")
        if not 0.0 <= self.m <= 1.0:
            raise ValueError(f"mᵢ hors [0,1] : {self.m}")
        if self.label == MISSING and self.m != 0.0:
            raise ValueError("une compétence MISSING doit avoir mᵢ = 0")
        if self.label in (EXACT, ALIAS) and self.m != 1.0:
            raise ValueError(f"{self.label} doit avoir mᵢ = 1")


@dataclass(frozen=True)
class Resultat:
    """Le résultat complet d'un appariement CV × offre, prêt pour la section 13."""

    score: float
    subscores: dict[str, float]
    skills: tuple[ResultatCompetence, ...]
    config_version: str
    avertissements: tuple[str, ...] = field(default=())

    def __post_init__(self) -> None:
        if not 0.0 <= self.score <= 1.0:
            raise ValueError(f"S_match hors [0,1] : {self.score}")
        for nom, v in self.subscores.items():
            if not 0.0 <= v <= 1.0:
                raise ValueError(f"sous-score {nom} hors [0,1] : {v}")

    @property
    def pourcentage(self) -> int:
        """100 × S_match, arrondi (section 9.6)."""
        return round(100 * self.score)

    def explication(self) -> dict:
        """Le JSON de la section 13.

        `conditions` est toujours une liste vide : le module de conditions est
        abandonné (D-014). La clé est conservée parce que le contrat avec Spring
        Boot et le frontend la prévoit, et qu'une clé absente casserait les DTO.
        """
        return {
            "score": round(self.score, 4),
            "subscores": {k: round(v, 4) for k, v in self.subscores.items()},
            "skills": [
                {
                    k: v
                    for k, v in {
                        "job_skill": r.job_skill,
                        "weight": r.weight,
                        "label": r.label,
                        "cv_skill": r.cv_skill,
                        "cv_term": r.cv_term,
                        "similarity": round(r.similarity, 4) if r.similarity is not None else None,
                        "evidence": list(r.evidence) or None,
                    }.items()
                    if v is not None
                }
                for r in self.skills
            ],
            "conditions": [],
            "config_version": self.config_version,
            "warnings": list(self.avertissements),
        }


# =============================================================================
# Le moteur
# =============================================================================


class Moteur:
    """Calcule S_match et son explication. Sans état entre deux appels."""

    def __init__(
        self,
        cfg: mod_config.Config | None = None,
        encodeur: mod_embeddings.Encodeur | None = None,
        dico: mod_skills.Dictionnaire | None = None,
    ) -> None:
        self.cfg = cfg or mod_config.charger()
        self.encodeur = encodeur or mod_embeddings.Encodeur.charger(self.cfg)
        self.dico = dico or mod_skills.Dictionnaire.charger()
        self._domaines = _charger_domaines(self.cfg.fichier_education)

    # --- 9.1 : compétences ---------------------------------------------------

    def _apparier_competences(
        self,
        offre: mod_skills.ExtractionOffre,
        cv: mod_skills.ExtractionCV,
    ) -> tuple[ResultatCompetence, ...]:
        """La cascade de la section 8, pour chaque compétence de l'offre."""
        tau = self.cfg.seuil_semantique
        poids = offre.poids(self.cfg.skill_weights)
        par_id_cv = {c.skill_id: c for c in cv.competences}
        ids_cv = list(par_id_cv)

        # Les embeddings des compétences sont calculés sur leur LIBELLÉ, pas sur
        # leur identifiant : « spring-boot » n'est pas une expression de langue
        # naturelle et donnerait un vecteur de mauvaise qualité.
        def libelle(sid: str) -> str:
            comp = self.dico.competences.get(sid)
            return comp.label if comp else sid

        vecteurs_cv = (
            self.encodeur.encoder([libelle(s) for s in ids_cv])
            if ids_cv
            else np.zeros((0, mod_embeddings.DIMENSIONS_ATTENDUES), dtype=np.float32)
        )

        resultats: list[ResultatCompetence] = []
        for comp_offre in offre.competences:
            sid = comp_offre.skill_id
            w = poids[sid]

            if sid in par_id_cv:
                # Même identifiant canonique. EXACT ou ALIAS selon l'écriture :
                # la distinction est d'explication, pas de calcul (mᵢ = 1 dans
                # les deux cas, section 8).
                comp_cv = par_id_cv[sid]
                ecrit_pareil = any(
                    t.lower() == libelle(sid).lower() for t in comp_cv.termes
                )
                resultats.append(
                    ResultatCompetence(
                        job_skill=sid,
                        weight=w,
                        label=EXACT if ecrit_pareil else ALIAS,
                        m=1.0,
                        cv_skill=sid,
                        cv_term=comp_cv.termes[0] if comp_cv.termes else None,
                        evidence=_preuves_lisibles(comp_cv),
                    )
                )
                continue

            # Pas d'identifiant commun : branche sémantique.
            sim, meilleur = 0.0, None
            if ids_cv:
                vecteur_offre = self.encodeur.encoder_un(libelle(sid))
                cosinus = self.encodeur.cosinus_matrice(
                    vecteur_offre.reshape(1, -1), vecteurs_cv
                )[0]
                j = int(np.argmax(cosinus))
                sim, meilleur = float(cosinus[j]), ids_cv[j]

            if sim >= tau:
                comp_cv = par_id_cv[meilleur]
                resultats.append(
                    ResultatCompetence(
                        job_skill=sid,
                        weight=w,
                        label=SEMANTIC,
                        m=sim,                      # mᵢ = simᵢ, section 8
                        cv_skill=meilleur,
                        cv_term=comp_cv.termes[0] if comp_cv.termes else None,
                        similarity=sim,
                        evidence=_preuves_lisibles(comp_cv),
                    )
                )
            else:
                # AUCUN crédit partiel sous τ : mᵢ = 0, pas sim.
                resultats.append(
                    ResultatCompetence(
                        job_skill=sid,
                        weight=w,
                        label=MISSING,
                        m=0.0,
                        similarity=sim if ids_cv else None,
                    )
                )

        # Section 13 : présentes, puis proches, puis manquantes ; requises avant
        # souhaitées à l'intérieur de chaque groupe.
        return tuple(
            sorted(resultats, key=lambda r: (ORDRE_ETIQUETTES[r.label], -r.weight, r.job_skill))
        )

    @staticmethod
    def _s_skills(resultats: tuple[ResultatCompetence, ...]) -> float:
        """S_skills = Σ wᵢ·mᵢ / Σ wᵢ (section 9.1).

        Une offre sans compétence extraite rend 0 et non une division par zéro.
        Le cas ne devrait pas se produire — le corpus et la publication
        garantissent au moins une compétence — mais un 0 explicite vaut mieux
        qu'une exception en pleine évaluation.
        """
        total = sum(r.weight for r in resultats)
        if total == 0:
            return 0.0
        return sum(r.weight * r.m for r in resultats) / total

    # --- 9.2 : projets -------------------------------------------------------

    def _s_projects(self, projets: list[str], vecteur_offre: np.ndarray) -> float:
        """S_projects = (1/k) Σ_{top-k} cal(cos(e_p, e_offre)), k = min(2, n).

        k = 2 est fixé a priori et n'est JAMAIS réglé (section 9.2) : il est
        évalué indirectement par l'ablation `- S_projects`.
        """
        textes = [p for p in projets if p and p.strip()]
        if not textes:
            return 0.0  # CV sans projet, cas normal
        bornes = self.cfg.bornes("proj")
        vecteurs = self.encodeur.encoder(textes)
        valeurs = sorted(
            (calibrer(self.encodeur.cosinus(v, vecteur_offre), bornes) for v in vecteurs),
            reverse=True,
        )
        k = min(self.cfg.top_k_projets, len(valeurs))
        return sum(valeurs[:k]) / k

    # --- 9.3 : formation -----------------------------------------------------

    def _s_education(self, domaines_cv: list[str], domaine_offre: str | None) -> float:
        """Correspondance domaine de formation × domaine de l'offre (section 9.3).

        Si le CV porte deux formations, on garde la valeur la plus haute. Les
        valeurs viennent UNIQUEMENT de education_domains.yaml : la section 9.3
        interdit de les recopier dans la configuration.

        Le NIVEAU du diplôme n'entre pas ici : il relèverait du module de
        conditions, abandonné par D-014.
        """
        if not domaine_offre or not domaines_cv:
            return 0.0
        valeurs = [
            float(self._domaines.get(d, {}).get(domaine_offre, 0.0)) for d in domaines_cv
        ]
        return max(valeurs) if valeurs else 0.0

    # --- 9.4 et 9.6 ----------------------------------------------------------

    def apparier(
        self,
        cv: mod_skills.ExtractionCV,
        texte_cv: str,
        offre: mod_skills.ExtractionOffre,
        texte_offre: str,
        projets: list[str] | None = None,
        domaines_cv: list[str] | None = None,
        domaine_offre: str | None = None,
    ) -> Resultat:
        """S_match et son explication.

        Les conditions d'éligibilité n'apparaissent dans aucun argument : la
        règle de la section 14 — elles ne modifient jamais S_match — est donc
        structurelle, et non respectée par discipline.
        """
        vecteur_offre = self.encodeur.encoder_un(texte_offre)

        resultats = self._apparier_competences(offre, cv)
        s_skills = self._s_skills(resultats)
        s_projects = self._s_projects(projets or [], vecteur_offre)
        s_education = self._s_education(domaines_cv or [], domaine_offre)
        s_global = calibrer(
            self.encodeur.cosinus(self.encodeur.encoder_un(texte_cv), vecteur_offre),
            self.cfg.bornes("global"),
        )

        sous_scores = {
            "skills": s_skills,
            "projects": s_projects,
            "education": s_education,
            "global": s_global,
        }
        w = self.cfg.weights
        score = sum(w[nom] * valeur for nom, valeur in sous_scores.items())
        # Les poids somment à 1 (vérifié au chargement) et chaque sous-score est
        # dans [0,1], donc S_match y est aussi. On borne quand même, pour que
        # l'arithmétique flottante ne fasse pas échouer le contrôle de Resultat.
        score = min(1.0, max(0.0, score))

        return Resultat(
            score=score,
            subscores=sous_scores,
            skills=resultats,
            config_version=self.cfg.version,
            avertissements=cv.avertissements,
        )

    def classer(
        self,
        cv: mod_skills.ExtractionCV,
        texte_cv: str,
        offres: list[tuple[str, mod_skills.ExtractionOffre, str, str | None]],
        projets: list[str] | None = None,
        domaines_cv: list[str] | None = None,
    ) -> list[tuple[str, Resultat]]:
        """Classe des offres pour un CV, du meilleur score au moins bon.

        Chaque offre est un quadruplet (identifiant, extraction, texte, domaine).

        Le tri départage les égalités par l'identifiant de l'offre, et non par
        l'ordre d'arrivée : avec 30 offres dont beaucoup sont proches, un tri
        instable rendrait deux exécutions non identiques et contredirait la
        section 7.
        """
        scores = [
            (
                oid,
                self.apparier(
                    cv, texte_cv, extraction, texte, projets, domaines_cv, domaine
                ),
            )
            for oid, extraction, texte, domaine in offres
        ]
        return sorted(scores, key=lambda couple: (-couple[1].score, couple[0]))


# =============================================================================
# Utilitaires
# =============================================================================


def _preuves_lisibles(comp: mod_skills.CompetenceTrouvee, limite: int = 3) -> tuple[str, ...]:
    """Les preuves d'une compétence, en texte, pour l'explication (section 13).

    Une preuve issue d'une section incertaine est marquée comme telle : affirmer
    une section que le découpage n'a pas su déterminer serait une invention
    (sections 0.2 et 13).
    """
    sortie: list[str] = []
    for p in comp.preuves[:limite]:
        reserve = "" if p.section_fiable else " (section incertaine)"
        titre = p.titre_section or p.section
        sortie.append(f"{titre}{reserve} : {p.extrait}")
    return tuple(sortie)


def _charger_domaines(chemin) -> dict[str, dict[str, float]]:
    """La matrice de S_education, depuis education_domains.yaml (source unique).

    Rappel de D-016 : ce fichier est un brouillon v0.1 figé SANS relecture. Sa
    colonne « autre » vaut 0,0 partout, et le modèle « un domaine par offre » ne
    peut pas exprimer les cas à cheval. Le sous-score pèse 0,10, donc l'effet
    reste borné — mais c'est une limite déclarée, pas une approximation ignorée.
    """
    import yaml

    with open(chemin, encoding="utf-8") as f:
        doc = yaml.safe_load(f)
    for cle in ("domains", "matrix", "education_domains", "rules"):
        if isinstance(doc, dict) and cle in doc:
            return doc[cle]
    return doc if isinstance(doc, dict) else {}
