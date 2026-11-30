from src.extractors import extract_findings
from src.models import Category


def _categories(sentences):
    return {(f.sentence_index, f.category) for f in extract_findings(sentences)}


def test_detects_obligation():
    found = _categories(["The provider must maintain a register."])
    assert (0, Category.OBLIGATION.value) in found


def test_detects_risk():
    found = _categories(["This is a serious non-compliance that may attract penalties."])
    assert (0, Category.RISK.value) in found


def test_detects_deadline_phrases():
    f = extract_findings(["A report must be submitted within 24 hours."])
    deadlines = [x for x in f if x.category == Category.DEADLINE.value]
    assert deadlines
    assert deadlines[0].evidence == "within 24 hours"


def test_detects_responsibility_requires_role_and_cue():
    # role + responsibility cue => responsibility
    found = _categories(["The registered nurse is responsible for care."])
    assert (0, Category.RESPONSIBILITY.value) in found
    # role without any responsibility cue => no responsibility finding
    found2 = _categories(["The nurse smiled warmly at the visitor."])
    assert (0, Category.RESPONSIBILITY.value) not in found2


def test_detects_action():
    found = _categories(["Staff must notify the manager and document the event."])
    assert (0, Category.ACTION.value) in found


def test_whole_word_matching_avoids_false_positives():
    # "reported" should not match the action cue "report"
    f = extract_findings(["The incident was reported yesterday."])
    actions = [x for x in f if x.category == Category.ACTION.value]
    assert actions == []


def test_no_findings_on_neutral_text():
    assert extract_findings(["The weather was pleasant today."]) == []


def test_deadline_recurring():
    f = extract_findings(["The audit is conducted quarterly."])
    cats = {x.category for x in f}
    assert Category.DEADLINE.value in cats
