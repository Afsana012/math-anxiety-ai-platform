"""Load seed data: topics/concepts/prerequisites (Class 8-12) + questionnaire items
+ demo question bank (data/seed_questions_demo.json).

Run from backend/:  .venv/bin/python seed.py
Idempotent: existing topics/concepts/items/questions (by name/text) are skipped.
Demo questions are SAMPLE items for making Phase 1 demo-able, not vetted
curriculum questions — review/replace before research or real student use.
A question listed for class_levels [9, 10] is stored once per level, because
the test endpoint serves questions by exact class_level; without the copy a
Class 10 (or Class 12) student would receive zero questions.
"""
import json
import pathlib

from app.database import Base, SessionLocal, engine
from app.models import Concept, ConceptPrerequisite, Question, QuestionConcept, QuestionnaireItem, Topic

Base.metadata.create_all(bind=engine)
DATA = pathlib.Path(__file__).resolve().parent.parent / "data"


def main():
    db = SessionLocal()
    seed = json.loads((DATA / "seed_topics_concepts.json").read_text())

    concept_by_name: dict[str, Concept] = {}
    pending_prereqs: list[tuple[str, str]] = []

    for cls in seed["classes"]:
        for topic_data in cls["topics"]:
            topic = db.query(Topic).filter(Topic.name == topic_data["name"]).first()
            if topic is None:
                topic = Topic(name=topic_data["name"])
                db.add(topic)
                db.flush()
            for c in topic_data["concepts"]:
                concept = (
                    db.query(Concept)
                    .filter(Concept.topic_id == topic.id, Concept.name == c["name"])
                    .first()
                )
                if concept is None:
                    concept = Concept(topic_id=topic.id, name=c["name"])
                    db.add(concept)
                    db.flush()
                concept_by_name[c["name"]] = concept
                for pre in c.get("prerequisites", []):
                    pending_prereqs.append((c["name"], pre))
    db.flush()

    added_pre = 0
    for name, pre_name in pending_prereqs:
        concept = concept_by_name.get(name)
        pre = concept_by_name.get(pre_name) or db.query(Concept).filter(Concept.name == pre_name).first()
        if concept is None or pre is None:
            print(f"WARN: prerequisite target not found: {name} <- {pre_name}")
            continue
        exists = db.get(ConceptPrerequisite, (concept.id, pre.id))
        if exists is None:
            db.add(ConceptPrerequisite(concept_id=concept.id, prerequisite_concept_id=pre.id))
            added_pre += 1

    q = json.loads((DATA / "seed_questionnaire.json").read_text())
    added_items = 0
    for item in q["items"]:
        exists = db.query(QuestionnaireItem).filter(QuestionnaireItem.item_text == item["text"]).first()
        if exists is None:
            db.add(QuestionnaireItem(item_text=item["text"],
                                     is_reverse_scored=item["is_reverse_scored"],
                                     sort_order=item["sort_order"]))
            added_items += 1

    db.commit()
    print(f"topics={db.query(Topic).count()} concepts={db.query(Concept).count()} "
          f"prerequisites_added={added_pre} questionnaire_items_added={added_items} "
          f"questionnaire_items={db.query(QuestionnaireItem).count()}")

    # ---- demo question bank (sample items, not vetted) ----
    qbank_path = DATA / "seed_questions_demo.json"
    added_q = 0
    if qbank_path.exists():
        qbank = json.loads(qbank_path.read_text())
        for item in qbank["questions"]:
            concept = concept_by_name.get(item["concept"]) or db.query(Concept).filter(
                Concept.name == item["concept"]).first()
            if concept is None:
                print(f"WARN: question concept not found: {item['concept']}")
                continue
            for level in item["class_levels"]:
                exists = db.query(Question).filter(
                    Question.question_text == item["question_text"],
                    Question.class_level == level).first()
                if exists is not None:
                    continue
                q = Question(
                    question_text=item["question_text"],
                    class_level=level,
                    question_type=item["question_type"],
                    options=json.dumps(item["options"]) if item.get("options") else None,
                    correct_answer=item["correct_answer"],
                    difficulty=item.get("difficulty", "medium"),
                )
                db.add(q)
                db.flush()
                db.add(QuestionConcept(question_id=q.id, concept_id=concept.id))
                added_q += 1
        db.commit()
    print(f"demo_questions_added={added_q} questions={db.query(Question).count()}")
    db.close()


if __name__ == "__main__":
    main()
