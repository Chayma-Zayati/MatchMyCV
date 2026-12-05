"""Évaluation de l'extraction des compétences (section 22, question QR3).

CE QUE CE MODULE MESURE
=======================
Précision, rappel et F1 **micro** entre les compétences extraites et les
compétences écrites à la main **avant** toute exécution de l'extracteur :

- **côté CV** : `evaluation/gold/cv_skills_gold.json`, les 12 CV de test ;
- **côté offres** : le champ `gold_skills` des 30 offres du corpus.

Aucune formule n'est recopiée ici : `micro_prf` vient de
`matching_engine.metrics` (section 15). Les `gold_*` ne sont lus que par ce
module d'évaluation et **jamais transmis au moteur** (section 6.3) : l'extracteur
reçoit le texte, rien d'autre.

DEUX CHIFFRES, ET POURQUOI ON PUBLIE LES DEUX (choix fixé avant l'exécution)
===========================================================================
Le gold des CV distingue trois listes, et la distinction change le résultat :

- `skills` : les compétences attendues, en identifiants canoniques ;
- `unresolved_terms` : des termes lus dans le CV qu'**aucun alias du
  dictionnaire ne reconnaît** (« subnetting », « VLAN », « Cisco Packet
  Tracer »). Le gold les déclare « faux négatifs attendus, à ne PAS corriger en
  enrichissant skills.yaml » — ce serait régler le dictionnaire sur le test
  (section 5.3) ;
- `non_skills` : des intitulés qui ressemblent à des compétences sans en être
  (« Diagnostic réseau »). Ils ne portent aucun identifiant, donc ils ne peuvent
  pas être comptés ; si l'extracteur en tirait une compétence, elle apparaîtrait
  comme un faux positif ordinaire.

Choisir une seule des deux lectures après avoir vu les chiffres serait du choix a
posteriori. On publie donc **les deux, toujours** :

1. **F1 d'extraction** (`skills` seul) : ce que l'extracteur trouve de ce que le
   dictionnaire sait exprimer. C'est la mesure de H4 (seuil F1 ≥ 0,80), parce que
   H4 porte sur l'extraction et non sur la couverture du vocabulaire.
2. **F1 de bout en bout** (`skills` + `unresolved_terms` comptés en faux
   négatifs) : ce que la chaîne complète trouve de ce qu'une lectrice humaine a
   relevé. Nécessairement plus bas, et c'est l'information qui compte pour QR3 :
   elle sépare les erreurs de l'extracteur des **lacunes du dictionnaire**.

L'écart entre les deux est l'estimation de la part du dictionnaire dans les
erreurs, qui est exactement ce que QR3 demande.
"""

from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "ai-engine"))

from matching_engine import metrics, sections, skills, split, text  # noqa: E402

GOLD_CV = RACINE / "evaluation" / "gold" / "cv_skills_gold.json"
OFFRES = sorted((RACINE / "dataset" / "jobs").glob("JOB-*.json"))


@dataclasses.dataclass(frozen=True)
class Detail:
    """Le résultat d'un document, conservé pour l'analyse d'erreurs (section 21)."""

    doc_id: str
    extraits: tuple[str, ...]
    attendus: tuple[str, ...]
    non_reconnus: tuple[str, ...] = ()

    @property
    def manques(self) -> tuple[str, ...]:
        return tuple(sorted(set(self.attendus) - set(self.extraits)))

    @property
    def superflus(self) -> tuple[str, ...]:
        return tuple(sorted(set(self.extraits) - set(self.attendus)))


@dataclasses.dataclass(frozen=True)
class ResultatExtraction:
    """Les deux lectures décrites dans l'en-tête, plus le détail par document."""

    extraction: metrics.ScoreExtraction
    bout_en_bout: metrics.ScoreExtraction
    details: tuple[Detail, ...]

    def en_dict(self) -> dict:
        return {
            "extraction": _resume(self.extraction),
            "bout_en_bout": _resume(self.bout_en_bout),
            "documents": [
                {
                    "id": d.doc_id,
                    "extraits": len(d.extraits),
                    "attendus": len(d.attendus),
                    "manques": list(d.manques),
                    "superflus": list(d.superflus),
                    "non_reconnus": list(d.non_reconnus),
                }
                for d in self.details
            ],
        }


