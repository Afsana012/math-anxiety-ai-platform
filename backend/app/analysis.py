"""Analysis v1 — scoring, knowledge-gap detection, rule-based screening.

Transparent interim rules (documented in docs/ANALYSIS_V1.md). This is NOT ML
and NOT a clinical diagnosis. ML replaces the fusion step in Phase 2 after
real student data exists; the component scores and gap logic stay the same.

Report rules encoded here:
- A concept is judged only with enough evidence (MIN_EVIDENCE responses).
- Working memory is reported separately; in fusion it carries only a small
  weight and can never alone determine the level.
- Timed vs untimed difference is auxiliary evidence only.
- Behavioural signals are supplementary only.
"""
from sqlalchemy.orm import Session as DbSession

from .models import (
    AssessmentSession,
    BehaviouralIndicators,
    Concept,
    ConceptPrerequisite,
    GapProfile,
    Question,
    QuestionConcept,
    QuestionnaireItem,
    QuestionnaireResponse,
    Response,
    ScreeningResult,
    WorkingMemoryResult,
)

MIN_EVIDENCE = 3

# status thresholds on concept score %
def concept_status(score_percent: float) -> str:
    if score_percent >= 80:
        return "strong"
    if score_percent >= 60:
        return "moderate"
    if score_percent >= 40:
        return "needs_practice"
    return "weak"


def _percent(correct: int, total: int) -> float | None:
    return round(correct / total * 100, 2) if total else None


def questionnaire_score(db: DbSession, session_id: str) -> float | None:
    rows = db.query(QuestionnaireResponse).filter(
        QuestionnaireResponse.session_id == session_id).all()
    if not rows:
        return None
    total = 0
    for r in rows:
        item = db.get(QuestionnaireItem, r.item_id)
        v = r.likert_value
        if item is not None and item.is_reverse_scored:
            v = 6 - v
        total += v
    n = len(rows)
    return round((total - n) / (4 * n) * 100, 2)  # normalise 1..5 -> 0..100


def _parse_level(academic_level: str | None) -> int | None:
    if academic_level:
        digits = "".join(ch for ch in academic_level if ch.isdigit())
        if digits:
            lvl = int(digits)
            if 8 <= lvl <= 12:
                return lvl
    return None


def _student_level(db: DbSession, session: AssessmentSession) -> int | None:
    from .models import User
    student = db.get(User, session.student_id)
    return _parse_level(student.academic_level) if student else None


def _type_scores(db: DbSession, session_id: str,
                 own_level: int | None = None) -> tuple[float | None, float | None]:
    """Headline diagnostic/fluency scores count ONLY the student's own class
    level. Prerequisite questions from earlier classes feed the gap profile
    (analyse_gaps uses all responses) but never dilute the headline score."""
    responses = db.query(Response).filter(Response.session_id == session_id).all()
    diag_c = diag_t = flu_c = flu_t = 0
    for r in responses:
        q = db.get(Question, r.question_id)
        if q is None:
            continue
        if own_level is not None and q.class_level != own_level:
            continue  # prerequisite question: gap evidence only
        if q.question_type == "fluency":
            flu_t += 1
            flu_c += 1 if r.is_correct else 0
        else:
            diag_t += 1
            diag_c += 1 if r.is_correct else 0
    return _percent(diag_c, diag_t), _percent(flu_c, flu_t)


def _diagnostic_score_for_session(db: DbSession, session_id: str) -> float | None:
    session = db.get(AssessmentSession, session_id)
    own_level = _student_level(db, session) if session else None
    d, _ = _type_scores(db, session_id, own_level=own_level)
    return d


def timed_untimed_gap(db: DbSession, session: AssessmentSession) -> float | None:
    """Untimed diagnostic % minus timed diagnostic % across the student's
    completed sessions (including this one). Auxiliary evidence only."""
    sessions = db.query(AssessmentSession).filter(
        AssessmentSession.student_id == session.student_id,
        AssessmentSession.status == "completed").all()
    timed, untimed = [], []
    for s in sessions:
        score = _diagnostic_score_for_session(db, s.id)
        if score is None:
            continue
        if s.mode == "timed":
            timed.append(score)
        elif s.mode == "untimed":
            untimed.append(score)
    if timed and untimed:
        return round(sum(untimed) / len(untimed) - sum(timed) / len(timed), 2)
    return None


