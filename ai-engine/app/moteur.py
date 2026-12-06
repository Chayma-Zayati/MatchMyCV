"""Chargement du moteur gelé et traduction JSON ↔ objets du moteur.

CE FICHIER NE CALCULE RIEN
==========================
Pas une formule, pas un seuil, pas un poids. Les quatre sous-scores, la cascade
de la section 8 et la pondération viennent entièrement de `matching_engine`, qui
est figé au tag `eval-test-v2` (D-039). La section 15 l'exige déjà pour les
scripts d'évaluation — « ne jamais recopier une formule dans `evaluation/` » — et
la raison vaut à l'identique ici : deux implémentations d'une même formule
finissent par donner deux scores, et celui du rapport cesse d'être vérifiable.

LE SERVICE REFUSE DE DÉMARRER SI LE MOTEUR N'EST PAS CELUI QUI A ÉTÉ ÉVALUÉ
===========================================================================
`config.charger(gelee=True)` vérifie `config/frozen.yaml` ET les empreintes
SHA-256 de `skills.yaml` et `education_domains.yaml`. Un alias ajouté au
dictionnaire pour faire joli sur une offre du catalogue fait donc **échouer le
démarrage**, pas changer le score en silence. C'est la garantie que la
démonstration montrée au jury correspond aux chiffres du rapport.

`gelee=True` est écrit en dur, sans variable d'environnement : un interrupteur
serait un trou. L'application n'a aucun usage légitime de la configuration de
réglage.
"""

from __future__ import annotations

import dataclasses
import functools
import tempfile
from pathlib import Path

from matching_engine import config, education, embeddings, scoring, sections, skills, text

from app import schemas


@dataclasses.dataclass(frozen=True)
class Service:
    """Le moteur gelé, chargé une fois pour toute la vie du processus.

    FastAPI est sans état (section 15) : cet objet ne garde aucune donnée
    d'utilisatrice entre deux requêtes. Ce qu'il garde est le modèle
    d'embeddings et le dictionnaire, qui sont de la configuration en lecture
    seule — les recharger à chaque requête coûterait plusieurs secondes pour un
    résultat identique.
    """

    cfg: config.Config
    encodeur: embeddings.Encodeur
    dico: skills.Dictionnaire
    moteur: scoring.Moteur


@functools.lru_cache(maxsize=1)
def service() -> Service:
    """Charge le moteur gelé. Lève si la configuration n'est pas celle du gel."""
    cfg = config.charger(gelee=True)
    if not cfg.gelee:
        # Ceinture et bretelles : `charger(gelee=True)` lève déjà. Mais ce
        # service est le seul endroit où un démarrage silencieux sur la
        # configuration de réglage serait invisible et grave.
        raise config.ConfigurationGelee(
            "le service a obtenu une configuration non gelée : refus de démarrer"
        )
    encodeur = embeddings.Encodeur.charger(cfg)
    dico = skills.Dictionnaire.charger()
    return Service(
        cfg=cfg,
        encodeur=encodeur,
        dico=dico,
        moteur=scoring.Moteur(cfg=cfg, encodeur=encodeur, dico=dico),
    )


# =============================================================================
# Moteur → JSON
# =============================================================================


def _preuves_en_json(preuves: tuple[skills.Preuve, ...]) -> list[schemas.Evidence]:
    return [
        schemas.Evidence(
            term=p.terme,
            section=p.section,
            section_title=p.titre_section,
            excerpt=p.extrait,
            position=p.position,
            section_reliable=p.section_fiable,
        )
        for p in preuves
    ]


def extraction_cv_en_json(
    texte: str,
    extraction: skills.ExtractionCV,
    projets: list[str],
    domaines: list[str],
    texte_formation: str = "",
) -> schemas.ExtractCvResponse:
    return schemas.ExtractCvResponse(
        raw_text=texte,
        skills=[
            schemas.CvSkill(
                skill_id=c.skill_id,
                terms=list(c.termes),
                evidence=_preuves_en_json(c.preuves),
            )
            for c in extraction.competences
        ],
        projects=projets,
        education_domains=domaines,
        education_text=texte_formation,
        warnings=list(extraction.avertissements),
    )


