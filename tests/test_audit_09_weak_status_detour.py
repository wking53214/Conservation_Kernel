"""An unsupported claim must not reach a supported status by taking a detour.

UNKNOWN -> INFERENCE always needed a named method and active support, but that
was the only move checked. UNKNOWN -> ESTIMATED -> INFERENCE, with no evidence
and no approval, was accepted one step at a time (measured 2026-12-17). The rule
is now one boundary: INFERENCE and ESTIMATED say a claim rests on something, so
entering either from a status that does not say so needs support. These tests
check the boundary rather than a list of routes.
"""

from dataclasses import replace
from itertools import permutations

import pytest

from conservation_kernel.enums import Dimension, EpistemicStatus, EvidenceKind, OriginStatus, TransitionKind, UncertaintyState
from conservation_kernel.events import DeclaredChange, EvidenceRecord, TransformationRecord
from conservation_kernel.kernel import ConservationKernel
from conservation_kernel.model import Actor, Artifact, Proposition, Uncertainty
from conservation_kernel.registry import EvidenceRegistry

E = EpistemicStatus
SUPPORTED = (E.INFERENCE, E.ESTIMATED)
UNSUPPORTED = (E.UNKNOWN, E.CONFLICTED, E.SIMULATED, E.ASSUMPTION, E.RECOMMENDATION, E.DECISION)
CODE = {E.INFERENCE: "INFERENCE_WITHOUT_SUPPORT", E.ESTIMATED: "ESTIMATE_WITHOUT_SUPPORT"}


def _kernel(*evidence):
    registry = EvidenceRegistry()
    for item in evidence:
        registry.add_evidence(item)
    return ConservationKernel(registry=registry, allow_unguarded_roots=True, allow_unguarded_evidence=True)


def _evidence(kind=EvidenceKind.SOURCE_OBSERVATION, subject="p", active=True, provider=None):
    return EvidenceRecord(evidence_id="ev", subject_id=subject, kind=kind,
                          provided_by=provider or Actor.external("witness"), active=active)


def _claim(status, pid="p", **changes):
    values = dict(uncertainty=Uncertainty(UncertaintyState.UNCERTAIN, "nobody has checked"),
                  source_refs=("source:note",), derivation_method="comparison")
    return Proposition(pid, "The launch caused the queue spike.", status, OriginStatus.MACHINE_ORIGINATED, **{**values, **changes})


def _root(kernel, *claims):
    root = Artifact("a0", "note", claims, Actor.model("writer"))
    kernel.register_root(root)
    return root


def _submit(kernel, before, claims, declared, refs=(), step=1):
    after = Artifact(f"a{step}", before.content, tuple(claims), Actor.model("writer"),
                     parent_artifact_ids=(before.artifact_id,), version=before.version + 1)
    record = TransformationRecord(
        transformation_id=f"t{step}", input_artifact_ids=(before.artifact_id,), output_artifact_id=after.artifact_id,
        transformer=after.producer, transformation_type="SUMMARY", declared_changes=tuple(declared),
        input_hashes=(before.artifact_digest,), output_hash=after.artifact_digest, evidence_refs=tuple(refs))
    return after, kernel.submit(before, after, record)


def _relabel(kernel, before, status, refs=(), step=1, **changes):
    old = before.propositions[0]
    new = replace(old, epistemic_status=status, **changes)
    declared = [DeclaredChange("p", Dimension.EPISTEMIC_STATUS, old.epistemic_status.value, status.value, "relabelled")]
    if old.derivation_method != new.derivation_method:
        declared.append(DeclaredChange("p", Dimension.EPISTEMIC_STATUS, old.derivation_method, new.derivation_method, "method"))
    return _submit(kernel, before, (new,), declared, refs, step)


def _derive(kernel, before, status, parents=("p",), refs=(), **changes):
    child = _claim(status, "child", parent_proposition_ids=parents, **changes)
    declared = [DeclaredChange("child", Dimension.LINEAGE, "absent", "present", "derived", TransitionKind.DERIVATION)]
    return _submit(kernel, before, (*before.propositions, child), declared, refs)[1]


def _codes(result):
    return {item.code for item in result.violations}


