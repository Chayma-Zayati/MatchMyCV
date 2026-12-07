"""Les contrats JSON entre Spring Boot et FastAPI (plan du backend §2).

ÉCRITS AVANT LES HANDLERS, VOLONTAIREMENT
=========================================
Le risque **R9** (« contrat Spring / FastAPI ») se traite en fixant le
vocabulaire d'abord : ces classes sont la référence dont les DTO Java seront la
traduction littérale, et springdoc les comparera le 8 décembre. Écrire les
handlers d'abord aurait laissé le contrat se former par accident.

UN ÉCART ASSUMÉ AVEC LE PLAN DU 5 DÉCEMBRE
==========================================
Le plan donnait pour `/ai/extract-cv` un champ `evidence` fait de chaînes déjà
rédigées (« Compétences », « Projet : Gestion de stock »). C'est **insuffisant**,
et l'écrire ainsi aurait coûté de l'information : `/ai/match` doit reconstruire
les objets du moteur à partir de ce JSON, et une preuve déjà mise en forme ne
peut plus l'être correctement une seconde fois — la section incertaine serait
affichée comme certaine, ce que la section 13 interdit, et le préfixe de section
apparaîtrait deux fois.

Les preuves sont donc transportées **structurées**, champ pour champ, miroir
exact de `skills.Preuve`. Elles s'enregistrent telles quelles dans la colonne
JSONB que la section 16 prévoit (`cv_skills.preuves`), et le trajet
extraction → base → matching devient **sans perte**.

Ce que les preuves NE font PAS : elles ne changent aucun score. Elles servent à
l'explication (section 13) et à départager l'étiquette `EXACT` de `ALIAS`, qui
valent tous deux mᵢ = 1 (section 8). Le transport fidèle protège donc
l'explication, pas le chiffre.

PAS DE CHAMP URL, NULLE PART
============================
Aucun schéma de ce fichier ne porte d'URL, et `source_url` du corpus n'y entre
jamais (section 6.2, hors périmètre M1 de la section 28). Un champ d'abord
ignoré finit toujours par être lu un jour par quelqu'un.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

#: Limite de la section 17.2, reprise ici pour que FastAPI refuse AVANT
#: d'appeler le moteur. Spring Boot l'applique de son côté sur /api/analyses :
#: les deux services valident, parce qu'aucun des deux ne doit faire confiance
#: à l'autre sur la taille d'une entrée.
MAX_CARACTERES_OFFRE = 20_000

Requirement = Literal["REQUIRED", "PREFERRED"]
Etiquette = Literal["EXACT", "ALIAS", "SEMANTIC", "MISSING"]


class Base(BaseModel):
    """Refuse tout champ inconnu.

    `extra="forbid"` est un choix de contrat : si Spring Boot envoie un champ que
    FastAPI ne connaît pas — un `source_url` oublié dans un chargeur, par
    exemple — la requête **échoue** au lieu d'être silencieusement acceptée en
    laissant croire que le champ a été pris en compte.
    """

    model_config = ConfigDict(extra="forbid")


# =============================================================================
# Preuves et compétences
# =============================================================================


class Evidence(Base):
    """Miroir de `skills.Preuve` : où et comment une compétence a été trouvée."""

    term: str = Field(description="Le terme tel qu'il est écrit dans le document.")
    section: str = Field(description="Nom canonique de la section, ou « ? » si inconnue.")
    section_title: str = ""
    excerpt: str = ""
    position: int = 0
    section_reliable: bool = Field(
        default=True,
        description=(
            "Faux quand le découpage en sections était incertain (colonnes "
            "entrelacées). L'explication doit alors présenter la section avec "
            "réserve, jamais comme une certitude (section 13)."
        ),
    )


class CvSkill(Base):
    """Une compétence du CV, avec toutes ses preuves."""

    skill_id: str = Field(description="Identifiant canonique du dictionnaire versionné.")
    terms: list[str] = Field(
        default_factory=list,
        description="Écritures distinctes rencontrées, dans l'ordre d'apparition.",
    )
    evidence: list[Evidence] = Field(default_factory=list)


class JobSkill(Base):
    """Une compétence de l'offre, requise ou souhaitée.

    Le POIDS (2 ou 1) n'apparaît pas : il est appliqué **par le moteur**, d'après
    `skill_weights` de la configuration gelée. Spring Boot ne recalcule jamais un
    score, et ne doit donc jamais connaître les poids.
    """

    skill_id: str
    term: str = ""
    requirement: Requirement = Field(
        default="REQUIRED",
        description=(
            "Par défaut REQUIRED (section 7.6). Une compétence portant les deux "
            "marqueurs est comptée REQUIRED (D-018)."
        ),
    )
    evidence: list[Evidence] = Field(default_factory=list)


# =============================================================================
# POST /ai/extract-cv
# =============================================================================


class ExtractCvResponse(Base):
    raw_text: str
    skills: list[CvSkill]
    projects: list[str]
    education_domains: list[str]
    education_text: str = Field(
        default="",
        description=(
            "Le texte de la section Formation, tel que le moteur l'a découpé. "
            "Transporté pour que Spring Boot puisse remplir `education.degree` "
            "(section 16) SANS redécouper le CV de son côté : deux "
            "segmentations donneraient deux réponses. Il n'entre dans aucun "
            "calcul — `S_education` ne dépend que des domaines (section 9.3)."
        ),
    )
    warnings: list[str] = Field(
        default_factory=list,
        description=(
            "Avertissements de segmentation du moteur. À remonter jusqu'à "
            "l'interface : le test montre que 6 CV sur 12 sont signalés non "
            "fiables, et le cacher donnerait une fausse impression de sûreté."
        ),
    )


# =============================================================================
# POST /ai/extract-job
# =============================================================================


class ExtractJobRequest(Base):
    title: str = Field(min_length=1, max_length=500)
    description: Annotated[str, Field(max_length=MAX_CARACTERES_OFFRE)] = ""
    require_minimum: bool = Field(
        default=True,
        description=(
            "Vrai : moins de 3 compétences extraites ⇒ 422 (section 7.6). C'est le "
            "comportement du catalogue et de l'analyse ponctuelle. Faux n'est PAS "
            "utilisé par l'application : seule l'évaluation charge le corpus sans "
            "seuil (D-024, cas JOB-04), et elle importe le moteur directement."
        ),
    )


class ExtractJobResponse(Base):
    skills: list[JobSkill]
    warnings: list[str] = Field(default_factory=list)


# =============================================================================
# POST /ai/match
# =============================================================================


class CvPayload(Base):
    """Un CV déjà extrait, tel que `/ai/extract-cv` l'a rendu.

    Pourquoi le CV est renvoyé au lieu d'être réextrait : l'extraction et le
    matching sont séparés pour que les **trois parcours** de la section 17.1
    (catalogue, offre unique, texte collé) passent par le même calcul de score.
    La règle d'identité devient alors testable, et c'est le test de cohérence que
    la section 26 exige déjà.
    """

    raw_text: str = Field(min_length=1)
    skills: list[CvSkill] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    education_domains: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class JobPayload(Base):
    """Une offre déjà extraite.

    `title` et `description` sont transmis parce que `S_global` et `S_projects`
    comparent des TEXTES, pas des listes de compétences (sections 9.2 et 9.4).
    Le moteur ne reçoit rien d'autre : ni `gold_skills`, ni `gold_conditions`,
    ni `source_url` (section 6.3).
    """

    id: str
    title: str
    description: str = ""
    domain: str | None = Field(
        default=None,
        description=(
            "Domaine de l'offre, pour S_education (section 9.3). Absent ⇒ "
            "S_education = 0, ce qui est le comportement prévu et non une erreur. "
            "Attention à `autre`, dont la colonne vaut 0,0 partout : piège "
            "signalé par la section 36, à ne jamais utiliser par commodité."
        ),
    )
    skills: list[JobSkill] = Field(default_factory=list)


class MatchRequest(Base):
    cv: CvPayload
    jobs: list[JobPayload] = Field(min_length=1)


class SkillResult(Base):
    """Le sort d'une compétence de l'offre face au CV (section 13)."""

    job_skill: str
    weight: int
    label: Etiquette
    cv_skill: str | None = None
    cv_term: str | None = None
    similarity: float | None = Field(
        default=None,
        description=(
            "OBLIGATOIRE pour SEMANTIC, interdite pour EXACT et ALIAS, "
            "FACULTATIVE pour MISSING. La description précédente disait "
            "« présente pour SEMANTIC seulement » : c'était faux, et mesuré le "
            "2026-12-06 — le moteur gelé rend aussi la similarité mesurée quand "
            "elle est SOUS τ (`ci-cd` à 0,2973 en MISSING). La section 8 "
            "interdit le crédit partiel sous le seuil, pas la traçabilité de la "
            "mesure. Pour EXACT et ALIAS, en revanche, aucun cosinus n'est "
            "calculé : mᵢ vaut 1 par identité d'identifiant canonique, et un "
            "nombre y laisserait croire à une mesure de proximité. Contrainte "
            "correspondante en base : migration V6."
        ),
    )
    evidence: list[str] | None = Field(
        default=None, description="Preuves mises en forme pour l'affichage."
    )
    cv_section_reliable: bool | None = Field(
        default=None,
        description=(
            "Faux quand AU MOINS UNE preuve de la compétence du CV vient d'une "
            "section au découpage incertain (colonnes entrelacées, titre "
            "détaché : D-028). `None` quand il n'y a pas de compétence du CV en "
            "face, donc pour tout `MISSING`.\n\n"
            "**Champ AJOUTÉ le 2026-12-06, rien n'a été modifié ni retiré.** "
            "Pourquoi il est nécessaire : le moteur gelé aplatit les preuves "
            "d'un résultat de matching en chaînes de caractères "
            "(`scoring.ResultatCompetence.evidence: tuple[str, ...]`), donc "
            "`section_reliable`, que `Evidence` transporte bien sur "
            "`/ai/extract-cv`, ne survivait pas jusqu'à `/ai/match`. "
            "L'interface ne pouvait donc pas poser le badge « section "
            "incertaine » par compétence qu'exige la section 18.\n\n"
            "**Ce que ce champ n'est pas** : une information reconstruite. Elle "
            "est reprise de la MÊME compétence du CV que le moteur a appariée, "
            "désignée par `cv_skill`, dans la charge utile reçue. L'enveloppe la "
            "transporte, elle ne la déduit pas — et elle ne touche à aucun "
            "score : le moteur n'est pas modifié (D-039)."
        ),
    )


class Subscores(Base):
    skills: float
    projects: float
    education: float
    global_: float = Field(
        alias="global",
        description="`global` est un mot réservé côté Python ; l'alias JSON reste « global ».",
    )

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class MatchResult(Base):
    job_id: str
    score: float = Field(ge=0.0, le=1.0)
    percentage: int = Field(
        ge=0, le=100, description="100 × S_match, arrondi (section 9.6)."
    )
    subscores: Subscores
    skills: list[SkillResult]
    conditions: list[str] = Field(
        default_factory=list,
        description=(
            "TOUJOURS VIDE. Le module de conditions est abandonné (D-014), mais la "
            "clé reste : la section 14 exige que les conditions ne modifient jamais "
            "S_match, et une liste structurellement vide le rend vrai par "
            "construction plutôt que par discipline."
        ),
    )
    config_version: str = Field(
        description=(
            "`frozen-v1` dans la démonstration. Un score sans son identifiant de "
            "configuration n'est pas interprétable (section 13)."
        )
    )
    warnings: list[str] = Field(default_factory=list)


class MatchResponse(Base):
    """Le classement, du meilleur score au moins bon.

    Les égalités sont départagées par l'identifiant de l'offre, comme dans le
    moteur : un tri instable rendrait deux exécutions non identiques et
    contredirait la section 7.
    """

    results: list[MatchResult]
    config_version: str


# =============================================================================
# GET /health
# =============================================================================


class HealthResponse(Base):
    status: Literal["ok"]
    config_version: str
    embedding_model: str
    embedding_revision: str
    frozen: bool = Field(
        description=(
            "Toujours vrai : le service refuse de démarrer sans la configuration "
            "gelée. Exposé pour que la démonstration puisse le MONTRER."
        )
    )
    image_empreinte: str = Field(
        default="",
        description=(
            "Empreinte du contenu de `ai-engine/` sur lequel l'image a été "
            "construite, gravée par le Dockerfile. Vide hors conteneur. "
            "CHAMP AJOUTÉ le 2026-12-07, rien de modifié : il permet à la suite "
            "Java de détecter qu'elle parle à un service `ai` PÉRIMÉ, ce qui a "
            "coûté une fausse piste le 2026-12-06. Aucun calcul n'en dépend."
        ),
    )
