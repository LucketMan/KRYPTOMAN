"""KRYPTOMAN AI — DECISIONS 4.1.5 ALIGNED FIVE-FAMILY MTF ENGINE

Preliminary technical decision component for the MAIN.PY aggregator.

Scope and safety
----------------
* Deterministic Python-only technical scoring; no LLM or external AI.
* This module does not place, modify, or close orders.
* ``approved`` means only that this component's local technical threshold
  passed. It is NOT a final trade approval.
* Order-book, derivatives, news, on-chain, whale and social inputs are
  reported as received/not received but are deliberately not scored here.
  MAIN.PY must aggregate those independent component reports.
* ``confidence`` is retained for API compatibility. It represents
  directional dominance (winning score / total directional score), NOT the
  probability that a trade will be profitable.

Public API retained from DECISIONS_2_0.py and DECISIONS 2.1:
    DecisionResult
    analyze_decision(...)
    DecisionResult.to_report()

The original DecisionResult public fields remain in their original order so
existing positional construction is not silently reinterpreted.

Version 3.14 hardening (in addition to prior safeguards):
* report dictionary fields are copied by iterating the built-in dict.items
  view directly; dict.copy is never used on untrusted dict subclasses because
  it may invoke overridden keys()/__getitem__ methods;
* report copies retain only exact built-in string keys and values.

Version 3.13 hardening (in addition to prior safeguards):
* a READ_ERROR in any required directional technical field (EMA20/50/200,
  RSI, MACD histogram or VWAP) fails closed: all provisional scores and votes
  are cleared and no preliminary signal can be emitted; ordinary missing
  fields remain distinguishable and retain the existing partial-data policy.

Version 3.12 hardening (in addition to prior safeguards):
* untrusted dict and MappingProxyType values are retrieved only by iterating
  built-in key/value views; no keyed lookup, hashing or attacker-controlled
  equality is used;
* score/vote validation bounds scores before scaling or integer conversion,
  preventing overflow from extreme numeric values.

Version 3.11 hardening (in addition to prior safeguards):
* instance-dictionary lookups never use hash/equality against untrusted keys;
  keys are enumerated through built-in dict storage and only exact ``str``
  keys are compared, preventing attacker-controlled ``__eq__`` execution;
* built-in dict and MappingProxyType technical values are read from their
  built-in items views, never by keyed lookup;
* score validation rejects values outside the five-family 0..10.0 range before
  scaling or integer conversion, including enormous Python integers.

Version 3.10 hardening (in addition to prior safeguards):
* report validation verifies bounded LONG/SHORT scores and directional vote counts
  for the unified five-family technical model;
* impossible scores outside the unified five-family 0.0..10.0 range are
  atomically neutralized before serialization.

Version 3.9 hardening (in addition to prior safeguards):
* optional record instance dictionaries are inspected safely; populated payloads
  are RECEIVED_NOT_SCORED, genuinely empty storage is EMPTY, and opaque values
  remain UNVERIFIABLE;
* report-state validation is atomic: inconsistent score/vote/status/direction
  combinations are fully neutralized instead of emitting mixed-state reports.

Version 3.8 hardening (in addition to prior safeguards):
* DecisionResult.to_report reads instance storage without invoking subclass attribute hooks;
* every report scalar and collection is type-checked and sanitized to JSON-safe values;
* malformed/non-finite report values are replaced with conservative defaults.

Version 3.0 hardening:
* all v2.3 precision, descriptor and Mapping fixes retained;
* malformed technical containers are explicitly rejected;
* optional-source status distinguishes absent, empty, malformed and received;
* price comparisons support an instrument-aware absolute tolerance;
* optional snapshot-age validation rejects non-positive Unix timestamps;
* tolerance is bounded relative to current instrument price;
* slotted optional-source records are classified without misreporting empty payloads;
* neutral-within-tolerance contexts are described accurately;
* slotted technical records require a recognized indicator field;
* hostile/broken length and truthiness implementations cannot abort analysis;
* optional-source scalar/text payloads are rejected as INVALID_TYPE;
* EMA ordering tolerance is separated from price-to-level tolerance;
* Mapping shape checks and reads do not create missing keys;
* optional object emptiness checks include both instance dictionaries and slots;
* uninitialized technical slots are reported as NOT_PROVIDED;
* EMA200 price context is evaluated independently of EMA alignment;
* private slot names are handled using Python name-mangling rules;
* custom opaque descriptors are detected without executing them;
* Mapping containers with uninspectable key views are rejected safely.
* optional-source emptiness bypasses hostile __len__ overrides for built-in container families; generic Mapping emptiness is checked by key iteration; arbitrary custom container protocols remain UNVERIFIABLE;
* optional-source instance dictionaries and slots are read through built-in storage descriptors, bypassing hostile __getattribute__ overrides and avoiding false EMPTY classifications;
* optional-source objects defining __getattribute__ or __getattr__ are classified UNVERIFIABLE because dynamic attribute access prevents a reliable emptiness conclusion;
* technical record fields are read without invoking custom __getattribute__, __getattr__, properties or arbitrary descriptors; dynamic access hooks cause READ_ERROR rather than allowing synthesized indicator values to vote.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional
from collections.abc import Mapping
import math
import time
import types


SCHEMA_VERSION = "4.1.5-UNIFIED-FIVE-FAMILY-MICROSTRUCTURE"
MAX_PRICE_TOLERANCE_RATIO = 0.01  # Hard safety ceiling: 1% of current instrument price.
MAX_EMA_COMPARISON_TOLERANCE_RATIO = 0.0001  # 1 bp; only for EMA-to-EMA ordering.
COMPONENT_NAME = "DECISIONS"


@dataclass
class DecisionResult:
    """Detached preliminary technical report.

    The first 16 fields preserve the DECISIONS_2_0 public field order.
    New fields are appended to preserve positional compatibility.
    """

    # Original public fields — do not reorder.
    direction: str = "NEUTRAL"
    confidence: float = 0.0
    approved: bool = False
    score_long: float = 0.0
    score_short: float = 0.0
    evidence: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    missing_data: list[str] = field(default_factory=list)
    component: str = COMPONENT_NAME
    schema_version: str = SCHEMA_VERSION
    status: str = "NOT_EVALUATED"
    decision_scope: str = "PRELIMINARY_TECHNICAL_ONLY"
    final_decision: bool = False
    directional_votes: int = 0
    required_votes: int = 4
    source_status: dict[str, str] = field(default_factory=dict)

    # Additive fields introduced in v2.1 and retained in v2.2.
    directional_dominance: float = 0.0
    confidence_type: str = "DIRECTIONAL_DOMINANCE_NOT_PROBABILITY"
    invalid_data: list[str] = field(default_factory=list)
    data_status: dict[str, str] = field(default_factory=dict)
    ema_price_context: str = "NOT_EVALUATED"
    analysis_scope: str = "SINGLE_INPUT_TECHNICAL_SNAPSHOT"
    family_directions: dict[str, str] = field(default_factory=dict)
    participation_diagnostics: dict[str, Any] = field(default_factory=dict)

    def to_report(self) -> dict[str, Any]:
        """Return a detached, JSON-safe report without invoking instance hooks.

        Read the actual instance storage through the trusted built-in storage
        descriptor. This deliberately avoids ``self.field`` so subclasses
        cannot synthesize values or raise from ``__getattribute__``. Malformed
        or missing fields are replaced with conservative JSON-safe defaults.
        """
        storage = _safe_instance_dict(self)
        if type(storage) is not dict:
            storage = {}

        def raw(name: str, default: Any) -> Any:
            value = _safe_dict_get_exact_str(storage, name, _MISSING)
            return default if value is _MISSING else value

        def text_field(name: str, default: str) -> str:
            value = raw(name, default)
            return value if type(value) is str else default

        def bool_field(name: str, default: bool) -> bool:
            value = raw(name, default)
            return value if type(value) is bool else default

        def int_field(name: str, default: int) -> int:
            value = raw(name, default)
            return value if type(value) is int else default

        invalid_numeric_fields: set[str] = set()

        def number_field(name: str, default: float) -> float:
            value = raw(name, default)
            if type(value) not in (int, float):
                invalid_numeric_fields.add(name)
                return default
            try:
                converted = float(value)
                if not math.isfinite(converted):
                    invalid_numeric_fields.add(name)
                    return default
                return converted
            except (TypeError, ValueError, OverflowError):
                invalid_numeric_fields.add(name)
                return default

        def list_field(name: str) -> list[str]:
            return _safe_list_copy(raw(name, []))

        def dict_field(name: str) -> dict[str, str]:
            return _safe_dict_copy(raw(name, {}))

        direction = text_field("direction", "NEUTRAL")
        if direction not in ("LONG", "SHORT", "NEUTRAL"):
            direction = "NEUTRAL"

        # Validate the report as a coherent state, not merely a collection of
        # individually well-typed fields. A serialized report must never claim
        # approval while carrying a neutral direction, a non-signal status,
        # insufficient votes, contradictory scores, or invalid dominance.
        confidence = number_field("confidence", 0.0)
        dominance = number_field("directional_dominance", 0.0)
        score_long = number_field("score_long", 0.0)
        score_short = number_field("score_short", 0.0)
        votes = int_field("directional_votes", 0)
        required = int_field("required_votes", 4)
        status = text_field("status", "NOT_EVALUATED")
        approved = bool_field("approved", False)

        allowed_statuses = {
            "NOT_EVALUATED", "EVALUATING", "INVALID_INPUT",
            "INVALID_CONFIGURATION", "STALE_DATA", "INSUFFICIENT_DATA",
            "INSUFFICIENT_EVIDENCE", "BALANCED", "BELOW_THRESHOLD",
            "PRELIMINARY_SIGNAL", "STRUCTURE_NOT_CONFIRMED", "INVALID_REPORT_STATE",
        }
        numeric_state_valid = (
            not invalid_numeric_fields
            and 0.0 <= confidence <= 1.0
            and 0.0 <= dominance <= 1.0
            and score_long >= 0.0
            and score_short >= 0.0
            and math.isfinite(score_long + score_short)
            and 0 <= votes <= 5
            and 1 <= required <= 5
            and status in allowed_statuses
        )
        total_score = score_long + score_short
        expected_dominance = (
            max(score_long, score_short) / total_score
            if total_score > 0.0 else 0.0
        )
        dominance_consistent = (
            math.isclose(dominance, expected_dominance, rel_tol=1e-9, abs_tol=1e-12)
            and math.isclose(confidence, expected_dominance, rel_tol=1e-9, abs_tol=1e-12)
        )
        score_vote_consistent = _valid_directional_score_vote_state(
            score_long, score_short, votes
        )
        winning_direction_consistent = (
            (direction == "LONG" and score_long > score_short)
            or (direction == "SHORT" and score_short > score_long)
        )
        signal_state_valid = (
            approved is True
            and status == "PRELIMINARY_SIGNAL"
            and direction in ("LONG", "SHORT")
            and winning_direction_consistent
            and votes >= required
            and total_score > 0.0
        )
        neutral_state_valid = approved is False and direction == "NEUTRAL"
        status_state_valid = (
            (status == "PRELIMINARY_SIGNAL" and signal_state_valid)
            or (status == "BALANCED" and neutral_state_valid
                and total_score > 0.0 and score_long == score_short
                and votes >= required)
            or (status == "BELOW_THRESHOLD" and neutral_state_valid
                and total_score > 0.0 and score_long != score_short
                and votes >= required)
            or (status == "INSUFFICIENT_EVIDENCE" and neutral_state_valid
                and (total_score == 0.0 or votes < required))
            or (status == "STRUCTURE_NOT_CONFIRMED" and neutral_state_valid
                and total_score > 0.0 and votes >= required)
            or (status in {
                "NOT_EVALUATED", "EVALUATING", "INVALID_INPUT",
                "INVALID_CONFIGURATION", "STALE_DATA", "INSUFFICIENT_DATA",
                "INVALID_REPORT_STATE",
            } and neutral_state_valid and total_score == 0.0 and votes == 0)
        )
        report_state_valid = (
            numeric_state_valid
            and dominance_consistent
            and score_vote_consistent
            and status_state_valid
        )

        if not report_state_valid:
            # Atomic fail-closed normalization: never preserve scores or vote
            # counts from a report whose state machine is contradictory.
            direction = "NEUTRAL"
            approved = False
            status = "INVALID_REPORT_STATE"
            confidence = 0.0
            dominance = 0.0
            score_long = 0.0
            score_short = 0.0
            votes = 0
            if not (1 <= required <= 5):
                required = 3

        return {
            "component": text_field("component", COMPONENT_NAME),
            "schema_version": text_field("schema_version", SCHEMA_VERSION),
            "status": status,
            "decision_scope": text_field("decision_scope", "PRELIMINARY_TECHNICAL_ONLY"),
            "final_decision": False,
            "direction": direction,
            "confidence": confidence,
            "confidence_type": text_field("confidence_type", "DIRECTIONAL_DOMINANCE_NOT_PROBABILITY"),
            "directional_dominance": dominance,
            "approved": approved,
            "score_long": score_long,
            "score_short": score_short,
            "directional_votes": votes,
            "required_votes": required,
            "evidence": list_field("evidence"),
            "warnings": list_field("warnings"),
            "missing_data": list_field("missing_data"),
            "invalid_data": list_field("invalid_data"),
            "data_status": dict_field("data_status"),
            "source_status": dict_field("source_status"),
            "ema_price_context": text_field("ema_price_context", "NOT_EVALUATED"),
            "analysis_scope": text_field("analysis_scope", "SINGLE_INPUT_TECHNICAL_SNAPSHOT"),
            "family_directions": dict_field("family_directions"),
            "participation_diagnostics": dict_field("participation_diagnostics"),
        }


_MISSING = object()
_READ_ERROR = object()


def _safe_dict_get_exact_str(mapping: Any, wanted: str, default: Any = _MISSING) -> Any:
    """Find an exact string key without hashing or comparing untrusted keys.

    A normal ``mapping[wanted]``, ``wanted in mapping`` or ``dict.get`` can
    invoke an attacker-controlled key's ``__eq__`` when its hash collides with
    ``wanted``. Iterating the built-in dict items view does not hash keys or
    compare them. We first require the stored key itself to be an exact str,
    then compare two exact built-in strings and return the associated value.
    This accepts dict subclasses while bypassing their overridden methods.
    """
    if type(wanted) is not str or not issubclass(type(mapping), dict):
        return default
    try:
        for key, value in dict.items(mapping):
            if type(key) is str and key == wanted:
                return value
    except Exception:
        return default
    return default


def _safe_mapping_get_exact_str(mapping: Any, wanted: str) -> Any:
    """Read a built-in mapping value without hashing or comparing unsafe keys.

    Returns _MISSING when no exact-string key exists and _READ_ERROR when the
    mapping cannot be inspected. Iterating the built-in items view does not
    perform key lookup; only exact built-in strings are compared.
    """
    if type(wanted) is not str:
        return _READ_ERROR
    try:
        if issubclass(type(mapping), dict):
            pairs = dict.items(mapping)
        elif type(mapping) is types.MappingProxyType:
            pairs = types.MappingProxyType.items(mapping)
        else:
            return _READ_ERROR
        for key, value in pairs:
            if type(key) is str and key == wanted:
                return value
        return _MISSING
    except Exception:
        return _READ_ERROR


def _valid_directional_score_vote_state(
    score_long: float, score_short: float, votes: int
) -> bool:
    """Validate the bounded five-family evidence score.

    Individual family scores are capped before aggregation. This validator
    deliberately checks realizable bounds and vote/score coherence without
    hard-coding the old four-indicator score lattice.
    """
    if type(votes) is not int or not 0 <= votes <= 5:
        return False
    if type(score_long) not in (int, float) or type(score_short) not in (int, float):
        return False
    if not (0 <= score_long <= 10.0 and 0 <= score_short <= 10.0):
        return False
    try:
        a, b = float(score_long), float(score_short)
    except (TypeError, ValueError, OverflowError):
        return False
    if not math.isfinite(a + b):
        return False
    if votes == 0:
        return a == 0.0 and b == 0.0
    return (a > 0.0 or b > 0.0)


def _safe_type_mro(value: Any) -> Optional[tuple[type, ...]]:
    """Get a class MRO without invoking a custom metaclass __getattribute__.

    ``type(value)`` is a built-in operation. Calling ``type.__getattribute__``
    directly bypasses overrides on the metaclass of the resulting class.
    """
    try:
        cls = type(value)
        mro = type.__getattribute__(cls, "__mro__")
        return mro if type(mro) is tuple else None
    except Exception:
        return None


def _safe_class_dict(cls: type) -> Optional[dict]:
    """Get a class namespace via the built-in type descriptor only."""
    try:
        namespace = type.__getattribute__(cls, "__dict__")
        # Class namespaces are mappingproxy objects. Do not call vars(cls),
        # which would use ordinary attribute lookup on a hostile metaclass.
        if type(namespace) is not types.MappingProxyType:
            return None
        return dict(namespace)
    except Exception:
        return None


def _has_descriptor_get(value: Any) -> bool:
    """Detect descriptor protocol without normal metaclass attribute lookup."""
    mro = _safe_type_mro(value)
    if mro is None:
        return True
    for cls in mro:
        namespace = _safe_class_dict(cls)
        if namespace is None:
            return True
        if "__get__" in namespace:
            return True
    return False


def _safe_list_copy(value: Any) -> list[str]:
    """Copy list storage without calling subclass iteration or conversion."""
    if not issubclass(type(value), list):
        return []
    try:
        raw = list.copy(value)
        iterator = list.__iter__(raw)
        return [item for item in iterator if type(item) is str]
    except Exception:
        return []


def _safe_dict_copy(value: Any) -> dict[str, Any]:
    """Copy bounded JSON-safe diagnostic pairs from built-in dict storage.

    Do not call ``dict.copy(value)`` here. Although it is a built-in
    descriptor, CPython's dict-copy path for a dict subclass may consult the
    subclass' ``keys`` and ``__getitem__`` methods. Iterating ``dict.items``
    directly reads the underlying key/value pairs without invoking those
    overrides, hashing keys, or comparing attacker-controlled key objects.
    Preserve only exact built-in scalar values and lists of exact strings;
    this keeps boolean availability flags and invalid-field diagnostics while
    excluding custom objects and executable container protocols.
    """
    if not issubclass(type(value), dict):
        return {}
    try:
        output: dict[str, Any] = {}
        for key, item in dict.items(value):
            if type(key) is not str:
                continue
            if type(item) in (str, bool, int) or item is None:
                output[key] = item
            elif type(item) is float and math.isfinite(item):
                output[key] = item
            elif type(item) is list and all(type(entry) is str for entry in item):
                output[key] = list(item)
        return output
    except Exception:
        return {}


def _is_safe_mapping(value: Any) -> bool:
    """Return whether a mapping can be read without invoking user protocols.

    Built-in dict subclasses are accessed through dict's base descriptors,
    bypassing overridden keys/__getitem__. MappingProxyType is also supported.
    Arbitrary collections.abc.Mapping implementations are intentionally not
    trusted: their keys(), iteration, equality or item access may execute code.
    """
    return issubclass(type(value), dict) or type(value) is types.MappingProxyType


def _mapping_has_key_without_read(value: Mapping, wanted: str) -> Optional[bool]:
    """Inspect only exact string keys using trusted built-in mapping storage."""
    if not _is_safe_mapping(value) or type(wanted) is not str:
        return None
    try:
        keys = dict.keys(value) if issubclass(type(value), dict) else types.MappingProxyType.keys(value)
        for key in keys:
            # Never invoke a user-defined __eq__ on an arbitrary key.
            if type(key) is str and key == wanted:
                return True
        return False
    except Exception:
        return None


def _is_structured_record(value: Any) -> bool:
    """Return True only when a technical input exposes a recognized indicator.

    Mapping keys are inspected without fetching values, so validation cannot
    mutate defaultdict-like inputs. Unknown/broken Mapping key views are
    retained as candidate records and diagnosed by the normal reader.
    """
    known_indicators = (
        "ema20", "ema50", "ema200", "rsi",
        "macd_histogram", "vwap", "adx",
    )

    if value is None or _is_instance_of(
        value, (str, bytes, bytearray, bool, int, float, complex,
                list, tuple, set, frozenset)
    ):
        return False

    if _is_safe_mapping(value):
        for name in known_indicators:
            present = _mapping_has_key_without_read(value, name)
            if present is True:
                return True
            if present is None:
                # A Mapping whose key view cannot be inspected does not meet
                # the input contract. Reject it instead of labelling it a
                # valid technical container and producing misleading
                # per-indicator READ_ERROR statuses.
                return False
        return False

    instance_values = _safe_instance_dict(value)
    if isinstance(instance_values, dict):
        for name in known_indicators:
            if _safe_dict_get_exact_str(instance_values, name, _MISSING) is not _MISSING:
                return True

    mro = _safe_type_mro(value)
    if mro is None:
        return False
    for cls in mro:
        class_dict = _safe_class_dict(cls)
        if class_dict is None:
            return False
        # Plain class constants and declared slots can identify a record;
        # properties/descriptors are recognized as structure but later rejected
        # by _get without executing them.
        if any(name in class_dict for name in known_indicators):
            return True
        slots = class_dict.get("__slots__", ())
        if type(slots) is str:
            slots = (slots,)
        elif type(slots) is tuple:
            if any(type(slot) is not str for slot in slots):
                return False
        else:
            # Never iterate arbitrary slot containers: a mutated __slots__
            # value can execute user code during classification.
            return False
        if any(slot in known_indicators for slot in slots):
            return True
    return False



def _is_instance_of(value: Any, classes: tuple[type, ...]) -> bool:
    """Check runtime type without consulting value.__class__/__getattribute__."""
    try:
        return issubclass(type(value), classes)
    except Exception:
        return False

def _safe_is_empty(value: Any) -> Optional[bool]:
    """Determine emptiness without trusting overridable ``__len__``.

    For built-in container families, call the base-type implementation
    directly. This bypasses a subclass' misleading ``__len__`` override.
    For non-dict Mapping implementations, inspect the key iterator instead
    of calling ``len``. If the mapping cannot expose an iterable key view,
    return None (UNVERIFIABLE at the public status boundary).

    This checks the container protocol, not the semantic validity of its
    contents. Arbitrary user-defined Mapping implementations can still lie
    about their iterator; no side-effect-free inspection can prove their
    hidden internal state.
    """
    try:
        if _is_instance_of(value, (dict,)):
            return dict.__len__(value) == 0
        if _is_instance_of(value, (list,)):
            return list.__len__(value) == 0
        if _is_instance_of(value, (tuple,)):
            return tuple.__len__(value) == 0
        if _is_instance_of(value, (set,)):
            return set.__len__(value) == 0
        if _is_instance_of(value, (frozenset,)):
            return frozenset.__len__(value) == 0
        if _is_instance_of(value, (bytearray,)):
            return bytearray.__len__(value) == 0
        if _is_instance_of(value, (bytes,)):
            return bytes.__len__(value) == 0
        if _is_instance_of(value, (str,)):
            return str.__len__(value) == 0
        if _is_safe_mapping(value):
            keys = dict.keys(value) if issubclass(type(value), dict) else types.MappingProxyType.keys(value)
            iterator = iter(keys)
            try:
                next(iterator)
            except StopIteration:
                return True
            return False
    except Exception:
        return None
    return None


def _safe_instance_dict(source: Any) -> Optional[dict]:
    """Read an object's real instance dictionary without its attribute hook.

    ``vars(source)`` may invoke a user-defined ``__getattribute__``. Built-in
    type and storage descriptors bypass custom metaclass and instance hooks.
    A missing/non-dict dictionary is represented by None; no user property or
    arbitrary descriptor is executed.
    """
    try:
        mro = _safe_type_mro(source)
        if mro is None:
            return None
        for cls in mro:
            class_dict = _safe_class_dict(cls)
            if class_dict is None:
                return None
            descriptor = class_dict.get("__dict__", _MISSING)
            if descriptor is _MISSING:
                continue
            if not isinstance(descriptor, types.GetSetDescriptorType):
                # A user-defined descriptor named __dict__ is opaque; do not
                # execute it merely to classify an optional report.
                return None
            values = descriptor.__get__(source, type(source))
            return values if isinstance(values, dict) else None
    except Exception:
        return None
    return None


def _safe_payload_value_state(value: Any) -> str:
    """Classify one already-retrieved record field without custom protocols.

    EMPTY means None or an empty supported built-in value/container.
    RECEIVED means a supported scalar or non-empty supported container.
    UNVERIFIABLE means inspection would require arbitrary user code.
    """
    if value is None:
        return "EMPTY"
    if type(value) in (str, bytes, bytearray, bool, int, float, complex):
        if type(value) in (str, bytes, bytearray):
            return "EMPTY" if len(value) == 0 else "RECEIVED_NOT_SCORED"
        return "RECEIVED_NOT_SCORED"
    if _is_safe_mapping(value) or _is_instance_of(
        value, (list, tuple, set, frozenset)
    ):
        is_empty = _safe_is_empty(value)
        if is_empty is None:
            return "UNVERIFIABLE"
        return "EMPTY" if is_empty else "RECEIVED_NOT_SCORED"
    return "UNVERIFIABLE"


def _optional_source_status(source: Any) -> str:
    """Classify optional payload presence without executing user access hooks.

    Built-in containers are inspected through base implementations. For
    record-like objects, the actual instance dictionary is obtained through
    ``object.__getattribute__`` and slots are read through their built-in
    member descriptors. A custom ``__getattribute__`` therefore cannot hide
    populated storage and cause a false EMPTY result. Properties and opaque
    descriptors are never executed. Unknown/custom storage remains
    UNVERIFIABLE rather than being guessed empty.
    """
    if source is None:
        return "NOT_PROVIDED"

    if _is_instance_of(source, (str, bytes, bytearray, bool, int, float, complex)):
        return "INVALID_TYPE"

    if _is_safe_mapping(source) or _is_instance_of(source, (list, tuple, set, frozenset)):
        is_empty = _safe_is_empty(source)
        if is_empty is None:
            return "UNVERIFIABLE"
        return "EMPTY" if is_empty else "RECEIVED_NOT_SCORED"

    instance_values = _safe_instance_dict(source)
    if instance_values is None:
        # Some slot-only records legitimately have no instance dictionary.
        # We distinguish that from an opaque/custom __dict__ descriptor below.
        has_instance_dict = False
    else:
        has_instance_dict = True

    instance_payload_state = "EMPTY"
    if isinstance(instance_values, dict):
        for field_value in dict.values(instance_values):
            value_state = _safe_payload_value_state(field_value)
            if value_state == "UNVERIFIABLE":
                instance_payload_state = "UNVERIFIABLE"
                break
            if value_state == "RECEIVED_NOT_SCORED":
                instance_payload_state = "RECEIVED_NOT_SCORED"

    slot_descriptors: list[tuple[str, Any]] = []
    has_declared_slots = False
    has_opaque_descriptor = False
    has_custom_container_protocol = False
    has_dynamic_attribute_access = False

    try:
        mro = _safe_type_mro(source)
        if mro is None:
            return "UNVERIFIABLE"
    except Exception:
        return "UNVERIFIABLE"

    for cls in mro:
        class_dict = _safe_class_dict(cls)
        if class_dict is None:
            return "UNVERIFIABLE"

        for member_name, member in class_dict.items():
            # Dynamic attribute hooks can synthesize or conceal payload fields.
            # Even when instance storage appears empty, we cannot safely infer
            # that the logical report object itself is empty.
            if member_name == "__getattr__":
                has_dynamic_attribute_access = True
            elif (
                member_name == "__getattribute__"
                and member is not object.__getattribute__
            ):
                has_dynamic_attribute_access = True

            if member_name in ("__len__", "__iter__", "__getitem__"):
                has_custom_container_protocol = True
            if isinstance(member, property):
                has_opaque_descriptor = True
                continue
            if isinstance(member, (types.MemberDescriptorType, types.GetSetDescriptorType)):
                # These are built-in storage descriptors. Retain slots below;
                # __dict__/__weakref__ get-set descriptors are not payload.
                continue
            if isinstance(member, (staticmethod, classmethod)) or callable(member):
                continue
            if _has_descriptor_get(member):
                has_opaque_descriptor = True

        try:
            if "__slots__" in class_dict:
                has_declared_slots = True
            slots = class_dict.get("__slots__", ())
        except Exception:
            return "UNVERIFIABLE"
        if type(slots) is str:
            slots = (slots,)
        elif type(slots) is tuple:
            if any(type(slot) is not str for slot in slots):
                return "UNVERIFIABLE"
        else:
            # Exact built-in representations only. Do not call __iter__ on a
            # caller-mutated or custom __slots__ object.
            return "UNVERIFIABLE"
        for slot in slots:
            if slot in ("__dict__", "__weakref__"):
                continue
            actual_slot = slot
            if slot.startswith("__") and not slot.endswith("__"):
                class_name = type.__getattribute__(cls, "__name__").lstrip("_")
                if class_name:
                    actual_slot = f"_{class_name}{slot}"
            descriptor = class_dict.get(actual_slot, _MISSING)
            if not isinstance(descriptor, types.MemberDescriptorType):
                # If a declared slot cannot be matched to its built-in
                # member descriptor, do not attempt normal attribute access.
                return "UNVERIFIABLE"
            if all(existing is not descriptor for _, existing in slot_descriptors):
                slot_descriptors.append((actual_slot, descriptor))

    has_payload = False
    for _slot_name, descriptor in slot_descriptors:
        try:
            # Direct built-in descriptor access bypasses source.__getattribute__.
            value = descriptor.__get__(source, type(source))
        except AttributeError:
            # An uninitialized slot contains no value.
            continue
        except Exception:
            return "UNVERIFIABLE"

        value_state = _safe_payload_value_state(value)
        if value_state == "UNVERIFIABLE":
            return "UNVERIFIABLE"
        if value_state == "RECEIVED_NOT_SCORED":
            has_payload = True

    if (
        has_opaque_descriptor
        or has_custom_container_protocol
        or has_dynamic_attribute_access
    ):
        return "UNVERIFIABLE"

    if instance_payload_state == "UNVERIFIABLE":
        return "UNVERIFIABLE"
    if instance_payload_state == "RECEIVED_NOT_SCORED" or has_payload:
        return "RECEIVED_NOT_SCORED"
    if has_instance_dict or has_declared_slots:
        return "EMPTY"
    return "UNVERIFIABLE"


def _compare_with_tolerance(a: float, b: float, tolerance: float) -> int:
    """Compare prices; return -1/0/1 using explicit and float-ULP tolerance."""
    machine_tolerance = 2.0 * max(math.ulp(a), math.ulp(b))
    effective_tolerance = max(tolerance, machine_tolerance)
    delta = a - b
    if delta > effective_tolerance:
        return 1
    if delta < -effective_tolerance:
        return -1
    return 0


def _has_dynamic_attribute_access(obj: Any) -> bool:
    """Return True when the object's class hierarchy synthesizes attribute access.

    The check inspects class dictionaries directly and never performs normal
    attribute lookup on the instance. ``object.__getattribute__`` is the only
    accepted implementation; any ``__getattr__`` hook is treated as dynamic.
    """
    try:
        mro = _safe_type_mro(obj)
        if mro is None:
            return True
        for cls in mro:
            class_dict = _safe_class_dict(cls)
            if class_dict is None:
                return True
            if "__getattr__" in class_dict:
                return True
            custom_getattribute = class_dict.get("__getattribute__", _MISSING)
            if (
                custom_getattribute is not _MISSING
                and custom_getattribute is not object.__getattribute__
            ):
                return True
    except Exception:
        # If the class layout cannot be inspected, fail closed.
        return True
    return False


def _get(obj: Any, name: str) -> Any:
    """Read a field without executing user-defined attribute access code.

    ``_MISSING`` means the field is absent/uninitialized. ``_READ_ERROR``
    means the field cannot be read under the safe record contract. Ordinary
    instance-dictionary fields and built-in ``__slots__`` member descriptors
    are supported. Dynamic hooks, properties and arbitrary descriptors are
    never executed because they could synthesize indicator values.
    """
    # Only built-in mapping storage is trusted. Arbitrary Mapping methods can
    # execute user code while checking keys or reading values.
    if _is_safe_mapping(obj):
        present = _mapping_has_key_without_read(obj, name)
        if present is False:
            return _MISSING
        if present is None:
            return _READ_ERROR
        # Do not use __getitem__, even through a built-in descriptor: keyed
        # lookup hashes the requested key and may invoke __eq__ on a colliding
        # attacker-controlled stored key. Read the value from the items view.
        return _safe_mapping_get_exact_str(obj, name)

    if _has_dynamic_attribute_access(obj):
        return _READ_ERROR

    # Read the real instance dictionary through its built-in descriptor.
    instance_values = _safe_instance_dict(obj)
    if isinstance(instance_values, dict):
        instance_value = _safe_dict_get_exact_str(instance_values, name, _MISSING)
        if instance_value is not _MISSING:
            return instance_value
        # An instance dictionary is authoritative for ordinary records. If
        # the field is absent, continue to inspect slots/class attributes.

    # Search the MRO dictionaries without getattr()/descriptor execution.
    try:
        mro = _safe_type_mro(obj)
        if mro is None:
            return _READ_ERROR
        for cls in mro:
            class_dict = _safe_class_dict(cls)
            if class_dict is None:
                return _READ_ERROR
            if name not in class_dict:
                continue
            descriptor = class_dict[name]
            if isinstance(descriptor, types.MemberDescriptorType):
                try:
                    return descriptor.__get__(obj, type(obj))
                except AttributeError:
                    return _MISSING  # uninitialized slot
                except Exception:
                    return _READ_ERROR
            if isinstance(descriptor, types.GetSetDescriptorType):
                # __dict__ and other get-set descriptors are not indicator
                # storage fields; do not invoke arbitrary get-set accessors.
                return _READ_ERROR
            # Plain class constants are safe to retrieve; descriptors are not.
            if _has_descriptor_get(descriptor):
                return _READ_ERROR
            return descriptor
    except Exception:
        return _READ_ERROR

    return _MISSING


def _number(value: Any) -> Optional[float]:
    """Convert finite built-in numeric representations without user hooks.

    Exact int/float/str types are accepted. Subclasses and arbitrary numeric
    objects are rejected because float(value) could invoke attacker-controlled
    __float__, __index__ or conversion methods. bool is always rejected.
    Numeric strings remain supported for compatibility.
    """
    if type(value) not in (int, float, str):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _append_unique(items: list[str], value: str) -> None:
    if value not in items:
        items.append(value)


def _read_indicator(
    technical: Any,
    name: str,
    result: DecisionResult,
) -> Optional[float]:
    """Read a field and distinguish absent, malformed and valid values."""
    raw = _get(technical, name)
    if raw is _READ_ERROR:
        result.data_status[name] = "READ_ERROR"
        _append_unique(result.invalid_data, name)
        result.warnings.append(f"Could not read technical field: {name}.")
        return None
    if raw is _MISSING or raw is None:
        result.data_status[name] = "NOT_PROVIDED"
        _append_unique(result.missing_data, name)
        return None

    value = _number(raw)
    if value is None:
        result.data_status[name] = "INVALID"
        _append_unique(result.invalid_data, name)
        result.warnings.append(f"Invalid or non-finite technical value: {name}.")
        return None

    result.data_status[name] = "VALID"
    return value


def _add_vote(
    result: DecisionResult,
    direction: str,
    weight: float,
    description: str,
) -> None:
    """Add one directional factor to its score and evidence list."""
    if direction == "LONG":
        result.score_long += weight
    elif direction == "SHORT":
        result.score_short += weight
    else:
        return
    result.evidence.append(description)


def _validate_positive(value: Optional[float], name: str, result: DecisionResult) -> bool:
    if value is None:
        return False
    if value <= 0:
        result.data_status[name] = "OUT_OF_RANGE"
        _append_unique(result.invalid_data, name)
        result.warnings.append(f"{name} must be positive.")
        return False
    return True


def analyze_decision(
    technical: Any,
    current_price: float,
    orderbook: Any = None,
    derivatives: Any = None,
    news: Any = None,
    onchain: Any = None,
    whales: Any = None,
    social: Any = None,
    min_confidence: float = 0.65,
    required_votes: int = 4,
    *,
    price_tolerance: float = 0.0,
    ema_comparison_tolerance: float = 0.0,
    data_timestamp: Any = None,
    max_data_age_seconds: Optional[float] = None,
    current_timestamp: Any = None,
) -> DecisionResult:
    """Create a preliminary technical-only decision report.

    Parameters retain the DECISIONS_2_0 positional order. ``required_votes``
    is an optional setting from 1 to 5, matching five independent technical
    families: trend, momentum, volatility/location, market structure and
    participation. ``min_confidence`` accepts the same finite numeric
    representations as indicator values (numeric strings included), but
    rejects booleans and values outside (0.50, 1.00].

    ``price_tolerance`` is an optional absolute price tolerance in quote units
    for current-price comparisons against EMA200 and VWAP. It is capped at 1%
    of current_price. ``ema_comparison_tolerance`` is a separate, much smaller
    absolute tolerance used only to compare EMA20/EMA50/EMA200 ordering; it is
    capped at 0.01% of current_price. Both default to zero and retain a
    machine-ULP floor. MAIN.PY should derive these from instrument tick/precision
    policy. If ``max_data_age_seconds`` is
    supplied, MAIN.PY must also supply a Unix ``data_timestamp``. An optional
    ``current_timestamp`` makes age checks deterministic in tests.

    One vote is counted per directional family, never per indicator. EMA and
    Supertrend share trend; RSI/MACD/Stochastic share momentum; Bollinger and
    VWAP share volatility/location; Fibonacci/structure/S-R share structure;
    volume is participation. ADX is strength only; ATR is risk scale only.
    The default four-family floor is mandatory for a directional snapshot;
    MAIN additionally applies distinct, contiguous closed-candle confirmation
    and multi-timeframe conflict/coverage gates before a unified setup is approved.
    """
    result = DecisionResult()
    result.status = "EVALUATING"

    price = _number(current_price)
    if price is None or price <= 0:
        result.warnings.append("Invalid current price; expected a finite value > 0.")
        result.status = "INVALID_INPUT"
        return result

    # Keep configuration validation deterministic and consistent.
    # Five independent technical families can vote. Correlated indicators
    # within a family are capped and count as one vote only.
    if (
        type(required_votes) is not int
        or not 1 <= required_votes <= 5
    ):
        result.warnings.append(
            "required_votes must be an integer between 1 and 5 "
            "(trend, momentum, volatility/location, structure, participation)."
        )
        result.status = "INVALID_CONFIGURATION"
        return result
    result.required_votes = required_votes

    if isinstance(min_confidence, bool):
        result.warnings.append("Invalid confidence threshold.")
        result.status = "INVALID_CONFIGURATION"
        return result
    threshold = _number(min_confidence)
    if threshold is None or not 0.50 < threshold <= 1.0:
        result.warnings.append("Invalid confidence threshold; expected (0.50, 1.00].")
        result.status = "INVALID_CONFIGURATION"
        return result

    if isinstance(price_tolerance, bool):
        result.warnings.append("price_tolerance must be a finite number >= 0.")
        result.status = "INVALID_CONFIGURATION"
        return result
    tolerance = _number(price_tolerance)
    if tolerance is None or tolerance < 0:
        result.warnings.append("price_tolerance must be a finite number >= 0.")
        result.status = "INVALID_CONFIGURATION"
        return result
    max_tolerance = price * MAX_PRICE_TOLERANCE_RATIO
    if tolerance > max_tolerance:
        result.warnings.append(
            "price_tolerance is implausibly large; maximum allowed is "
            f"{MAX_PRICE_TOLERANCE_RATIO:.1%} of current_price."
        )
        result.data_status["price_tolerance"] = "OUT_OF_RANGE"
        result.status = "INVALID_CONFIGURATION"
        return result

    if isinstance(ema_comparison_tolerance, bool):
        result.warnings.append(
            "ema_comparison_tolerance must be a finite number >= 0."
        )
        result.status = "INVALID_CONFIGURATION"
        return result
    ema_tolerance = _number(ema_comparison_tolerance)
    if ema_tolerance is None or ema_tolerance < 0:
        result.warnings.append(
            "ema_comparison_tolerance must be a finite number >= 0."
        )
        result.status = "INVALID_CONFIGURATION"
        return result
    max_ema_tolerance = price * MAX_EMA_COMPARISON_TOLERANCE_RATIO
    if ema_tolerance > max_ema_tolerance:
        result.warnings.append(
            "ema_comparison_tolerance is implausibly large; maximum allowed is "
            f"{MAX_EMA_COMPARISON_TOLERANCE_RATIO:.2%} of current_price."
        )
        result.data_status["ema_comparison_tolerance"] = "OUT_OF_RANGE"
        result.status = "INVALID_CONFIGURATION"
        return result

    # Optional freshness gate. It is intentionally opt-in so existing callers
    # remain compatible; MAIN.PY owns the source-specific freshness policy.
    if max_data_age_seconds is not None:
        max_age = _number(max_data_age_seconds)
        timestamp = _number(data_timestamp)
        now_value = _number(current_timestamp) if current_timestamp is not None else time.time()
        if (
            max_age is None or max_age <= 0
            or timestamp is None or timestamp <= 0
            or now_value is None or now_value <= 0
        ):
            result.warnings.append(
                "Freshness validation requires max_data_age_seconds > 0 and positive finite Unix timestamps."
            )
            result.data_status["snapshot_timestamp"] = "INVALID_OR_MISSING"
            result.status = "INVALID_INPUT"
            return result
        age = now_value - timestamp
        if age < 0:
            result.warnings.append("Technical snapshot timestamp is in the future.")
            result.data_status["snapshot_timestamp"] = "FUTURE"
            result.status = "INVALID_INPUT"
            return result
        if age > max_age:
            result.warnings.append(
                f"Technical snapshot is stale ({age:.3f}s old; maximum {max_age:.3f}s)."
            )
            result.data_status["snapshot_timestamp"] = "STALE"
            result.status = "STALE_DATA"
            return result
        result.data_status["snapshot_timestamp"] = "FRESH"

    if technical is None:
        result.warnings.append("Technical analysis is unavailable.")
        result.data_status["technical"] = "NOT_PROVIDED"
        _append_unique(result.missing_data, "technical")
        result.status = "INSUFFICIENT_DATA"
        return result
    if not _is_structured_record(technical):
        result.warnings.append(
            "Invalid technical input type; expected a built-in dict, MappingProxyType, or safe record-like object."
        )
        result.data_status["technical"] = "INVALID_TYPE"
        _append_unique(result.invalid_data, "technical")
        result.status = "INVALID_INPUT"
        return result
    result.data_status["technical"] = "VALID_CONTAINER"

    directional_votes = 0
    family_evidence: list[str] = []

    def add_family(direction: str, weight: float, label: str) -> None:
        nonlocal directional_votes
        if direction not in ("LONG", "SHORT") or weight <= 0.0:
            return
        # Store exactly one directional outcome for each independent family.
        # The key is stable and intentionally independent of indicator count.
        family_key = ("trend" if label.startswith("TREND") else
                      "momentum" if label.startswith("MOMENTUM") else
                      "volatility_location" if label.startswith("VOLATILITY") else
                      "market_structure" if label.startswith("STRUCTURE") else
                      "participation" if label.startswith("PARTICIPATION") else None)
        if family_key is not None:
            result.family_directions[family_key] = direction
        _add_vote(result, direction, weight, label)
        directional_votes += 1

    def read_label(name: str) -> Optional[str]:
        raw = _get(technical, name)
        if raw is _READ_ERROR:
            result.data_status[name] = "READ_ERROR"
            _append_unique(result.invalid_data, name)
            result.warnings.append(f"Could not read technical field: {name}.")
            return None
        if raw is _MISSING or raw is None:
            result.data_status[name] = "NOT_PROVIDED"
            _append_unique(result.missing_data, name)
            return None
        if type(raw) is not str:
            result.data_status[name] = "INVALID_TYPE"
            _append_unique(result.invalid_data, name)
            result.warnings.append(f"Invalid label type: {name}.")
            return None
        result.data_status[name] = "VALID"
        return raw.upper()

    # Read all technical primitives once. Every indicator belongs to exactly
    # one family; no raw indicator can create a second independent vote.
    ema20 = _read_indicator(technical, "ema20", result)
    ema50 = _read_indicator(technical, "ema50", result)
    ema200 = _read_indicator(technical, "ema200", result)
    rsi = _read_indicator(technical, "rsi", result)
    macd_histogram = _read_indicator(technical, "macd_histogram", result)
    vwap = _read_indicator(technical, "vwap", result)
    adx = _read_indicator(technical, "adx", result)
    stoch_k = _read_indicator(technical, "stochastic_k", result)
    volume_ratio = _read_indicator(technical, "volume_ratio", result)
    bb_score = _read_indicator(technical, "bollinger_score", result)
    fib_score = _read_indicator(technical, "fibonacci_score", result)
    structure_score = _read_indicator(technical, "structure_score", result)
    sr_score = _read_indicator(technical, "support_resistance_score", result)
    supertrend_dir = read_label("supertrend_direction")
    bb_dir = read_label("bollinger_direction")
    fib_dir = read_label("fibonacci_direction")
    structure_dir = read_label("structure_direction")
    volume_dir = read_label("volume_direction")
    stoch_state = read_label("stochastic_state")
    trade_flow_dir = read_label("trade_flow_direction")
    keltner_dir = read_label("keltner_direction")
    liquidity_event_dir = read_label("liquidity_event_direction")
    trade_flow_delta_pct = _read_indicator(technical, "trade_flow_delta_pct", result)
    keltner_expanding_raw = _get(technical, "keltner_expanding")
    keltner_expanding = keltner_expanding_raw is True

    # EMA200 context is informational and does not create an extra vote.
    if ema200 is not None and ema200 > 0:
        relation = _compare_with_tolerance(price, ema200, tolerance)
        result.ema_price_context = ("PRICE_ABOVE_EMA200" if relation > 0 else
                                    "PRICE_BELOW_EMA200" if relation < 0 else
                                    "PRICE_WITHIN_EMA200_TOLERANCE")

    # 1) TREND family: EMA alignment and Supertrend are correlated trend
    # measurements. Their combined contribution is capped at 2.5. ADX only
    # scales trend strength; +DI/-DI direction is already encoded upstream.
    plus_di = _read_indicator(technical, "plus_di", result)
    minus_di = _read_indicator(technical, "minus_di", result)
    trend_long = trend_short = 0.0
    if all(v is not None and v > 0 for v in (ema20, ema50, ema200)):
        if ema20 > ema50 > ema200:
            trend_long += 1.50
            family_evidence.append("EMA20/50/200 bullish alignment")
        elif ema20 < ema50 < ema200:
            trend_short += 1.50
            family_evidence.append("EMA20/50/200 bearish alignment")
        else:
            result.warnings.append("EMA alignment mixed; no trend-family EMA contribution")
    if supertrend_dir == "LONG":
        trend_long += 0.70
    elif supertrend_dir == "SHORT":
        trend_short += 0.70
    if plus_di is not None and minus_di is not None and plus_di >= 0 and minus_di >= 0:
        if plus_di > minus_di:
            trend_long += 0.30
        elif minus_di > plus_di:
            trend_short += 0.30
    if adx is not None:
        if not 0 <= adx <= 100:
            result.data_status["adx"] = "OUT_OF_RANGE"
            _append_unique(result.invalid_data, "adx")
            result.warnings.append("ADX is outside the valid 0-100 range")
        elif adx < 15:
            trend_long *= 0.65; trend_short *= 0.65
            result.warnings.append("ADX below 15: weak/ranging trend; trend-family weight reduced")
        elif adx >= 25:
            result.evidence.append("ADX confirms stronger trend conditions; ADX is not a directional vote")
    trend_winner = "LONG" if trend_long > trend_short else "SHORT" if trend_short > trend_long else "NEUTRAL"
    trend_weight = min(2.5, max(trend_long, trend_short))
    if trend_winner != "NEUTRAL":
        add_family(trend_winner, trend_weight, f"TREND family {trend_winner}: EMA + Supertrend, ADX strength-adjusted")

    # 2) MOMENTUM family: RSI, MACD and Stochastic are combined and capped
    # at 2.0. Stochastic is a timing/extreme filter, not another vote.
    mom_long = mom_short = 0.0
    if rsi is not None and 0 <= rsi <= 100:
        if 52 <= rsi <= 68: mom_long += 0.75
        elif 32 <= rsi <= 48: mom_short += 0.75
        elif rsi > 75: result.warnings.append("RSI overbought: LONG momentum contribution withheld")
        elif rsi < 25: result.warnings.append("RSI oversold: SHORT momentum contribution withheld")
    elif rsi is not None:
        result.data_status["rsi"] = "OUT_OF_RANGE"; _append_unique(result.invalid_data, "rsi")
    if macd_histogram is not None:
        if macd_histogram > 0: mom_long += 0.85
        elif macd_histogram < 0: mom_short += 0.85
    if stoch_k is not None:
        if not 0 <= stoch_k <= 100:
            result.data_status["stochastic_k"] = "OUT_OF_RANGE"; _append_unique(result.invalid_data, "stochastic_k")
        elif stoch_k >= 80:
            if mom_long > 0: mom_long *= 0.75
            result.warnings.append("Stochastic overbought: momentum continuation risk")
        elif stoch_k <= 20:
            if mom_short > 0: mom_short *= 0.75
            result.warnings.append("Stochastic oversold: momentum continuation risk")
        elif 55 <= stoch_k <= 80 and mom_long > 0:
            mom_long += 0.15
        elif 20 <= stoch_k <= 45 and mom_short > 0:
            mom_short += 0.15
    mom_winner = "LONG" if mom_long > mom_short else "SHORT" if mom_short > mom_long else "NEUTRAL"
    if mom_winner != "NEUTRAL":
        add_family(mom_winner, min(2.0, max(mom_long, mom_short)), f"MOMENTUM family {mom_winner}: RSI + MACD + Stochastic")

    # 3) VOLATILITY/LOCATION family: Bollinger regime + price/VWAP. A band
    # touch or squeeze is not directional; only upstream confirmed events score.
    loc_long = loc_short = 0.0
    if vwap is not None and vwap > 0:
        relation = _compare_with_tolerance(price, vwap, tolerance)
        if relation > 0: loc_long += 0.65
        elif relation < 0: loc_short += 0.65
    if bb_dir == "LONG" and bb_score is not None and bb_score > 0:
        loc_long += min(1.0, bb_score)
    elif bb_dir == "SHORT" and bb_score is not None and bb_score > 0:
        loc_short += min(1.0, bb_score)
    # Keltner breakout/expansion is combined with Bollinger + VWAP in the
    # existing volatility/location family; it never creates another vote.
    if keltner_expanding and keltner_dir == "LONG":
        loc_long += 0.45
        result.evidence.append("Keltner bullish expansion confirms volatility breakout")
    elif keltner_expanding and keltner_dir == "SHORT":
        loc_short += 0.45
        result.evidence.append("Keltner bearish expansion confirms volatility breakout")
    elif bb_dir in ("LONG", "SHORT"):
        result.warnings.append("Bollinger direction supplied without a valid positive confirmation score")
    loc_winner = "LONG" if loc_long > loc_short else "SHORT" if loc_short > loc_long else "NEUTRAL"
    if loc_winner != "NEUTRAL":
        add_family(loc_winner, min(2.0, max(loc_long, loc_short)), f"VOLATILITY/LOCATION family {loc_winner}: Bollinger + VWAP")

    # 4) STRUCTURE family: Fibonacci reaction, swing structure and S/R share
    # one capped vote. A Fibonacci touch without candle reaction is context only.
    struct_long = struct_short = 0.0
    if fib_dir == "LONG" and fib_score is not None and fib_score > 0: struct_long += min(0.9, fib_score)
    elif fib_dir == "SHORT" and fib_score is not None and fib_score > 0: struct_short += min(0.9, fib_score)
    if structure_dir == "LONG" and structure_score is not None and structure_score > 0: struct_long += min(1.2, structure_score)
    elif structure_dir == "SHORT" and structure_score is not None and structure_score > 0: struct_short += min(1.2, structure_score)
    if sr_score is not None and sr_score > 0:
        # S/R is passed as a signed directional contribution, not a second vote.
        if fib_dir == "LONG" or structure_dir == "LONG": struct_long += min(0.4, sr_score)
        elif fib_dir == "SHORT" or structure_dir == "SHORT": struct_short += min(0.4, sr_score)
    # A confirmed liquidity sweep / failed breakout is structure evidence and
    # is merged into the same STRUCTURE family as BOS/CHoCH and swing pivots.
    if liquidity_event_dir == "LONG":
        struct_long += 0.65
        result.evidence.append("Confirmed sell-side liquidity sweep supports LONG structure")
    elif liquidity_event_dir == "SHORT":
        struct_short += 0.65
        result.evidence.append("Confirmed buy-side liquidity sweep supports SHORT structure")
    struct_winner = "LONG" if struct_long > struct_short else "SHORT" if struct_short > struct_long else "NEUTRAL"
    if struct_winner != "NEUTRAL":
        add_family(struct_winner, min(2.5, max(struct_long, struct_short)), f"STRUCTURE family {struct_winner}: Fibonacci reaction + BOS/CHoCH + S/R")
    if fib_dir in ("LONG", "SHORT") and (fib_score is None or fib_score <= 0):
        result.warnings.append("Fibonacci level has no validated reaction score; ignored")

    # 5) PARTICIPATION family: only fresh, validated Bybit aggressor prints
    # may establish buyer/seller direction. OHLCV volume and candle colour are
    # contextual corroboration only; they must never be used as a fallback
    # directional vote when trade flow is missing, stale or insufficient.
    flow_confirmed = (trade_flow_dir in ("LONG", "SHORT")
                      and trade_flow_delta_pct is not None
                      and abs(trade_flow_delta_pct) >= 0.10)
    participation_direction = trade_flow_dir if flow_confirmed else "NEUTRAL"
    if flow_confirmed:
        result.evidence.append("Fresh Bybit aggressor trade-flow delta confirms participation direction")
        if volume_dir in ("LONG", "SHORT") and volume_dir != trade_flow_dir:
            result.warnings.append(
                "Candle direction conflicts with fresh aggressor trade flow; participation vote withheld"
            )
        else:
            participation_weight = min(
                0.85, 0.55 + min(0.30, abs(trade_flow_delta_pct))
            )
            add_family(
                participation_direction, participation_weight,
                f"PARTICIPATION family {participation_direction}: validated Bybit aggressor trade flow"
            )
    else:
        result.warnings.append(
            "Aggressor trade flow unavailable/insufficient; candle volume is context only and cannot cast a directional participation vote"
        )

    # Keep family_directions directional-only for compatibility and vote
    # accounting. This separate diagnostic object records whether participation
    # inputs were available and whether they actually confirmed a side.
    volume_diagnostics_available = (
        volume_ratio is not None and math.isfinite(volume_ratio) and volume_ratio >= 0
        and volume_dir in ("LONG", "SHORT", "NEUTRAL")
    )
    trade_flow_diagnostics_available = (
        trade_flow_dir in ("LONG", "SHORT", "NEUTRAL")
        and trade_flow_delta_pct is not None
        and math.isfinite(trade_flow_delta_pct)
    )
    participation_vote = result.family_directions.get("participation")
    participation_invalid_fields = [
        name for name in ("volume_ratio", "volume_direction", "trade_flow_direction", "trade_flow_delta_pct")
        if result.data_status.get(name) in ("INVALID_TYPE", "READ_ERROR", "OUT_OF_RANGE")
    ]
    if participation_vote in ("LONG", "SHORT"):
        participation_state = "CONFIRMED"
        participation_direction = participation_vote
    elif volume_diagnostics_available or trade_flow_diagnostics_available:
        participation_state = "AVAILABLE_NEUTRAL"
        participation_direction = "NEUTRAL"
    elif participation_invalid_fields:
        participation_state = "INVALID"
        participation_direction = None
    else:
        participation_state = "MISSING"
        participation_direction = None
    result.participation_diagnostics = {
        "status": participation_state,
        "direction": participation_direction,
        "volume_available": volume_diagnostics_available,
        "trade_flow_available": trade_flow_diagnostics_available,
        "invalid_fields": participation_invalid_fields,
    }

    # ATR is deliberately not directional. It is carried as a risk/volatility
    # scale diagnostic and never contributes score.
    atr = _read_indicator(technical, "atr", result)
    if atr is not None and atr <= 0:
        result.data_status["atr"] = "OUT_OF_RANGE"; _append_unique(result.invalid_data, "atr")
    result.directional_votes = directional_votes
    result.analysis_scope = "UNIFIED_FIVE_FAMILY_TECHNICAL_SNAPSHOT"

    # Supplemental feeds are intentionally not directional votes in this
    # engine. MAIN may apply bounded secondary risk adjustments separately.
    optional_sources = {
        "orderbook": orderbook, "derivatives": derivatives, "news": news,
        "onchain": onchain, "whales": whales, "social": social,
    }
    for source_name, source in optional_sources.items():
        source_state = _optional_source_status(source)
        result.source_status[source_name] = source_state
        if source_state == "RECEIVED_NOT_SCORED":
            result.warnings.append(f"{source_name} received; handled only by MAIN secondary/context policy")
        elif source_state == "EMPTY":
            result.warnings.append(f"{source_name} was supplied but is empty")
        elif source_state in ("INVALID_TYPE", "UNVERIFIABLE"):
            result.warnings.append(f"{source_name} payload status: {source_state}")

    # A required directional field that could not be safely read is not the
    # same as a genuinely absent field. Missing values may be handled by the
    # existing partial-evidence policy; READ_ERROR means the input's integrity
    # cannot be established, so this snapshot must not emit a signal. ADX is
    # intentionally excluded because it is non-directional and never votes.
    required_directional_fields = (
        "ema20", "ema50", "ema200", "rsi", "macd_histogram", "vwap",
        "supertrend_direction", "bollinger_direction", "fibonacci_direction",
        "structure_direction", "volume_direction",
    )
    unreadable_fields = [
        name for name in required_directional_fields
        if result.data_status.get(name) == "READ_ERROR"
    ]
    if unreadable_fields:
        result.warnings.append(
            "Technical snapshot rejected: required directional field(s) "
            "could not be read safely: " + ", ".join(unreadable_fields) + "."
        )
        result.direction = "NEUTRAL"
        result.approved = False
        result.confidence = 0.0
        result.directional_dominance = 0.0
        result.score_long = 0.0
        result.score_short = 0.0
        result.directional_votes = 0
        result.status = "INVALID_INPUT"
        return result

    total_score = result.score_long + result.score_short
    if total_score > 0:
        dominance = max(result.score_long, result.score_short) / total_score
        # Keep full precision for both downstream consumers and threshold
        # comparisons. Presentation layers may round for display only.
        result.directional_dominance = dominance
        # Compatibility field: explicitly not a calibrated success probability.
        result.confidence = dominance

    if directional_votes < required_votes or total_score <= 0:
        result.warnings.append(
            f"Insufficient directional technical evidence: "
            f"{directional_votes}/{required_votes} directional votes."
        )
        result.status = "INSUFFICIENT_EVIDENCE"
        return result

    if result.score_long == result.score_short:
        result.warnings.append("Long and short evidence is balanced.")
        result.status = "BALANCED"
        return result

    # Compare the unrounded value; never let display rounding approve a
    # signal that is actually below the configured threshold.
    if dominance < threshold:
        result.warnings.append(
            "Directional dominance does not meet the configured threshold; "
            "this value is not a trade-success probability."
        )
        result.status = "BELOW_THRESHOLD"
        return result

    winning_direction = "LONG" if result.score_long > result.score_short else "SHORT"

    # The 4/5 rule requires four independent families to support the SAME
    # winning direction. Counting every non-neutral family would allow a 3-vs-2
    # split to pass without directional dominance and structure confirmation.
    # That is directional disagreement, not four aligned confirmations.
    aligned_votes = sum(
        1 for family_direction in result.family_directions.values()
        if family_direction == winning_direction
    )
    result.directional_votes = aligned_votes
    if aligned_votes < required_votes:
        result.warnings.append(
            f"Only {aligned_votes}/5 independent technical families align "
            f"with {winning_direction}; {required_votes} aligned votes are required."
        )
        result.status = "INSUFFICIENT_EVIDENCE"
        return result

    # A confirmed directional snapshot must include aligned MARKET STRUCTURE.
    # This prevents a transient indicator cluster from approving a trade while
    # BOS/CHoCH and swing structure provide no matching directional evidence.
    if struct_winner != winning_direction:
        result.warnings.append(
            "Market structure does not independently confirm the winning direction; snapshot remains WATCH/NO TRADE."
        )
        result.status = "STRUCTURE_NOT_CONFIRMED"
        return result

    result.direction = winning_direction
    result.approved = True
    result.status = "PRELIMINARY_SIGNAL"
    result.warnings.append(
        "Preliminary technical signal only; final decision belongs to MAIN.PY."
    )
    return result


def run_unified_self_tests() -> dict[str, Any]:
    """Deterministic regression tests for the five-family decision contract."""
    passed: list[str] = []
    failed: list[str] = []

    full = {
        "ema20": 110.0, "ema50": 105.0, "ema200": 100.0,
        "rsi": 60.0, "macd_histogram": 1.2, "vwap": 101.0, "adx": 30.0,
        "plus_di": 35.0, "minus_di": 15.0, "atr": 2.0,
        "stochastic_k": 60.0, "volume_ratio": 1.8,
        "bollinger_score": 0.55, "fibonacci_score": 0.55,
        "structure_score": 0.65, "support_resistance_score": 0.15,
        "supertrend_direction": "LONG", "bollinger_direction": "LONG",
        "fibonacci_direction": "LONG", "structure_direction": "LONG",
        "volume_direction": "LONG", "stochastic_state": "NEUTRAL",
        "trade_flow_direction": "LONG", "trade_flow_delta_pct": 0.25,
    }

    def check(name: str, condition: bool) -> None:
        (passed if condition else failed).append(name)

    try:
        report = analyze_decision(full, 112.0).to_report()
        check("all five independent families can approve",
              report["approved"] is True and report["directional_votes"] == 5
              and report["direction"] == "LONG")
        check("family directions are explicit and independently keyed",
              report.get("family_directions") == {"trend": "LONG", "momentum": "LONG",
                  "volatility_location": "LONG", "market_structure": "LONG", "participation": "LONG"})

        # A directional score majority is not a substitute for four aligned
        # independent families. This fixture has 3 SHORT vs 2 LONG, with
        # structure confirming SHORT and enough weighted dominance to expose
        # the former false approval.
        mixed_three = dict(
            full,
            ema20=90.0, ema50=95.0, ema200=100.0,
            supertrend_direction="SHORT", plus_di=15.0, minus_di=35.0,
            rsi=40.0, macd_histogram=-1.2, stochastic_k=40.0,
            vwap=101.0, bollinger_direction="LONG", bollinger_score=0.55,
            fibonacci_direction="SHORT", fibonacci_score=0.55,
            structure_direction="SHORT", structure_score=0.65,
            support_resistance_score=0.15,
            volume_direction="LONG", volume_ratio=1.8,
        )
        report = analyze_decision(mixed_three, 112.0).to_report()
        check("3-vs-2 split is rejected under the 4/5 family threshold",
              report["approved"] is False and report["directional_votes"] == 3
              and report["required_votes"] == 4
              and report["direction"] == "NEUTRAL")

        aligned_four = dict(mixed_three, volume_direction="SHORT",
                            trade_flow_direction="SHORT", trade_flow_delta_pct=-0.25)
        report = analyze_decision(aligned_four, 112.0).to_report()
        check("four same-direction families can pass despite one opposing family",
              report["approved"] is True and report["directional_votes"] == 4
              and report["direction"] == "SHORT")

        three = dict(full, volume_direction="SHORT", volume_ratio=0.8,
                     rsi=None, macd_histogram=None, stochastic_k=None,
                     stochastic_state="NEUTRAL")
        report = analyze_decision(three, 112.0).to_report()
        check("three independent families cannot pass the 4/5 requirement",
              report["approved"] is False and report["directional_votes"] == 3
              and report["required_votes"] == 4 and report["direction"] == "NEUTRAL")
        check("available low-volume participation is explicit neutral without adding a directional vote",
              report.get("participation_diagnostics", {}).get("status") == "AVAILABLE_NEUTRAL"
              and report.get("participation_diagnostics", {}).get("direction") == "NEUTRAL"
              and "participation" not in report.get("family_directions", {})
              and report["directional_votes"] == 3)

        two = {key: full[key] for key in
               ("ema20", "ema50", "ema200", "rsi", "macd_histogram", "adx")}
        report = analyze_decision(two, 112.0).to_report()
        check("two families alone cannot approve and missing participation stays missing",
              report["approved"] is False and report["directional_votes"] == 2
              and report["direction"] == "NEUTRAL"
              and "participation" not in report.get("family_directions", {})
              and report.get("participation_diagnostics", {}).get("status") == "MISSING")

        no_structure = dict(full, fibonacci_direction="NEUTRAL", fibonacci_score=0.0,
                            structure_direction="NEUTRAL", structure_score=0.0,
                            support_resistance_score=0.0)
        report = analyze_decision(no_structure, 112.0).to_report()
        check("neutral structure cannot approve a directional snapshot",
              report["directional_votes"] == 4 and report["approved"] is False
              and report["status"] == "STRUCTURE_NOT_CONFIRMED")

        no_bb = dict(full, bollinger_direction="NEUTRAL", bollinger_score=0.0)
        report_no_bb = analyze_decision(no_bb, 112.0).to_report()
        report_full = analyze_decision(full, 112.0).to_report()
        check("Bollinger neutral state adds no directional score",
              report_no_bb["directional_votes"] == report_full["directional_votes"]
              and abs(report_full["score_long"] - report_no_bb["score_long"] - 0.55) < 1e-9)

        no_volume = dict(full, volume_direction="NEUTRAL", volume_ratio=0.9,
                         trade_flow_direction="NEUTRAL", trade_flow_delta_pct=None)
        report = analyze_decision(no_volume, 112.0).to_report()
        check("volume magnitude without directional participation is not a vote",
              report["directional_votes"] == 4)

        context_only = {"adx": 45.0, "atr": 3.0, "stochastic_k": 90.0,
                        "stochastic_state": "OVERBOUGHT"}
        report = analyze_decision(context_only, 112.0).to_report()
        check("ADX ATR and Stochastic alone cannot create a direction",
              report["approved"] is False and report["directional_votes"] == 0)

        opposing = dict(full, supertrend_direction="SHORT", bollinger_direction="SHORT",
                        fibonacci_direction="SHORT", structure_direction="SHORT",
                        volume_direction="SHORT", trade_flow_direction="SHORT",
                        trade_flow_delta_pct=-0.25, rsi=40.0, macd_histogram=-1.2,
                        plus_di=10.0, minus_di=40.0)
        report = analyze_decision(opposing, 98.0).to_report()
        check("opposite evidence approves SHORT with independently aligned families",
              report["approved"] is True and report["direction"] == "SHORT"
              and report["directional_votes"] == 4)
    except Exception as exc:
        failed.append(f"self-test execution: {type(exc).__name__}: {exc}")

    return {"component": COMPONENT_NAME, "schema_version": SCHEMA_VERSION,
            "passed": passed, "failed": failed, "ok": not failed}


__all__ = [
    "DecisionResult", "analyze_decision", "SCHEMA_VERSION", "COMPONENT_NAME",
    "MAX_PRICE_TOLERANCE_RATIO", "MAX_EMA_COMPARISON_TOLERANCE_RATIO",
    "run_unified_self_tests",
]