def test_the_measured_detour_is_refused_at_its_first_step():
    kernel = _kernel()
    _, result = _relabel(kernel, _root(kernel, _claim(E.UNKNOWN)), E.ESTIMATED)
    assert not result.accepted
    assert _codes(result) == {"ESTIMATE_WITHOUT_SUPPORT"}


def test_no_route_of_any_length_reaches_a_supported_status_without_support():
    """Walk every free move between statuses, so a route nobody thought of still fails here."""
    free = set()
    for old, new in permutations(EpistemicStatus, 2):
        if old in (E.FACT, E.OBSERVATION):
            continue  # already stronger than the statuses under test; arriving here is itself a failure below
        kernel = _kernel()
        if _relabel(kernel, _root(kernel, _claim(old)), new)[1].accepted:
            free.add((old, new))
    for start in UNSUPPORTED:
        reached, frontier = {start}, [start]
        while frontier:
            here = frontier.pop()
            for old, new in free:
                if old is here and new not in reached:
                    reached.add(new)
                    frontier.append(new)
        assert not reached & {*SUPPORTED, E.FACT, E.OBSERVATION}, f"{start} reaches {reached}"


@pytest.mark.parametrize("target", SUPPORTED)
@pytest.mark.parametrize("start", UNSUPPORTED)
def test_support_about_the_claim_opens_the_boundary(start, target):
    kernel = _kernel(_evidence())
    _, result = _relabel(kernel, _root(kernel, _claim(start)), target, refs=("ev",))
    assert result.accepted, _codes(result)


@pytest.mark.parametrize("evidence", [
    _evidence(kind=EvidenceKind.MODEL_CONSENSUS, provider=Actor.model("m")),
    _evidence(kind=EvidenceKind.ACTOR_REPORT),
    _evidence(subject="another-claim"),
    _evidence(active=False),
], ids=["model-consensus", "self-report", "another-subject", "inactive"])
@pytest.mark.parametrize("target", SUPPORTED)
def test_evidence_that_is_not_support_does_not_open_it(target, evidence):
    kernel = _kernel(evidence)
    _, result = _relabel(kernel, _root(kernel, _claim(E.ASSUMPTION)), target, refs=("ev",))
    assert CODE[target] in _codes(result)


@pytest.mark.parametrize("start", UNSUPPORTED)
def test_an_inference_needs_a_named_method_from_every_unsupported_status(start):
    method = "simulator" if start is E.SIMULATED else None
    kernel = _kernel(_evidence())
    _, result = _relabel(kernel, _root(kernel, _claim(start, derivation_method=method)), E.INFERENCE,
                         refs=("ev",), derivation_method=None)
    assert "INFERENCE_WITHOUT_METHOD" in _codes(result)


@pytest.mark.parametrize("old,new", [
    (E.ESTIMATED, E.INFERENCE), (E.INFERENCE, E.ESTIMATED),
    (E.FACT, E.INFERENCE), (E.OBSERVATION, E.ESTIMATED),
    (E.INFERENCE, E.UNKNOWN), (E.ESTIMATED, E.ASSUMPTION),
])
def test_moving_sideways_or_claiming_less_stays_free(old, new):
    kernel = _kernel(_evidence())
    cited = ("ev",) if old is E.FACT else ()  # a root FACT must cite evidence to be admitted at all
    assert _relabel(kernel, _root(kernel, _claim(old, evidence_refs=cited)), new)[1].accepted


@pytest.mark.parametrize("target", SUPPORTED)
def test_a_new_claim_cannot_carry_an_unsupported_parent_across(target):
    """The same detour through a derived claim instead of a relabelled one."""
    kernel = _kernel()
    result = _derive(kernel, _root(kernel, _claim(E.UNKNOWN)), target)
    assert _codes(result) == {CODE[target]}


@pytest.mark.parametrize("target", SUPPORTED)
def test_a_new_claim_is_fine_with_support_or_with_a_supported_parent(target):
    kernel = _kernel(_evidence())
    assert _derive(kernel, _root(kernel, _claim(E.UNKNOWN)), target, refs=("ev",)).accepted
    kernel = _kernel()
    root = _root(kernel, _claim(E.UNKNOWN), _claim(E.INFERENCE, "q"))
    assert _derive(kernel, root, target, parents=("p", "q")).accepted
