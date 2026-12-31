"""A copy of the text being checked is not an independent check of it.

`independent` is a word the provider says about their own record. A record that names the same source text
(`detail["source_sha256"]`) as the support it is meant to verify is that source again under another id, so it does not
count as independent, whatever it says. Records that name no source text cannot be compared and are judged as before.
"""
from __future__ import annotations

from conservation_kernel import Actor, EvidenceRecord, EvidenceRegistry
from conservation_kernel.enums import EvidenceKind

VERIFY = {EvidenceKind.INDEPENDENT_VERIFICATION}


def record(evidence_id, kind, *, text="aaa", subject="p0", independent=False, active=True, detail=None):
    return EvidenceRecord(evidence_id=evidence_id, subject_id=subject, kind=kind, provided_by=Actor.system(evidence_id),
                          independent=independent, active=active,
                          detail={"source_sha256": text} if detail is None else detail)


def registry(*records):
    held = EvidenceRegistry()
    for item in records:
        held.add_evidence(item)
    return held


def seen(**kwargs):
    return record("seen", EvidenceKind.SOURCE_OBSERVATION, **kwargs)


def check(**kwargs):
    return record("check", EvidenceKind.INDEPENDENT_VERIFICATION, independent=True, **kwargs)


def independent(held, subjects=("p0",)):
    return held.has_active_evidence(("check",), subject_ids=set(subjects), kinds=VERIFY, independent=True)


def test_a_check_that_names_the_same_text_as_the_support_is_not_independent():
    assert independent(registry(seen(), check())) is False


def test_the_order_they_were_added_in_does_not_matter():
    assert independent(registry(check(), seen())) is False


def test_a_check_that_names_other_text_still_counts():
    assert independent(registry(seen(), check(text="bbb"))) is True


def test_withdrawing_the_original_does_not_make_its_copy_independent():
    assert independent(registry(seen(active=False), check())) is False


def test_text_recorded_for_another_proposition_is_not_what_this_check_verifies():
    assert independent(registry(seen(subject="p9"), check())) is True


def test_a_parent_propositions_text_counts_when_the_parent_is_one_of_the_subjects():
    assert independent(registry(seen(subject="parent"), check()), subjects=("p0", "parent")) is False


def test_records_that_name_no_text_are_judged_as_before():
    assert independent(registry(seen(detail={}), check(detail={}))) is True
    assert independent(registry(seen(), check(detail={}))) is True


def test_a_copy_is_still_ordinary_support_when_independence_is_not_asked_for():
    held = registry(seen(), check())
    assert held.has_active_evidence(("check",), subject_ids={"p0"}, kinds=VERIFY) is True


def test_the_view_a_verifier_reads_gives_the_same_answer():
    view = registry(seen(), check()).at(None)
    assert view.has_active_evidence(("check",), subject_ids={"p0"}, kinds=VERIFY, independent=True) is False