def analyse_gaps(db: DbSession, session: AssessmentSession) -> tuple[list[GapProfile], list[dict]]:
    """Returns (gap rows created, insufficient-evidence concept list)."""
    responses = db.query(Response).filter(Response.session_id == session.id).all()
    per_concept: dict[str, list[Response]] = {}
    for r in responses:
        for qc in db.query(QuestionConcept).filter(QuestionConcept.question_id == r.question_id).all():
            per_concept.setdefault(qc.concept_id, []).append(r)

    db.query(GapProfile).filter(GapProfile.session_id == session.id).delete()
    gaps: list[GapProfile] = []
    insufficient: list[dict] = []
    for concept_id, rs in per_concept.items():
        concept = db.get(Concept, concept_id)
        if len(rs) < MIN_EVIDENCE:
            insufficient.append({
                "concept_id": concept_id,
                "concept_name": concept.name if concept else concept_id,
                "evidence_count": len(rs),
                "min_evidence_required": MIN_EVIDENCE,
            })
            continue
        correct = sum(1 for r in rs if r.is_correct)
        score = _percent(correct, len(rs))
        gap = GapProfile(session_id=session.id, concept_id=concept_id,
                         score_percent=score, evidence_count=len(rs),
                         status=concept_status(score))
        db.add(gap)
        gaps.append(gap)
    db.flush()
    return gaps, insufficient


def analyse_session(db: DbSession, session: AssessmentSession) -> ScreeningResult:
    responses = db.query(Response).filter(Response.session_id == session.id).all()

    q_score = questionnaire_score(db, session.id)
    diag_score, flu_score = _type_scores(db, session.id, own_level=_student_level(db, session))
    wm = db.query(WorkingMemoryResult).filter(
        WorkingMemoryResult.session_id == session.id).first()
    wm_score = float(wm.score) if wm and wm.score is not None else None
    gap_value = timed_untimed_gap(db, session)

    # behavioural aggregates (supplementary)
    if responses:
        avg_rt = int(sum(r.response_time_ms or 0 for r in responses) / len(responses))
        changes = sum(r.answer_changes or 0 for r in responses)
        deletions = sum(r.deletions or 0 for r in responses)
        hesitations = sum(1 for r in responses if (r.pause_ms or 0) >= 1000)
    else:
        avg_rt, changes, deletions, hesitations = None, 0, 0, 0
    bi = db.query(BehaviouralIndicators).filter(
        BehaviouralIndicators.session_id == session.id).first()
    if bi is None:
        bi = BehaviouralIndicators(session_id=session.id)
        db.add(bi)
    bi.avg_response_time_ms = avg_rt
    bi.hesitation_count = hesitations
    bi.answer_change_count = changes
    bi.deletion_count = deletions

    behavioural_component = None
    if responses:
        avg_changes = changes / len(responses)
        avg_deletions = deletions / len(responses)
        behavioural_component = min(100.0, avg_changes * 33 + avg_deletions * 25)

    # ---- rule-based fusion v1 (weights documented in docs/ANALYSIS_V1.md) ----
    components: dict[str, tuple[float, float]] = {}  # name -> (value 0..100 anxiety-indicating, weight)
    if q_score is not None:
        components["questionnaire"] = (q_score, 0.45)
    if diag_score is not None:
        components["performance_inverse"] = (100 - diag_score, 0.20)
    if flu_score is not None:
        components["fluency_inverse"] = (100 - flu_score, 0.10)
    if gap_value is not None:
        components["timed_untimed_gap"] = (max(0.0, min(100.0, gap_value * 2)), 0.10)
    if wm_score is not None:
        components["working_memory_inverse"] = (100 - wm_score, 0.05)  # small weight; never alone
    if behavioural_component is not None:
        components["behavioural_supplementary"] = (behavioural_component, 0.10)

    missing: list[str] = []
    if q_score is None:
        missing.append("questionnaire not completed")
    if diag_score is None:
        missing.append("no diagnostic responses")
    if flu_score is None:
        missing.append("no fluency responses")
    if gap_value is None:
        missing.append("timed/untimed comparison needs both a timed and an untimed completed session")
    if wm_score is None:
        missing.append("working-memory task not completed")

    fused = None
    level = None
    if components:
        total_w = sum(w for _, w in components.values())
        fused = round(sum(v * w for v, w in components.values()) / total_w, 2)
        level = "low" if fused < 35 else ("moderate" if fused <= 65 else "high")

    uncertainty = (
        "Rule-based educational screening (v1), not ML and not a clinical diagnosis. "
        + (("Missing components: " + "; ".join(missing) + ". ") if missing else "All components present. ")
        + "Working memory is reported separately and never alone determines this level. "
        + "Behavioural signals are supplementary evidence only."
    )

    result = db.query(ScreeningResult).filter(
        ScreeningResult.session_id == session.id).first()
    if result is None:
        result = ScreeningResult(session_id=session.id)
        db.add(result)
    result.questionnaire_score = q_score
    result.diagnostic_score = diag_score
    result.fluency_score = flu_score
    result.timed_untimed_gap = gap_value
    result.working_memory_score = wm_score
    result.fused_level = level
    result.method = "rule_v1"
    result.uncertainty_note = uncertainty
    result.is_educational_only = True
    db.flush()
    return result