def _resume(s: metrics.ScoreExtraction) -> dict:
    return {
        "precision": round(s.precision, 4),
        "rappel": round(s.rappel, 4),
        "f1": round(s.f1, 4),
        "tp": s.tp,
        "fp": s.fp,
        "fn": s.fn,
    }


def evaluer_cvs(dico: skills.Dictionnaire, cv_ids: list[str]) -> ResultatExtraction:
    """P, R, F1 d'extraction sur des CV dont le gold est écrit.

    Lire un CV de test exige que le verrou de `split` soit ouvert : cette
    fonction ne le lève pas elle-même, c'est à l'appelant de le faire avec une
    raison écrite et journalisée (section 24).
    """
    gold = json.loads(GOLD_CV.read_text(encoding="utf-8"))["cvs"]
    details: list[Detail] = []
    for cv_id in cv_ids:
        attendu = gold.get(cv_id)
        if attendu is None:
            continue
        contenu = text.depuis_pdf(split.cv_path(cv_id))
        extraction = skills.extraire_cv(contenu, dico)
        details.append(
            Detail(
                doc_id=cv_id,
                extraits=tuple(sorted(c.skill_id for c in extraction.competences)),
                attendus=tuple(attendu.get("skills", [])),
                non_reconnus=tuple(attendu.get("unresolved_terms", [])),
            )
        )
    return _assembler(details)


def evaluer_offres(dico: skills.Dictionnaire) -> ResultatExtraction:
    """P, R, F1 d'extraction sur les `gold_skills` des 30 offres du corpus.

    `required` et `preferred` sont réunis : la section 22 mesure quelles
    compétences sont trouvées, pas comment elles sont pondérées. Le classement
    required / preferred est une autre question, et la mesurer ici mélangerait
    deux erreurs différentes.
    """
    details: list[Detail] = []
    for chemin in OFFRES:
        offre = json.loads(chemin.read_text(encoding="utf-8"))
        if offre.get("origin") != "CORPUS":
            continue
        or_ = offre.get("gold_skills") or {}
        attendus = tuple(or_.get("required", [])) + tuple(or_.get("preferred", []))
        if not attendus:
            continue
        extraction = skills.extraire_offre(
            text.normaliser(offre["title"]),
            text.normaliser(offre["description"]),
            dico,
            exiger_minimum=False,  # D-024 : le seuil ne s'applique pas au corpus figé
        )
        details.append(
            Detail(
                doc_id=offre["id"],
                extraits=tuple(sorted(c.skill_id for c in extraction.competences)),
                attendus=attendus,
            )
        )
    return _assembler(details)


def _assembler(details: list[Detail]) -> ResultatExtraction:
    extraction = metrics.micro_prf(
        (set(d.extraits), set(d.attendus)) for d in details
    )
    # Bout en bout : chaque terme non reconnu par le dictionnaire est un faux
    # négatif de plus. On ne l'ajoute pas aux `attendus` sous forme
    # d'identifiant — il n'en a pas, c'est tout le problème — donc on le compte
    # directement.
    non_reconnus = sum(len(d.non_reconnus) for d in details)
    bout_en_bout = dataclasses.replace(
        extraction, fn=extraction.fn + non_reconnus
    )
    return ResultatExtraction(
        extraction=extraction, bout_en_bout=bout_en_bout, details=tuple(details)
    )


def afficher(titre: str, resultat: ResultatExtraction) -> None:
    e, b = resultat.extraction, resultat.bout_en_bout
    print()
    print(f"  {titre} — {len(resultat.details)} documents")
    print(f"    {'lecture':<26}{'P':>8}{'R':>8}{'F1':>8}   TP/FP/FN")
    print(f"    {'extraction (skills)':<26}{e.precision:>8.4f}{e.rappel:>8.4f}"
          f"{e.f1:>8.4f}   {e.tp}/{e.fp}/{e.fn}")
    print(f"    {'bout en bout':<26}{b.precision:>8.4f}{b.rappel:>8.4f}"
          f"{b.f1:>8.4f}   {b.tp}/{b.fp}/{b.fn}")
    verdict = "ATTEINT" if e.atteint_h4 else "NON ATTEINT"
    print(f"    H4 (F1 d'extraction >= 0,80) : {verdict} ({e.f1:.4f})")