def extraction_offre_en_json(
    extraction: skills.ExtractionOffre,
) -> schemas.ExtractJobResponse:
    return schemas.ExtractJobResponse(
        skills=[
            schemas.JobSkill(
                skill_id=c.skill_id,
                term=c.termes[0] if c.termes else "",
                requirement=c.ponderation,
                evidence=_preuves_en_json(c.preuves),
            )
            for c in extraction.competences
        ],
        warnings=[],
    )


def fiabilite_des_sections(charge: schemas.CvPayload) -> dict[str, bool]:
    """Pour chaque compétence du CV : son découpage était-il sûr ?

    Faux dès qu'**une** preuve vient d'une section incertaine. Le choix est
    volontairement pessimiste : si une seule des preuves affichées peut venir
    d'un découpage douteux, la réserve doit être montrée. L'inverse — n'avertir
    que si TOUTES les preuves sont douteuses — tairait le cas le plus fréquent,
    celui d'une compétence vue une fois dans une colonne mal séparée.

    Une compétence sans aucune preuve n'apparaît pas dans le résultat : son
    découpage n'est ni sûr ni douteux, il est inconnu, et `None` le dira.
    """
    return {
        c.skill_id: all(e.section_reliable for e in c.evidence)
        for c in charge.skills
        if c.evidence
    }


def resultat_en_json(
    job_id: str,
    resultat: scoring.Resultat,
    fiabilites: dict[str, bool] | None = None,
) -> schemas.MatchResult:
    """Traduit un `Resultat` sans rien recalculer.

    Le score et les sous-scores viennent de `Resultat.explication()`, déjà écrit
    et déjà testé, et non d'une seconde mise en forme faite ici.

    `fiabilites` est le seul ajout du 2026-12-06, et il ne touche aucun score :
    la fiabilité du découpage est reprise de la compétence du CV que le moteur a
    appariée, désignée par `cv_skill`. Le moteur aplatit ses preuves en chaînes
    de caractères, donc cette information se perdait entre `/ai/extract-cv`, qui
    la transporte, et `/ai/match`, qui ne la transportait pas. L'enveloppe la
    reconduit — elle ne la déduit pas, et elle ne consulte pas une autre source
    que celle que le moteur a lue.
    """
    explication = resultat.explication()
    fiabilites = fiabilites or {}

    competences = []
    for brute in explication["skills"]:
        vue = schemas.SkillResult.model_validate(brute)
        cv_skill = vue.cv_skill
        # `None` et non `True` quand il n'y a rien en face : pour un MISSING, il
        # n'y a aucune preuve, donc aucun decoupage a qualifier. Mettre `True`
        # affirmerait une surete qu'on n'a pas mesuree.
        if cv_skill is not None and cv_skill in fiabilites:
            vue = vue.model_copy(update={"cv_section_reliable": fiabilites[cv_skill]})
        competences.append(vue)

    return schemas.MatchResult(
        job_id=job_id,
        score=explication["score"],
        percentage=resultat.pourcentage,
        subscores=schemas.Subscores.model_validate(explication["subscores"]),
        skills=competences,
        conditions=explication["conditions"],
        config_version=explication["config_version"],
        warnings=explication["warnings"],
    )


# =============================================================================
# JSON → moteur
# =============================================================================


def _preuves_depuis_json(
    evidence: list[schemas.Evidence], termes_replis: list[str]
) -> tuple[skills.Preuve, ...]:
    """Reconstruit les preuves du moteur.

    `termes_replis` sert quand aucune preuve n'est transmise : l'étiquette
    `EXACT` contre `ALIAS` se décide sur l'ÉCRITURE du terme (section 8), donc
    perdre les termes dégraderait l'explication. Les deux étiquettes valent
    mᵢ = 1, le SCORE est donc intact dans tous les cas — mais afficher `ALIAS`
    là où le CV écrit la compétence à l'identique serait faux.
    """
    if evidence:
        return tuple(
            skills.Preuve(
                terme=e.term,
                section=e.section,
                titre_section=e.section_title,
                extrait=e.excerpt,
                position=e.position,
                section_fiable=e.section_reliable,
            )
            for e in evidence
        )
    return tuple(
        skills.Preuve(terme=t, section="?", titre_section="", extrait="", position=0)
        for t in termes_replis
    )


