# Limitations

The first implementation is a structural verifier, not a truth engine.

Natural-language equivalence remains unverified whenever content changes.
The `PASS_WITH_DECLARED_TRANSFORMATION` result means the envelope invariants
survived; it does not mean a summary preserved every semantic nuance.

A new claim needs no support of its own when one parent already claims some. The
kernel does not judge whether that parent is relevant, so naming an unrelated
supported claim as a second parent satisfies the rule.

The in-memory ledger is append-only by API but is not a tamper-proof durable
ledger. SHA-256 catches accidental or inconsistent changes when records are
recomputed; it does not authenticate an actor or prevent a privileged process
from rewriting storage.

The registry is an explicit trust boundary in the experiment. If a deployment
lets the transformer write human authorization events, the result is not an
independent authorization protocol. The next phase would need separate
custody, signed events, or a gateway with a defined threat model.

Authorization windows, revocation and delegation are judged
against the clock the deployment hands the kernel, and against the registry
the kernel is given. A wrong clock, or a registry copy that has not received a
revocation, gives a wrong answer. Revocation takes effect from when the kernel
records it, never earlier, so it cannot unmake a decision already accepted.
A delegated authorization is judged when it is used; when it was issued is
the issuer's own claim and is not relied on.

One path sits outside these guarantees because it is the deployer's own. A root or
transformation written straight to the ledger (not through the kernel) carries
no time until the kernel first re-verifies it, so a revocation recorded before
that reload reaches it. `ConservationLedger.add_initial(..., admitted_at=...)` is
also public and takes the caller's time. It now refuses a time earlier than one the
ledger already holds (EXECUTED 2026-11-21), but a ledger with no times yet still
takes any time, so a caller with direct ledger access can backdate the first root
past a revocation; a deployer must not hand out ledger access (Phase 0 reported
the original form as demonstrated; not re-run on 2026-11-15).

The verifier is conservative. Any change to a proposition's source references
is refused, because the kernel has no independent source-identity protocol, and
a registered source observation does not override that refusal. Removing source
references entirely is refused as well. Registered source observations are
required before a proposition can be made canonical. The verifier also does not
infer that a human-authored container makes embedded machine material
human-originated.

The control/treatment run is deterministic and uses simulated transformers.
It demonstrates the mechanics of measurement, not a population-level claim
about actual LLMs or heterogeneous production systems.
