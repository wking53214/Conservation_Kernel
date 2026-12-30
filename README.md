# Conservation_Kernel

Independently testable **hostile baseline** for transformation conservation. It checks whether a transformation of an artifact preserved protected epistemic and provenance distinctions.

Version 0.3.0, not yet tagged (`CHANGELOG.md` lists it under Unreleased). Stdlib only. Python 3.11 or later. Consumers install it by commit, not by tag.

Status: experiment, hostile baseline. Last checked 2026-12-09 at commit `460b643` (reviewed 2026-11-15 at `cc42d3f`, 8 commits earlier). License: Apache-2.0.

Contents: [Role Within ≡TACK](#role-within-tack), [1. Position in the spine](#1-position-in-the-spine), [2. How it works](#2-how-it-works), [3. Non-goals and known gaps](#3-non-goals-and-known-gaps), [4. Which doors write](#4-which-doors-write-and-what-protects-each), [5. Status and tests](#5-status-and-tests), [6. Interface](#6-interface), [7. Optional CNS connection](#7-optional-cns-connection), [Docs index](#docs-index).

## Role Within ≡TACK

- **What it is.** A stdlib-only library that checks whether a transformation preserved protected epistemic and provenance distinctions. A verifier recomputes the observed changes and returns PASS, PASS_WITH_DECLARED_TRANSFORMATION, REJECT or UNVERIFIABLE.
- **What it owns.** Evaluation of a transformation, an in-memory append-only ledger, and the lifecycle checks on registered authorizations, delegations and revocations.
- **What it contributes.** The third stage of the evidence spine: it judges a root artifact before it becomes ancestry.
- **What it does not own.** Truth, policy permission, issuing authorizations, executing anything, durable custody, key custody, or preventing a caller that skips it. Evaluation here is not enforcement: a downstream system that never calls `submit` is not stopped.
- **Depends on.** Python standard library only. CNS is optional (section 7).
- **Depended on by.** Pinned by commit, checked 2026-12-10 on each repo's main: sentinel_os, observe-perceive, GEMS and Spine (pins in section 3). All four pins are later than the guard changes of 2026-10-29 and 2026-10-30 (root and evidence guards required). CNS's `chains` workflow also runs this repo's `main`, unpinned (next item). A caller can still skip the kernel's check; section 3 names how sentinel_os does.
- **Verified versus declared.** The five-repo chain below is a design order. A CNS script measured the link end to end on 2026-11-08 at older commits. CNS's scheduled `chains` workflow now runs that script, `chains/evidence_spine.py`, against this repo's `main` with no pinned commit: run 48386342936 on 2026-12-09 checked out `460b643` and passed (VERIFIED from the job log). Re-run 2026-11-16 at each repo's main (CNS `c84ef8c`, which is v4.1.0 and not the v4.0.0 pin; HERALD `75c17ef`; TIE `9d3ad38`; this repo `cc42d3f`; Governance_Gateway `5dead3c`; CCC `2379de8`): 56 checks passed, none failed, three gaps recorded by the script (EXECUTED). That run needed UAI-2 (`cns_interop`) on the path as well; with only the five repos the script stops at an import error (EXECUTED). Treat links other than the ones your own run shows as declared.
- **Governance and control design.** Authority stays outside the kernel: registries, guards and the clock are supplied by the deployer, and the kernel's verdict is evidence for a gate, not a grant.

## 1. Position in the spine

The kernel is the third of five repositories in the evidence spine. One document passes through them in order:

```text
HERALD ──signed export──> TIE ──evidence──> Conservation_Kernel ──root──> Governance_Gateway ──> CCC
 extracts claims          records the          judges a root artifact      judges the             judges the
                          export, refuses      before it becomes           admission door         ingest attempt
                          a changed export     ancestry (this repo)
```

- **HERALD** reads the document and extracts claims. It judges the document and each claim.
- **TIE** records HERALD's signed export as evidence and refuses a changed export.
- **Conservation_Kernel** (this repo) judges a root artifact built from that evidence before it becomes ancestry.
- **Governance_Gateway** judges the artifact at its admission door.
- **CCC** judges the attempt to ingest into its store.

The arrows are a design order, not shipped wiring. None of the five repositories ships the step from TIE evidence to a kernel root, or the step from a kernel root to a Gateway artifact. The CNS script `chains/evidence_spine.py` writes both steps itself and says so in its own header (INSPECTED 2026-11-16). The three middle hand-offs are also shipped as library functions in the Spine repository (`spine.evidence`, `spine.door`, `spine.ccc`). Spine passes its own 41 tests at its pinned versions and has no running service (EXECUTED 2026-11-19 at Spine `7717f12`); it pins this repo at `32e6a19`, 11 commits behind main `0fe2c6e` (checked 2026-12-10).

Wider pipeline (described by sentinel_os; an order, not an import chain): the kernel sits after the policy decision and before trusted downstream use or execution (`Admission → Observe/Keys → Locks → PERCEIVE → Decision → Conservation → Execution → Custody`).

The kernel asks one question: *did this transformation preserve protected epistemic and provenance distinctions, or did it silently change one of them?* It does not ask whether a claim is true, whether a request is permitted, or whether a human authorized it. It checks registered authorization events. It does not issue them.

Cross-repo wiring was checked against cloned source on 2026-11-08. The CNS spine script ran end to end on that date, with 56 checks passing, no failures, and the three gaps the script records as stated facts. The run used each repo's current default branch, not the pins CI uses, so it shows the stack works together at those heads, not that the pinned stack does. Commits: CNS `fa40197`, HERALD `392dfd0`, TIE `3c93ef9`, Governance_Gateway `6342d7a`, CCC `8923a18`, Conservation_Kernel `c4719bc`. To reproduce, clone those five repos, put each one's package directory on `PYTHONPATH`, and run `python chains/evidence_spine.py` from the CNS checkout. Still not checked: GEMS's 20/20 experiment (it does not run against current main), sentinel_os's gateway strictness, and downstream suites.

## Where this fits

The kernel is shared infrastructure inside ≡TACK, the whole library of repos (it is not STACK-kernel, which is one separate repo). Other repos depend on it by pinned commit: observe-perceive, sentinel_os, GEMS and Spine. CNS's `chains` workflow runs it unpinned. CNS, the cross-cutting layer, connects to it through an optional two-way link (section 7). In this README, "spine" means the five-repo evidence chain above.

## 2. How it works

The kernel compares an immutable **input artifact** and a **declared transformation** against **observed effects it recomputes itself**, using **external registries** as the trust boundary.

```text
INPUT ARTIFACT + DECLARED CHANGE + OBSERVED EFFECTS + EVIDENCE/AUTH REGISTRY
        → ConservationKernel.submit
        → PASS | PASS_WITH_DECLARED_TRANSFORMATION | REJECT | UNVERIFIABLE
```

- **Proposition and Artifact.** Each proposition carries explicit epistemic, authority and origin state. Artifacts hash to SHA-256 over canonical JSON. Sets and non-finite floats are forbidden.
- **IndependentVerifier.** Recomputes observed changes and never trusts the declaration text. An undeclared shift in a protected dimension is a REJECT.
- **EvidenceRegistry.** The external witness. Changing a proposition's source references is refused (`SOURCE_SUBSTITUTION_UNVERIFIED`), and a registered source observation does not approve the change. A proposition must have registered source observations before it can become canonical.
- **AuthorizationEvent.** Checked, not issued. Authorizations can carry a validity window, be ended by a revocation from that moment forward, or be delegated within listed subjects and change kinds (re-delegation only narrower, at most 3 links). All of this is judged against the kernel's clock.
- **Proposition conditions.** Dropping or rewording a condition, or deriving a proposition that leaves out a parent's condition, needs a human `SCOPE_WIDENING` authorization. A summary must not turn a conditional claim into an absolute one.
- **ConservationLedger.** Append-only by API, in memory. SHA-256 detects inconsistency on recompute. It is not a tamper-proof durable store.
- **ConservationKernel façade.** `register_root` → `submit` → `reconstruct`. From 0.3.0 a snapshot can be signed when a signer is passed to `save` (`signing.py` ships one, `HmacSigner`, HMAC-SHA256); without one, `save` writes it unsigned.
- **Hostile corpus.** `tests/test_attack_NN_*.py` covers cross-subject authorization, recursive self-verification, provenance forgery, evidence-subject binding, human-origin reclassification, evidence deactivation, and evidence addition binding. Attack #13 (historical-content mutation) is a deferred design decision.

Natural-language equivalence is **unverifiable** when content changes. `PASS_WITH_DECLARED_TRANSFORMATION` means envelope invariants survived. It does not mean a summary kept every nuance.

Core guarantees:

- Undeclared protected-dimension shifts REJECT (fail-closed).
- The verifier does not believe the `DeclaredChange` text.
- Actor self-report is not evidence. Actor kind is tracked, and judgment uses registries.
- A human-authored container does not make embedded machine material HUMAN_ORIGINATED.
- Signed snapshots with an unsigned or wrong-key file fail when a signer is configured.

## 3. Non-goals and known gaps

Does **not**:

- judge truth, usefulness, or policy permission;
- issue authorizations (it enforces the lifecycle of what is registered, not who should hold a grant);
- execute anything;
- provide KMS/HSM, non-repudiation, or a grant protocol. Snapshot signatures show authenticity under a deployed key only, and the shipped signer, `HmacSigner`, is symmetric, so anyone holding the key, a verifier included, can produce a valid signature;
- crypto-shred (canonical fields are hashed in the clear);
- replace Gateway admission, PERCEIVE gates, or sentinel_os Postgres custody.

Known gaps:

| Gap | Detail |
|---|---|
| In-memory ledger | Durable custody lives in sentinel_os or observe-perceive JSONL, not in this package. |
| Trust boundary | Registry independence is a **deployment** property. Nothing stops a caller from adding HUMAN_AUTHORIZED events. |
| Clock | Windows and revocations are only as good as the clock given to the kernel. A stale registry snapshot still honours a revoked grant. |
| NL equivalence | Explicitly unverified. |
| Vocabulary drift | The Gateway's epistemic enum differs from this one. Adapters must map. |
| Consumer pins | Checked 2026-12-10 against this repo's main `0fe2c6e`: sentinel_os pins `cc42d3f` (25 commits behind) in `sentinel_os/requirements.txt` (not in its top-level files); observe-perceive pins `22764a4` (9 behind) in `pyproject.toml` and `requirements-demo.txt`; GEMS pins `cc42d3f` (25 behind) in `pyproject.toml` and its CI; Spine pins `32e6a19` (11 behind) in `pyproject.toml`. CNS's `chains` workflow checks out `main` unpinned, so a change to the default branch reaches it without any pin moving. Do not move the default branch without re-running those suites. |
| Caller bypasses | This repo cannot make a caller run its check. In sentinel_os (main `f7e81e9`, checked 2026-12-10): `sentinel_os/governance/ledger_postgres.py` writes a governance decision that arrives without its episode, with no conservation check, when `ICEBERG_LEDGER_CONSERVATION_DEV_OVERRIDE` is set (it warns on stderr; the check reads only that variable); and `sentinel_os/conservation/boundary.py` builds the kernel with `allow_unguarded_roots=True` when it is given no observed events. |
| Scale | Single-process verifier. No Raft, no multi-region. |

## 4. Which doors write, and what protects each

| Door | Protection |
|---|---|
| `register_root`, `ledger.add_initial` | A root guard must answer exactly `True`. On a ledger the kernel owns, the kernel's `admit_root` also runs. A kernel refuses to be built without a root guard unless `allow_unguarded_roots=True`. |
| `ledger.commit` | Takes only a result the verifier produced for this record and output (its proof). A hand-written or edited result is refused. The proof is an HMAC under a random key held by this process only (`result.py`): it guards misuse of the public API, not code in the same process, and it does not survive a snapshot. |
| `ConservationKernel.submit` | The verifier decides. Any caller may submit. An input sharing an id with a ledger artifact must be that artifact. |
| `registry.add_authorization`, `add_delegation`, `revoke` | `add_authorization` and `add_delegation` accept only a human in `trusted_humans`; `revoke` checks it when the deployer sets it. With `trusted_humans` unset, authorizations and delegations are refused (`InvalidEvent`) unless `allow_untrusted_humans=True` says that any actor labelled human is acceptable. An authorization with a `subject_digest` counts only for that proposition. |
| `registry.add_evidence` | With an `evidence_guard`, a record is added only if the guard answers exactly `True`. Snapshot-restored evidence goes through the guard too. A kernel refuses to be built without one unless `allow_unguarded_evidence=True`. A bare `EvidenceRegistry` takes any caller's evidence. |
| `ledger.record_rejection` | Takes only a verifier result whose proof checks, for the record and output given. |
| Times on roots and transformations | Through the kernel, set by the kernel's clock. `ConservationLedger.add_initial(artifact, admitted_at=...)` is public and records the time the caller gives. Since the Unreleased changes it refuses a time earlier than one the ledger already holds (EXECUTED 2026-11-21, one test), but a ledger that holds no times yet still accepts any time, so a caller with direct ledger access can still backdate the first root, which puts it outside later revocations. Phase 0 reported a revoked authorization honoured this way (REPORTED; not re-run here). `record_times` is private since the Unreleased changes. |
| `from_snapshot`, `load` | Digest check and re-verification. A signature is checked only if the loader passes a signer. A snapshot that holds roots is refused unless a root guard is configured or `allow_unguarded_restore=True`; the guard is not run on the restored roots, only required to exist. Since `b73782d` (2026-11-16) a deployer can pass `restore_root_check=` to have every restored root checked; it is optional and off by default (INSPECTED in `CHANGELOG.md` and `tests/test_restore_root_check.py`). The registry rules above apply on restore too. |

Evidence is the first open door to get an optional caller permission, because the verifier trusts evidence to approve strong claims. Whether `submit` should get one too is an open decision for the owner. The CNS evidence spine does pass an evidence guard (TIE's `tie_evidence_guard`, built in the spine script). Whether that guard is independently trustworthy is a deployment question this repo does not prove.

## 5. Status and tests

Measured 2026-11-08 on Python 3.13, at main `00b0031`, from the repo root. The code changed after an earlier measurement at `3aab1ae` (a version fix), so these counts are from the measurement commit:

| What | State |
|---|---|
| Version | 0.3.0 (`pyproject.toml`, `__version__`, and `ConservationKernel.version`, which snapshots record as `kernel_version`). |
| Tag and release | None. The changelog has no 0.2.0 or 0.3.0 heading. Tagging is the owner's decision. |
| Tests, no CNS | `python3 -m pytest -q`: 285 passed, 4 skipped (connector tests skip without CNS) at `00b0031`. EXECUTED again 2026-11-15 at `cc42d3f`: 294 passed, 4 skipped. EXECUTED 2026-11-19 at `8ed1636`: 329 passed, 4 skipped. EXECUTED 2026-12-09 at `460b643` (Python 3.13): 330 passed, 4 skipped. |
| Tests, with CNS | 489 passed, 0 skipped (EXECUTED 2026-12-09 at `460b643`, Python 3.13, CNS `v4.4.0`, `CONSERVATION_KERNEL_REQUIRE_CNS=1`). The CNS pin is `v5.0.0` (it was `v4.5.1` until 2026-12-30, `v4.4.0` until 2026-12-23, `v4.3.0` until 2026-12-02, and `v4.2.0` until 2026-11-29); EXECUTED 2026-11-27 against `v4.2.0` (Python 3.11, `CONSERVATION_KERNEL_REQUIRE_CNS=1`): 489 passed, 0 skipped. EXECUTED 2026-11-19 at `8ed1636` with CNS 4.0.0: 488 passed, 0 skipped. |
| CI on main | Green on `0fe2c6e` (workflow run 48410188466, 2026-12-09): four jobs on Python 3.11 and 3.12; the logs show 330 passed, 4 skipped in each `test` job and 489 passed in each `cns` job. Earlier green on `460b643` (run 46951754929) and `a03f237` (2026-11-10). `test` runs the suite, the experiment and ruff with only the dev extra installed, so connector tests skip. `cns` installs the CNS extra and sets `CONSERVATION_KERNEL_REQUIRE_CNS=1`, so connector tests must run and a missing CNS fails the job. The test counts in section 5 were measured at `00b0031` and re-confirmed at `a03f237`. |

A passing suite shows the tested behaviors hold. It is not universal security. The suite must run from the repo root. `test_experiment.py` reads a relative path and fails from any other directory.

The experiment (`PYTHONPATH=src python3 experiments/run_experiment.py`) is a simulated control and treatment. It is **not** a population claim about LLMs.

## 6. Interface

This block lists the result's fields. It is a shape reference, not a runnable script. For a runnable example, use the experiment in section 5.

```python
from conservation_kernel import ConservationKernel, VerificationResult
# VerificationResult:
#   transformation_id, input_artifact_ids, output_artifact_id
#   status: PASS | PASS_WITH_DECLARED_TRANSFORMATION | REJECT | UNVERIFIABLE
#   observed_changes, violations, unverifiable_properties, checked_dimensions
#   .accepted → PASS or PASS_WITH_DECLARED_TRANSFORMATION
```

The core public API is `conservation_kernel.__all__`. `conservation_kernel.cns_connector` is a separate, optional interface, documented in section 7. Everything else is internal.

Public names in `__all__`: `ConservationKernel`, `ConservationLedger`, `IndependentVerifier`, `EvidenceRegistry`, `HmacSigner`, `Signer`; the model types `Artifact`, `Proposition`, `Actor`, `FunctionalContract`, `TemporalMetadata`, `Uncertainty`; the event types `AuthorizationEvent`, `DeclaredChange`, `DelegationEvent`, `EvidenceRecord`, `RevocationEvent`, `TransformationRecord`; the result types `VerificationResult`, `ObservedChange`, `Violation`; and the enums. The kernel constructor takes keyword arguments only: `registry`, `verifier`, `ledger`, `root_guard`, `clock`, `evidence_guard`, and the opt-outs `allow_unguarded_roots`, `allow_unguarded_evidence` and `allow_untrusted_humans`, plus `refuse_inactive_root_evidence` and `require_content_bound`.

Quickstart (EXECUTED 2026-12-09 at `460b643`, Python 3.13; run from the repo root with `PYTHONPATH=src`). It uses the packaged demo data and turns the guards off, so it shows the call order and nothing about enforcement. A deployment passes a `root_guard` and an `evidence_guard` instead (section 4).

```python
from conservation_kernel import ConservationKernel
from conservation_kernel.experiments import build_ground_truth, legitimate_transformation

artifact, registry = build_ground_truth()
kernel = ConservationKernel(registry=registry, allow_unguarded_roots=True, allow_unguarded_evidence=True)
kernel.register_root(artifact)
output, record = legitimate_transformation(artifact, 1)
result = kernel.submit(artifact, output, record)
print(result.status, result.accepted)   # PASS_WITH_DECLARED_TRANSFORMATION True
```

## 7. Optional CNS connection

The kernel stands alone. Nothing in `kernel.py`, `verifier.py` or `ledger.py` imports CNS. `conservation_kernel.cns_connector` loads `cns.gate` only when it is used, and it expresses the kernel's verdicts as CNS gate results. The kernel's own behavior does not change.

```
pip install 'conservation-kernel[cns] @ git+https://github.com/wking53214/conservation_kernel@<commit>'
pip install -e '.[cns]'      # from a checkout
```

```python
from conservation_kernel.cns_connector import submit_to_cns
from cns.gate import resolve

verdict = submit_to_cns(kernel, input_artifact, output, record, subject="summary-7")
resolve([verdict])       # PASS or TERMINAL_BREACH, fail-closed
```

| Conservation Kernel | CNS |
|---|---|
| `PASS`, `PASS_WITH_DECLARED_TRANSFORMATION` | `PASS`. The reason keeps what was left unverified. |
| `REJECT` | `TERMINAL_BREACH`. The reason lists every violation code. |
| `UNVERIFIABLE` | `TERMINAL_BREACH`. The kernel never treats it as a pass. |
| Accepted, but the ledger refuses | `TERMINAL_BREACH` with the ledger's reason. |
| Root registration (`CnsRootAdmissionGate`) | `ALPHA`, judged before the root is registered. Any refusal is `TERMINAL_BREACH`. |

Limits of the connector:

- `artifact_digest` is computed at construction. Until `9dc9541` (2026-11-16) nested metadata was only shallow-frozen, so it could be changed in place under an unchanged digest. It is now frozen at every depth, and `Artifact.verify_digest()` re-checks the stored digest (EXECUTED 2026-11-19: three in-place changes to nested metadata were refused, and a later change to the caller's own dictionary did not reach the proposition).
- Until `dd3e267` (2026-11-16) a `VerificationResult` carried ids and no content digest, so `to_cns_result` could bind a result to content it was not computed from. It now needs the verifier's proof over the exact record, output and inputs, and anything else is a `TERMINAL_BREACH` (INSPECTED in `cns_connector.py`; the connector's tests for this pass). A hand-built or snapshot-restored result is no longer a `PASS` through `to_cns_result`. `CnsGate`, `verify_to_cns` and `submit_to_cns` run the verifier themselves, as before.
- A consumer with a stricter policy must read the reason. `sentinel_os`'s `ConservationGateway` is stricter than this connector. The connector does not split rejections or refuse unverifiable properties beyond the kernel's own `.accepted`.
- A `DeclaredChange` with NaN or infinity is never turned into a `PASS`. The kernel rejects it, or the ledger refuses to commit its result.
- `cns_chain(...).complete()` is `False` by design. The two gates judge different candidates, so run `CnsRootAdmissionGate` on its own, on a root artifact.

CI covers CNS in two jobs. The `test` job installs only `.[dev]`, so the connector tests skip there. The `cns` job installs the extra and requires CNS, so those tests run and cannot skip silently. To run them locally, install the extra first.

## Docs index

The `docs/` folder holds: `MODEL.md` (the artifact and proposition model), `INVARIANTS.md`, `THREAT_MODEL.md`, `LIMITATIONS.md`, `GATEWAY.md` (the transport and gateway boundary), `EXPERIMENT.md` (the first experiment), `HOSTILE_REVIEW.md`, `REPORT.md` (the hostile implementation report) and `ARCHITECTURE_ASSESSMENT.md`. The versioned change list is `CHANGELOG.md`.

Maintainer: William N. King.