def cv_depuis_json(charge: schemas.CvPayload) -> skills.ExtractionCV:
    """Reconstruit l'`ExtractionCV` que `Moteur.apparier` attend.

    La segmentation est reconstruite **vide**, et c'est volontaire :
    `Moteur.apparier` ne lit que `competences` et `avertissements` (vérifié sur
    le moteur gelé). Transporter la segmentation entière dans le contrat aurait
    alourdi l'échange d'une donnée qu'aucun calcul ne consulte. Les projets et
    les domaines de formation, eux, sont bien transmis — mais comme arguments
    distincts d'`apparier`, parce que c'est ainsi que le moteur les reçoit.
    """
    return skills.ExtractionCV(
        competences=tuple(
            skills.CompetenceTrouvee(
                skill_id=c.skill_id,
                preuves=_preuves_depuis_json(c.evidence, c.terms),
            )
            for c in charge.skills
        ),
        segmentation=sections.Segmentation(sections=()),
        avertissements=tuple(charge.warnings),
    )


def offre_depuis_json(charge: schemas.JobPayload) -> skills.ExtractionOffre:
    return skills.ExtractionOffre(
        competences=tuple(
            skills.CompetenceTrouvee(
                skill_id=c.skill_id,
                preuves=_preuves_depuis_json(c.evidence, [c.term] if c.term else []),
                ponderation=c.requirement,
            )
            for c in charge.skills
        )
    )


def texte_offre(charge: schemas.JobPayload) -> str:
    """Le texte que le moteur compare pour `S_global` et `S_projects`.

    La composition `normaliser(titre) + "\\n" + normaliser(description)` est
    **exactement** celle d'`evaluation/run.py` et de `skills.extraire_offre`.
    Elle n'est pas indifférente : `S_global` encode ce texte, et le modèle le
    tronque à ses 128 premiers tokens (limite mesurée, section 31). Changer
    l'ordre ou le séparateur changerait donc ce qui entre dans le vecteur, et le
    score cesserait d'être celui du rapport.

    **La normalisation NFKC est indispensable ici**, et son absence a été un
    défaut de la première version de ce fichier. `/ai/extract-job` normalise de
    son côté avant d'extraire les compétences ; si `/ai/match` ne le faisait pas,
    une offre écrite en gras Unicode (cas réel du corpus, section 7.1) donnerait
    un `S_global` différent de celui de l'évaluation pour le même texte. Les
    compétences auraient été identiques, le score non — le genre d'écart qui
    produit un résultat plausible mais faux.
    """
    return f"{text.normaliser(charge.title)}\n{text.normaliser(charge.description)}"


# =============================================================================
# Extraction, côté fichiers
# =============================================================================


def extraire_pdf(contenu: bytes, nom: str = "cv.pdf") -> str:
    """Le texte normalisé d'un PDF reçu en mémoire.

    `text.depuis_pdf` prend un CHEMIN, pas des octets, et le moteur est figé :
    l'enveloppe écrit donc un fichier temporaire, qu'elle supprime aussitôt.
    C'est l'illustration de la règle du plan — « si un comportement du moteur
    gêne l'intégration, on adapte l'enveloppe » — et cela ne rend pas le service
    avec état : rien ne survit à la requête (section 15).
    """
    with tempfile.TemporaryDirectory() as dossier:
        chemin = Path(dossier) / "televerse.pdf"
        chemin.write_bytes(contenu)
        try:
            return text.depuis_pdf(chemin)
        except text.PdfInexploitable as erreur:
            # Le message du moteur nomme le fichier temporaire, qui ne veut rien
            # dire pour l'utilisatrice. On remet le nom qu'elle a envoyé, sans
            # toucher au reste du message, qui est le conseil utile.
            raise text.PdfInexploitable(
                str(erreur).replace(chemin.name, nom, 1)
            ) from erreur


def projets_et_domaines(
    service_: Service, texte: str
) -> tuple[list[str], list[str], str]:
    """Projets et domaines de formation, dans l'ordre exact d'`evaluation/run.py`.

    Même découpage, même source de mots-clés (`cfg.fichier_education`, jamais une
    liste recopiée, D-030). Une divergence ici suffirait à faire diverger
    `S_projects` et `S_education` entre l'application et l'évaluation.
    """
    segmentation = sections.decouper(texte)
    projets = list(sections.projets(segmentation))
    domaines = list(
        education.domaines_de_formation(
            segmentation.texte_de("formation"), service_.cfg.fichier_education
        )
    )
    return projets, domaines, segmentation.texte_de("formation")