def gap_dict(db: DbSession, gap: GapProfile) -> dict:
    concept = db.get(Concept, gap.concept_id)
    prereqs = []
    for p in db.query(ConceptPrerequisite).filter(
            ConceptPrerequisite.concept_id == gap.concept_id).all():
        pc = db.get(Concept, p.prerequisite_concept_id)
        prereqs.append({"concept_id": p.prerequisite_concept_id,
                        "concept_name": pc.name if pc else p.prerequisite_concept_id})
    return {
        "concept_id": gap.concept_id,
        "concept_name": concept.name if concept else gap.concept_id,
        "score_percent": float(gap.score_percent),
        "evidence_count": gap.evidence_count,
        "status": gap.status,
        "prerequisites": prereqs,
    }


# ---------- recommendations + progress ----------
from .models import LearningResource, ProgressSnapshot, Recommendation, ResourceConcept


def generate_recommendations(db: DbSession, session: AssessmentSession,
                             gaps: list[GapProfile]) -> list[Recommendation]:
    """Personalised, evidence-based recommendations (REQ-67-71).
    Language is non-stigmatising: 'needs extra practice on X', never 'bad at X'.
    Prerequisites are surfaced first when they are also weak."""
    db.query(Recommendation).filter(Recommendation.session_id == session.id).delete()
    status_by_concept = {g.concept_id: g for g in gaps}
    ordered = sorted(
        [g for g in gaps if g.status in ("weak", "needs_practice")],
        key=lambda g: (0 if g.status == "weak" else 1, float(g.score_percent)),
    )
    created: list[Recommendation] = []
    priority = 1
    for gap in ordered:
        concept = db.get(Concept, gap.concept_id)
        cname = concept.name if concept else gap.concept_id
        reason = (f"Needs extra practice on {cname} — scored {float(gap.score_percent):.0f}% "
                  f"across {gap.evidence_count} questions in this assessment.")
        prereq_names = []
        for p in db.query(ConceptPrerequisite).filter(
                ConceptPrerequisite.concept_id == gap.concept_id).all():
            pg = status_by_concept.get(p.prerequisite_concept_id)
            if pg is not None and pg.status in ("weak", "needs_practice"):
                pc = db.get(Concept, p.prerequisite_concept_id)
                prereq_names.append(pc.name if pc else p.prerequisite_concept_id)
        if prereq_names:
            reason += " Start with the prerequisite first: " + ", ".join(prereq_names) + "."
        resources = db.query(LearningResource).join(
            ResourceConcept, ResourceConcept.resource_id == LearningResource.id).filter(
            ResourceConcept.concept_id == gap.concept_id,
            LearningResource.is_active == True).all()
        if not resources:
            rec = Recommendation(student_id=session.student_id, session_id=session.id,
                                 concept_id=gap.concept_id, resource_id=None,
                                 reason=reason, priority=priority)
            db.add(rec)
            created.append(rec)
        for r in resources:
            rec = Recommendation(student_id=session.student_id, session_id=session.id,
                                 concept_id=gap.concept_id, resource_id=r.id,
                                 reason=reason, priority=priority)
            db.add(rec)
            created.append(rec)
        priority += 1

    # anxiety-support suggestion (educational support, not treatment)
    sr = db.query(ScreeningResult).filter(ScreeningResult.session_id == session.id).first()
    if sr is not None and sr.fused_level in ("moderate", "high") and ordered:
        weakest = ordered[0]
        concept = db.get(Concept, weakest.concept_id)
        cname = concept.name if concept else "mathematics"
        rec = Recommendation(
            student_id=session.student_id, session_id=session.id,
            concept_id=weakest.concept_id, resource_id=None,
            reason=(f"Your screening suggests mathematics anxiety may be affecting your performance. "
                    f"Try practising {cname} in untimed mode first, in short sessions, "
                    f"before attempting timed questions. This is educational support, not a diagnosis."),
            priority=priority)
        db.add(rec)
        created.append(rec)
    db.flush()
    return created


def create_progress_snapshot(db: DbSession, session: AssessmentSession) -> ProgressSnapshot:
    sr = db.query(ScreeningResult).filter(ScreeningResult.session_id == session.id).first()
    existing = db.query(ProgressSnapshot).filter(
        ProgressSnapshot.session_id == session.id).first()
    count = db.query(ProgressSnapshot).filter(
        ProgressSnapshot.student_id == session.student_id).count()
    if existing is None:
        snap = ProgressSnapshot(
            student_id=session.student_id, session_id=session.id,
            sequence_no=count + 1,
            overall_score=sr.diagnostic_score if sr else None,
            anxiety_level=sr.fused_level if sr else None)
        db.add(snap)
        db.flush()
        return snap
    existing.overall_score = sr.diagnostic_score if sr else None
    existing.anxiety_level = sr.fused_level if sr else None
    db.flush()
    return existing
