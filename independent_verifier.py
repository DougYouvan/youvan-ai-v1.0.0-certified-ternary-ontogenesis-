#!/usr/bin/env python3
"""Independent semantic verifier for Youvan.ai v1.0.0.

This verifier does not import the release engine. It independently reconstructs
all seven published result objects, verifies minimal seed depths through the
complete atlas, validates lineage witnesses, reconstructs the generated SVG,
and compares every semantic field rather than selected summary values.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, Mapping, Sequence, Tuple

Table = Tuple[int, ...]
Vec3 = Tuple[int, int, int]
Perm = Tuple[int, int, int]
CARRIER = (0, 1, 2)
SEED: Table = tuple(int(ch) for row in ("201", "122", "010") for ch in row)
X_PROJ: Table = tuple(a for a in CARRIER for _b in CARRIER)
Y_PROJ: Table = tuple(b for _a in CARRIER for b in CARRIER)
PERMS: Tuple[Perm, ...] = tuple(itertools.permutations(CARRIER))
RELEASE = "youvan-ai-v1.0.0-certified-ternary-ontogenesis"
RESULT_FILES = (
    "RESULT_SEED_CLOSURE.json",
    "RESULT_REVERSIBLE_AFFINE_FIBER.json",
    "RESULT_EXACT6_CLASSIFICATION.json",
    "RESULT_V077_RELABELING_GROUPOID.json",
    "RESULT_SEED_DERIVED_TERNARY_GROUP.json",
    "RESULT_TERNARY_FIBER_TRANSPORT_GROUPOID.json",
    "RESULT_ROW_CODE_MOD3_BRIDGE.json",
)
GENERATED_FILES = set(RESULT_FILES) | {
    "BINARY_ATLAS_LINEAGE_CERTIFICATE.json",
    "FIG_TERNARY_FIBER_TRANSPORT.svg",
}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def table_string(t: Table) -> str:
    return "".join(map(str, t))


def rows(t: Table) -> str:
    s = table_string(t)
    return f"{s[:3]}/{s[3:6]}/{s[6:]}"


def parse_table(text: str) -> Table:
    digits = text.replace("/", "")
    if len(digits) != 9 or any(ch not in "012" for ch in digits):
        raise AssertionError(f"invalid ternary table encoding: {text!r}")
    return tuple(map(int, digits))


def compose_seed(a: Table, b: Table) -> Table:
    return tuple(SEED[3 * x + y] for x, y in zip(a, b))


def op(t: Table, x: int, y: int) -> int:
    return t[3 * x + y]


def group_identity(t: Table):
    found = [e for e in CARRIER if all(op(t, e, x) == x and op(t, x, e) == x for x in CARRIER)]
    return found[0] if len(found) == 1 else None


def associative(t: Table) -> bool:
    return all(
        op(t, op(t, x, y), z) == op(t, x, op(t, y, z))
        for x in CARRIER for y in CARRIER for z in CARRIER
    )


def inverses(t: Table, identity: int) -> bool:
    return all(
        any(op(t, x, y) == identity and op(t, y, x) == identity for y in CARRIER)
        for x in CARRIER
    )


def commutative(t: Table) -> bool:
    return all(op(t, x, y) == op(t, y, x) for x in CARRIER for y in CARRIER)


def inverse_table(addition: Table, identity: int) -> Table:
    inverse = {}
    for x in CARRIER:
        candidates = [
            y for y in CARRIER
            if op(addition, x, y) == identity and op(addition, y, x) == identity
        ]
        if len(candidates) != 1:
            raise AssertionError("inverse is not unique")
        inverse[x] = candidates[0]
    return tuple(inverse[x] for x in CARRIER for _y in CARRIER)


def p_order(p: Perm) -> int:
    q: Perm = (0, 1, 2)
    for order in range(1, 7):
        q = tuple(p[q[i]] for i in CARRIER)
        if q == (0, 1, 2):
            return order
    raise AssertionError("invalid permutation")


def inv_perm(p: Perm) -> Perm:
    out = [0, 0, 0]
    for i, j in enumerate(p):
        out[j] = i
    return tuple(out)  # type: ignore[return-value]


def relabel(t: Table, p: Perm) -> Table:
    q = inv_perm(p)
    return tuple(p[t[3 * q[x] + q[y]]] for x in CARRIER for y in CARRIER)


def table_from_cols(cols: Tuple[Perm, Perm, Perm]) -> Table:
    return tuple(cols[c][r] for r in CARRIER for c in CARRIER)


def columns(t: Table) -> Tuple[Perm, Perm, Perm]:
    return (
        (t[0], t[3], t[6]),
        (t[1], t[4], t[7]),
        (t[2], t[5], t[8]),
    )


def gate_order(t: Table) -> int:
    """Compute the order directly on the nine states (x,y), not from column orders."""
    image = tuple(3 * op(t, x, y) + y for x in CARRIER for y in CARRIER)
    if tuple(sorted(image)) != tuple(range(9)):
        raise AssertionError("gate is not a permutation of the nine states")
    visited = set()
    cycle_lengths = []
    for start in range(9):
        if start in visited:
            continue
        current = start
        length = 0
        while current not in visited:
            visited.add(current)
            current = image[current]
            length += 1
        cycle_lengths.append(length)
    return math.lcm(*cycle_lengths)


def row_codes(t: Table) -> Vec3:
    return tuple(9 * t[3 * r] + 3 * t[3 * r + 1] + t[3 * r + 2] for r in CARRIER)  # type: ignore[return-value]


def add_vec(addition: Table, u: Vec3, v: Vec3) -> Vec3:
    return tuple(op(addition, a, b) for a, b in zip(u, v))  # type: ignore[return-value]


def epsilon(addition: Table, v: Vec3) -> int:
    return op(addition, op(addition, v[0], v[1]), v[2])


def scalar_multiple(addition: Table, k: int, v: Vec3, zero: Vec3) -> Vec3:
    out = zero
    for _ in range(k):
        out = add_vec(addition, out, v)
    return out


def find_depth5_witness_by_coordinate_backtracking(
    target: Table, universe: Sequence[Table], universe_set: set[Table]
) -> Tuple[Table, Table]:
    """Independently find a depth-five witness by coordinate constraints.

    This deliberately differs from the engine's bit-mask indexed search. For
    each possible left parent it constructs allowed right-coordinate values,
    then backtracks through the resulting Cartesian product until it finds a
    right parent already present by depth four.
    """
    for left in universe:
        allowed_by_coordinate = []
        for left_value, target_value in zip(left, target):
            allowed = tuple(
                right_value for right_value in CARRIER
                if SEED[3 * left_value + right_value] == target_value
            )
            if not allowed:
                break
            allowed_by_coordinate.append(allowed)
        if len(allowed_by_coordinate) != 9:
            continue
        for right in itertools.product(*allowed_by_coordinate):
            if right in universe_set and compose_seed(left, right) == target:
                return left, right
    raise AssertionError(f"no independent depth-five witness for {rows(target)}")


def independent_minimal_depths() -> Tuple[
    Dict[Table, int], Sequence[int], Dict[Table, Tuple[Table, Table]]
]:
    """Independently reconstruct all minimum depths and both depth-five witnesses."""
    depths: Dict[Table, int] = {X_PROJ: 0, Y_PROJ: 0}
    cumulative = [2]
    for depth in range(1, 5):
        previous = tuple(depths)
        for left in previous:
            for right in previous:
                child = compose_seed(left, right)
                if child not in depths:
                    depths[child] = depth
        cumulative.append(len(depths))

    universe = tuple(depths)
    universe_set = set(universe)
    missing = [table for table in itertools.product(CARRIER, repeat=9) if table not in universe_set]
    if len(missing) != 2:
        raise AssertionError(f"expected exactly two depth-five tables, found {len(missing)}")

    depth5_witnesses: Dict[Table, Tuple[Table, Table]] = {}
    for target in missing:
        left, right = find_depth5_witness_by_coordinate_backtracking(target, universe, universe_set)
        if max(depths[left], depths[right]) + 1 != 5:
            raise AssertionError("independent depth-five parents do not certify depth five")
        depths[target] = 5
        depth5_witnesses[target] = (left, right)

    cumulative.append(len(depths))
    expected = [2, 6, 38, 1256, 19681, 19683]
    if cumulative != expected or len(depths) != 3 ** 9:
        raise AssertionError(f"independent minimum-depth reconstruction failed: {cumulative}")
    return depths, cumulative, depth5_witnesses


def validate_lineage_record(target: Table, record: Mapping[str, object], depths: Mapping[Table, int]) -> dict:
    required = {"depth", "kind"}
    if not required <= set(record):
        raise AssertionError(f"lineage record lacks required fields for {rows(target)}")
    depth = record["depth"]
    kind = record["kind"]
    if depth != depths[target]:
        raise AssertionError(f"nonminimum lineage depth for {rows(target)}: {depth} != {depths[target]}")
    if kind == "projection_x":
        if target != X_PROJ or set(record) != {"depth", "kind"}:
            raise AssertionError("invalid projection_x lineage record")
    elif kind == "projection_y":
        if target != Y_PROJ or set(record) != {"depth", "kind"}:
            raise AssertionError("invalid projection_y lineage record")
    elif kind == "seed_compose":
        if set(record) != {"depth", "kind", "left", "right"}:
            raise AssertionError(f"unexpected seed_compose lineage fields for {rows(target)}")
        left = parse_table(str(record["left"]))
        right = parse_table(str(record["right"]))
        if compose_seed(left, right) != target:
            raise AssertionError(f"bad lineage witness for {rows(target)}")
        if max(depths[left], depths[right]) + 1 != depth:
            raise AssertionError(f"lineage parents do not certify depth for {rows(target)}")
    else:
        raise AssertionError(f"unknown lineage kind: {kind!r}")
    return dict(record)


def load_and_verify_lineage(results: Path, depths: Mapping[Table, int], full: bool) -> Dict[Table, dict]:
    cert = read_json(results / "BINARY_ATLAS_LINEAGE_CERTIFICATE.json")
    if set(cert) != {"schema", "primary_seed", "record_count", "records"}:
        raise AssertionError("lineage certificate schema fields mismatch")
    if cert["schema"] != "youvan-ai.binary-lineage.v1" or cert["primary_seed"] != "201/122/010":
        raise AssertionError("lineage certificate header mismatch")
    records = cert["records"]
    if cert["record_count"] != 19683 or len(records) != 19683:
        raise AssertionError("lineage record count mismatch")
    by_table: Dict[Table, dict] = {}
    prior_code = None
    for item in records:
        if not isinstance(item, dict):
            raise AssertionError("lineage item is not an object")
        code = item.get("table")
        if not isinstance(code, str):
            raise AssertionError("lineage table code missing")
        if prior_code is not None and code <= prior_code:
            raise AssertionError("lineage records are not strictly sorted")
        prior_code = code
        table = parse_table(code)
        if item.get("table_rows") != rows(table):
            raise AssertionError(f"lineage row rendering mismatch for {code}")
        record = {k: v for k, v in item.items() if k not in {"table", "table_rows"}}
        # Full mode checks every witness; compact mode still checks all minimum depths
        # and all records embedded in published theorem outputs below.
        if full or table in {X_PROJ, Y_PROJ}:
            record = validate_lineage_record(table, record, depths)
        else:
            if record.get("depth") != depths[table]:
                raise AssertionError(f"lineage minimum-depth mismatch for {code}")
        if table in by_table:
            raise AssertionError(f"duplicate lineage table: {code}")
        by_table[table] = record
    if set(by_table) != set(depths):
        raise AssertionError("lineage certificate does not cover the complete atlas")
    return by_table


def assert_json_equal(label: str, actual, expected, path: str = "$") -> None:
    if type(actual) is not type(expected):
        raise AssertionError(
            f"{label} mismatch at {path}: type {type(actual).__name__} != {type(expected).__name__}"
        )
    if isinstance(expected, dict):
        if set(actual) != set(expected):
            missing = sorted(set(expected) - set(actual))
            extra = sorted(set(actual) - set(expected))
            raise AssertionError(f"{label} keys mismatch at {path}: missing={missing}, extra={extra}")
        for key in expected:
            assert_json_equal(label, actual[key], expected[key], f"{path}.{key}")
    elif isinstance(expected, list):
        if len(actual) != len(expected):
            raise AssertionError(f"{label} length mismatch at {path}: {len(actual)} != {len(expected)}")
        for index, (a, e) in enumerate(zip(actual, expected)):
            assert_json_equal(label, a, e, f"{path}[{index}]")
    elif actual != expected:
        raise AssertionError(f"{label} mismatch at {path}: {actual!r} != {expected!r}")


def build_expected_results(depths: Mapping[Table, int], cumulative: Sequence[int], lineage: Mapping[Table, dict]):
    closure = {
        "primary_seed": "201/122/010",
        "generators": ["x", "y"],
        "recurrence": "T(d+1)=T(d) union {w(f,g): f,g in T(d)}",
        "cumulative_counts_depth_0_through_5": list(cumulative),
        "new_counts_depth_0_through_5": [
            cumulative[0],
            *[cumulative[i] - cumulative[i - 1] for i in range(1, len(cumulative))],
        ],
        "complete_binary_atlas": len(depths) == 3 ** 9,
    }

    group_tables = []
    for table in itertools.product(CARRIER, repeat=9):
        identity = group_identity(table)
        if identity is not None and associative(table) and inverses(table, identity):
            group_tables.append((identity, table))
    group_tables.sort()
    if [(identity, rows(table)) for identity, table in group_tables] != [
        (0, "012/120/201"),
        (1, "201/012/120"),
        (2, "120/201/012"),
    ]:
        raise AssertionError("independent group-law classification changed")

    addition = next(table for identity, table in group_tables if identity == 0)
    zero_table = (0,) * 9
    neg_table = inverse_table(addition, 0)
    for table in [*(t for _e, t in group_tables), zero_table, neg_table]:
        validate_lineage_record(table, lineage[table], depths)

    group = {
        "provenance_boundary": {
            "seed_generated": "the complete 19,683-table binary atlas and the lineage certificate for every table",
            "externally_specified_search_predicate": [
                "unique two-sided identity",
                "associativity",
                "two-sided inverse for every carrier element",
            ],
            "externally_specified_selection_convention": "choose the satisfying table whose two-sided identity has carrier label 0",
            "nonclaim": "the group predicate, X^3 construction, augmentation, torsor structure, and HoTT interpretation are not claimed to be autonomously generated by the seed",
        },
        "discovery_policy": (
            "externally specified exhaustive search of the seed-generated 19,683-table atlas for binary tables "
            "satisfying unique two-sided identity, associativity, and two-sided inverses"
        ),
        "group_law_count": 3,
        "all_group_laws": [
            {
                "table": rows(table),
                "identity": identity,
                "commutative": commutative(table),
                "seed_depth": depths[table],
                "lineage_record": lineage[table],
            }
            for identity, table in group_tables
        ],
        "selected_coordinate_representative": {
            "selection_rule": "the generated group law whose two-sided identity is carrier label 0",
            "table": rows(addition),
            "identity": 0,
            "seed_depth": depths[addition],
            "lineage_record": lineage[addition],
        },
        "derived_constant_zero_table": {
            "table": rows(zero_table),
            "seed_depth": depths[zero_table],
            "lineage_record": lineage[zero_table],
        },
        "derived_inverse_of_first_argument_table": {
            "table": rows(neg_table),
            "seed_depth": depths[neg_table],
            "lineage_record": lineage[neg_table],
        },
        "verified_laws": {
            "associative": True,
            "commutative": True,
            "two_sided_identity": 0,
            "two_sided_inverses": True,
        },
        "post_verification_name": "cyclic group C3 / additive F3 carrier",
    }

    # Independently enumerate the reversible S3^3 family.
    reversible = sorted((table_from_cols(cols) for cols in itertools.product(PERMS, repeat=3)), key=table_string)
    order_counts = Counter(gate_order(table) for table in reversible)
    exact6 = [table for table in reversible if gate_order(table) == 6]
    if len(reversible) != 216 or len(exact6) != 126:
        raise AssertionError("independent reversible/exact-six counts changed")

    layer_counts: Counter[str] = Counter()
    exact_records = []
    for table in exact6:
        orders = tuple(p_order(col) for col in columns(table))
        layer = {
            (1, 2, 3): "ITC",
            (2, 2, 3): "TTC",
            (2, 3, 3): "TCC",
        }[tuple(sorted(orders))]
        layer_counts[layer] += 1
        coords = row_codes(table)
        if sum(coords) != 39:
            raise AssertionError("integer affine plane failed")
        exact_records.append({
            "table": rows(table),
            "table_flat": table_string(table),
            "seed_depth": depths[table],
            "column_orders": list(orders),
            "layer": layer,
            "row_codes": list(coords),
            "augmentation": sum(coords),
            "row_codes_mod3": [value % 3 for value in coords],
        })

    reversible_result = {
        "carrier": list(CARRIER),
        "primary_seed": "201/122/010",
        "reversible_seed_count": 216,
        "gate_exact_order_counts": {str(k): order_counts[k] for k in sorted(order_counts)},
        "all_row_code_augmentations_equal": 39,
        "affine_fiber_equation": "x+y+z=39",
        "affine_basepoint": [13, 13, 13],
        "primary_seed_row_codes": list(row_codes(SEED)),
        "primary_seed_gate_order": gate_order(SEED),
    }
    exact_result = {
        "exact_order_six_count": 126,
        "other_than_primary_seed": 125,
        "layer_counts": dict(sorted(layer_counts.items())),
        "records": exact_records,
    }

    exact_set = set(exact6)
    unseen = set(exact6)
    components = []
    while unseen:
        representative = min(unseen, key=table_string)
        orbit = {relabel(representative, sigma) for sigma in PERMS}
        if not orbit <= exact_set:
            raise AssertionError("exact-six family not closed under relabeling")
        stabilizer = [sigma for sigma in PERMS if relabel(representative, sigma) == representative]
        components.append({
            "representative": rows(representative),
            "representative_flat": table_string(representative),
            "orbit_size": len(orbit),
            "stabilizer_size": len(stabilizer),
            "stabilizer": [list(sigma) for sigma in stabilizer],
            "automorphism_group": "trivial" if len(stabilizer) == 1 else "C2",
            "members": sorted(rows(table) for table in orbit),
        })
        unseen -= orbit
    components.sort(key=lambda item: item["representative_flat"])
    orbit_size_counts = Counter(item["orbit_size"] for item in components)
    automorphism_component_counts = Counter(item["automorphism_group"] for item in components)
    witness_hist = Counter()
    total_v077_morphisms = 0
    for source in exact6:
        for target in exact6:
            witness_count = sum(1 for sigma in PERMS if relabel(source, sigma) == target)
            witness_hist[witness_count] += 1
            total_v077_morphisms += witness_count
    v077_groupoid = {
        "finite_model_kind": "ordinary S3 action groupoid",
        "objects": 126,
        "acting_group": "S3",
        "acting_group_order": 6,
        "morphisms": total_v077_morphisms,
        "connected_components": len(components),
        "orbit_size_counts": {str(k): orbit_size_counts[k] for k in sorted(orbit_size_counts)},
        "morphism_witness_count_histogram_over_ordered_object_pairs": {
            str(k): witness_hist[k] for k in sorted(witness_hist)
        },
        "components_with_trivial_automorphism_group": automorphism_component_counts["trivial"],
        "components_with_automorphism_group_C2": automorphism_component_counts["C2"],
        "hom_set_formula": "Hom(w,w') = {sigma in S3 | relabel(sigma,w)=w'}",
        "automorphism_group_formula": "Aut(w) = Stab_S3(w)",
        "external_univalent_interpretation": {
            "status": "not constructed or proved by this Python release",
            "assumption": "a separately supplied univalent or Rezk completion of the ordinary action groupoid",
            "conditional_identity_type_formula": "Id(iw,iw') ~= Hom(w,w')",
            "conditional_loop_space_formula": "Omega(iw) ~= Aut(w)",
        },
        "components": components,
    }

    vectors: Tuple[Vec3, ...] = tuple(itertools.product(CARRIER, repeat=3))
    zero: Vec3 = (0, 0, 0)
    fibers = {n: tuple(v for v in vectors if epsilon(addition, v) == n) for n in CARRIER}
    if {n: len(fibers[n]) for n in CARRIER} != {0: 9, 1: 9, 2: 9}:
        raise AssertionError("fiber sizes changed")
    if not all(
        epsilon(addition, add_vec(addition, u, v))
        == op(addition, epsilon(addition, u), epsilon(addition, v))
        for u in vectors for v in vectors
    ):
        raise AssertionError("epsilon is not a homomorphism")

    kernel = fibers[0]
    order_profile = Counter()
    for k in kernel:
        current = zero
        for order in range(1, 4):
            current = add_vec(addition, current, k)
            if current == zero:
                order_profile[order] += 1
                break
    if order_profile != Counter({1: 1, 3: 8}):
        raise AssertionError("kernel order profile changed")

    basis_p: Vec3 = tuple(value % 3 for value in row_codes(SEED))  # type: ignore[assignment]
    cyclic_p = {scalar_multiple(addition, i, basis_p, zero) for i in CARRIER}
    q_candidates = [q for q in sorted(kernel) if q not in cyclic_p]
    if not q_candidates:
        raise AssertionError("no deterministic second basis vector")
    basis_q = q_candidates[0]
    basis_coordinates: Dict[Vec3, Tuple[int, int]] = {}
    for i in CARRIER:
        for j in CARRIER:
            value = add_vec(
                addition,
                scalar_multiple(addition, i, basis_p, zero),
                scalar_multiple(addition, j, basis_q, zero),
            )
            if value in basis_coordinates:
                raise AssertionError("basis coordinate collision")
            basis_coordinates[value] = (i, j)
    if set(basis_coordinates) != set(kernel):
        raise AssertionError("basis does not span kernel")

    torsor_checks = {}
    for n in CARRIER:
        for base in fibers[n]:
            orbit = {add_vec(addition, base, k) for k in kernel}
            if orbit != set(fibers[n]) or len(orbit) != 9:
                raise AssertionError("torsor action failed")
        torsor_checks[str(n)] = {
            "size": 9,
            "free": True,
            "transitive": True,
            "elements": [list(v) for v in fibers[n]],
        }

    morphisms_by_pair: Dict[Tuple[int, int], Sequence[Vec3]] = {}
    for n in CARRIER:
        for m in CARRIER:
            witnesses = [a for a in vectors if op(addition, n, epsilon(addition, a)) == m]
            if len(witnesses) != 9:
                raise AssertionError("hom-set size changed")
            maps = set()
            base_images = set()
            base = fibers[n][0]
            for a in witnesses:
                image = tuple(add_vec(addition, v, a) for v in fibers[n])
                if set(image) != set(fibers[m]) or len(set(image)) != 9:
                    raise AssertionError("transport is not a bijection")
                if not all(
                    add_vec(addition, add_vec(addition, v, k), a)
                    == add_vec(addition, add_vec(addition, v, a), k)
                    for v in fibers[n] for k in kernel
                ):
                    raise AssertionError("transport is not equivariant")
                maps.add(image)
                base_images.add(add_vec(addition, base, a))
            if len(maps) != 9 or base_images != set(fibers[m]):
                raise AssertionError("translations do not exhaust equivariant maps")
            morphisms_by_pair[(n, m)] = witnesses

    # Independently verify composition and inverses.
    inverse_vector = {}
    for a in vectors:
        candidates = [b for b in vectors if add_vec(addition, a, b) == zero]
        if len(candidates) != 1:
            raise AssertionError("vector inverse is not unique")
        inverse_vector[a] = candidates[0]
    for n in CARRIER:
        for m in CARRIER:
            for ell in CARRIER:
                for a in morphisms_by_pair[(n, m)]:
                    for b in morphisms_by_pair[(m, ell)]:
                        if add_vec(addition, a, b) not in morphisms_by_pair[(n, ell)]:
                            raise AssertionError("composition escaped hom-set")
                for a in morphisms_by_pair[(n, m)]:
                    if inverse_vector[a] not in morphisms_by_pair[(m, n)]:
                        raise AssertionError("inverse escaped reverse hom-set")

    transport = {
        "carrier_group": rows(addition),
        "vector_group_order": 27,
        "construction_policy": "externally declared: form X^3, use componentwise selected group law, and define epsilon(a,b,c)=(a+b)+c",
        "augmentation": "epsilon(a,b,c)=(a+b)+c in the seed-atlas-selected identity-0 group law",
        "augmentation_surjective": True,
        "augmentation_homomorphism": True,
        "fiber_sizes": {str(n): len(fibers[n]) for n in CARRIER},
        "kernel": {
            "size": 9,
            "elements": [list(v) for v in kernel],
            "element_order_counts": {str(k): order_profile[k] for k in sorted(order_profile)},
            "basis_from_primary_seed_residue": list(basis_p),
            "second_basis_vector": list(basis_q),
            "second_basis_selection_rule": "lexicographically first computed kernel vector outside the cyclic subgroup generated by the primary-seed residue",
            "basis_coordinate_certificate": [
                {"vector": list(v), "coordinates": list(basis_coordinates[v])}
                for v in sorted(basis_coordinates)
            ],
            "post_verification_name": "C3 x C3",
        },
        "fibers_as_kernel_torsors": torsor_checks,
        "objects": 3,
        "morphisms": 81,
        "morphisms_per_ordered_object_pair": 9,
        "connected_components": 1,
        "automorphisms_per_object": 9,
        "total_automorphisms": 27,
        "hom_sets": {
            f"{n}->{m}": [list(a) for a in morphisms_by_pair[(n, m)]]
            for n in CARRIER for m in CARRIER
        },
        "composition": "tau_b after tau_a = tau_(a+b)",
        "inverse": "inverse(tau_a)=tau_(-a)",
        "identity": "tau_(0,0,0)",
        "full_equivariant_equivalence_claim": (
            "the nine translations from F_n to F_m are exactly all K-equivariant "
            "bijections of the constructed K-torsors"
        ),
        "ordinary_groupoid_equivalence": {
            "connected": True,
            "automorphism_group_at_each_object": "C3 x C3",
            "equivalent_one_object_groupoid": "B(C3 x C3)",
            "external_hott_interpretation": "a groupoid realization may be interpreted as a 1-type only after separately supplied HoTT/Rezk machinery",
        },
    }

    reversible_residues = Counter(tuple(value % 3 for value in row_codes(t)) for t in reversible)
    exact6_residues = Counter(tuple(value % 3 for value in row_codes(t)) for t in exact6)
    permutation_shell = set(PERMS)
    if set(reversible_residues) != permutation_shell or set(exact6_residues) != permutation_shell:
        raise AssertionError("mod-three image shell changed")
    if set(reversible_residues.values()) != {36}:
        raise AssertionError("reversible residue multiplicity changed")
    expected_exact6_by_order = {1: 12, 2: 20, 3: 27}
    for residue, count in exact6_residues.items():
        if count != expected_exact6_by_order[p_order(residue)]:
            raise AssertionError("exact-six residue multiplicity changed")
    if not all(epsilon(addition, residue) == 0 for residue in permutation_shell):
        raise AssertionError("permutation shell escaped zero fiber")
    bridge = {
        "integer_affine_plane": "x+y+z=39",
        "mod3_reduction": "(x,y,z) |-> (x mod 3,y mod 3,z mod 3)",
        "reason_zero_fiber": "39 mod 3 = 0",
        "zero_fiber_size": 9,
        "reversible_image_set": [list(v) for v in sorted(permutation_shell)],
        "reversible_image_description": "the six permutations of (0,1,2) inside F_0",
        "reversible_multiplicity_per_residue": 36,
        "exact6_multiplicity_by_final_column_order": {
            "identity_order_1": 12,
            "each_transposition_order_2": 20,
            "each_three_cycle_order_3": 27,
        },
        "exact6_residue_counts": {
            "".join(str(x) for x in residue): exact6_residues[residue]
            for residue in sorted(exact6_residues)
        },
        "primary_seed_integer_row_codes": list(row_codes(SEED)),
        "primary_seed_residue": list(basis_p),
        "primary_seed_residue_is_kernel_basis_vector": True,
        "identity": (
            "row-code reduction modulo 3 equals the final ternary digit of each row, "
            "hence equals the final permutation column of a reversible table"
        ),
    }

    return {
        "RESULT_SEED_CLOSURE.json": closure,
        "RESULT_REVERSIBLE_AFFINE_FIBER.json": reversible_result,
        "RESULT_EXACT6_CLASSIFICATION.json": exact_result,
        "RESULT_V077_RELABELING_GROUPOID.json": v077_groupoid,
        "RESULT_SEED_DERIVED_TERNARY_GROUP.json": group,
        "RESULT_TERNARY_FIBER_TRANSPORT_GROUPOID.json": transport,
        "RESULT_ROW_CODE_MOD3_BRIDGE.json": bridge,
    }


def expected_svg(transport: dict, bridge: dict) -> str:
    sizes = transport["fiber_sizes"]
    per_pair = transport["morphisms_per_ordered_object_pair"]
    total = transport["morphisms"]
    objects = transport["objects"]
    loops = transport["automorphisms_per_object"]
    automorphism_group = transport["ordinary_groupoid_equivalence"]["automorphism_group_at_each_object"]
    reversible_count = len(bridge["reversible_image_set"]) * bridge["reversible_multiplicity_per_residue"]
    exact_counts = bridge["exact6_multiplicity_by_final_column_order"]
    row_codes_text = ",".join(map(str, bridge["primary_seed_integer_row_codes"]))
    residue_text = ",".join(map(str, bridge["primary_seed_residue"]))
    second_basis_text = ",".join(map(str, transport["kernel"]["second_basis_vector"]))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="820" viewBox="0 0 1400 820">
<rect width="1400" height="820" fill="white"/>
<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#333"/></marker></defs>
<text x="700" y="55" text-anchor="middle" font-family="Arial" font-size="34" font-weight="bold">Audit-Hardened Ternary Fiber Transport Groupoid</text>
<text x="700" y="92" text-anchor="middle" font-family="Arial" font-size="20">{objects} fiber objects · {per_pair} transports per ordered pair · {total} morphisms · {loops} loops per object ({automorphism_group})</text>
<line x1="350" y1="270" x2="645" y2="270" stroke="#333" stroke-width="3" marker-end="url(#arrow)"/><line x1="650" y1="300" x2="355" y2="300" stroke="#333" stroke-width="3" marker-end="url(#arrow)"/>
<line x1="755" y1="270" x2="1050" y2="270" stroke="#333" stroke-width="3" marker-end="url(#arrow)"/><line x1="1050" y1="300" x2="755" y2="300" stroke="#333" stroke-width="3" marker-end="url(#arrow)"/>
<path d="M 335 210 C 500 100, 900 100, 1065 210" fill="none" stroke="#333" stroke-width="3" marker-end="url(#arrow)"/><path d="M 1065 350 C 900 470, 500 470, 335 350" fill="none" stroke="#333" stroke-width="3" marker-end="url(#arrow)"/>
<circle cx="280" cy="285" r="105" fill="#e9f2ff" stroke="#315f9c" stroke-width="4"/><circle cx="700" cy="285" r="105" fill="#eaf8ed" stroke="#3a7d44" stroke-width="4"/><circle cx="1120" cy="285" r="105" fill="#f3ebfb" stroke="#76529c" stroke-width="4"/>
<text x="280" y="273" text-anchor="middle" font-family="Arial" font-size="38" font-weight="bold">F₀</text><text x="280" y="310" text-anchor="middle" font-family="Arial" font-size="20">{sizes["0"]} points</text><text x="280" y="338" text-anchor="middle" font-family="Arial" font-size="18">K-torsor</text>
<text x="700" y="273" text-anchor="middle" font-family="Arial" font-size="38" font-weight="bold">F₁</text><text x="700" y="310" text-anchor="middle" font-family="Arial" font-size="20">{sizes["1"]} points</text><text x="700" y="338" text-anchor="middle" font-family="Arial" font-size="18">K-torsor</text>
<text x="1120" y="273" text-anchor="middle" font-family="Arial" font-size="38" font-weight="bold">F₂</text><text x="1120" y="310" text-anchor="middle" font-family="Arial" font-size="20">{sizes["2"]} points</text><text x="1120" y="338" text-anchor="middle" font-family="Arial" font-size="18">K-torsor</text>
<text x="490" y="252" text-anchor="middle" font-family="Arial" font-size="18">{per_pair} translations each way</text><text x="910" y="252" text-anchor="middle" font-family="Arial" font-size="18">{per_pair} translations each way</text>
<text x="700" y="150" text-anchor="middle" font-family="Arial" font-size="18">{per_pair} translations each way</text>
<rect x="150" y="500" width="1100" height="235" rx="24" fill="#fafafa" stroke="#666" stroke-width="2"/>
<text x="700" y="545" text-anchor="middle" font-family="Arial" font-size="26" font-weight="bold">Bridge from the v0.77.0 row-code plane</text>
<text x="700" y="590" text-anchor="middle" font-family="Arial" font-size="23">x + y + z = 39  →  reduction modulo 3  →  F₀</text>
<text x="700" y="630" text-anchor="middle" font-family="Arial" font-size="20">{reversible_count} reversible tables map uniformly onto {len(bridge["reversible_image_set"])} residues: {bridge["reversible_multiplicity_per_residue"]} each.</text>
<text x="700" y="665" text-anchor="middle" font-family="Arial" font-size="20">Exact-six multiplicities: identity {exact_counts["identity_order_1"]}; each transposition {exact_counts["each_transposition_order_2"]}; each 3-cycle {exact_counts["each_three_cycle_order_3"]}.</text>
<text x="700" y="704" text-anchor="middle" font-family="Arial" font-size="20">201/122/010: ({row_codes_text}) mod 3 = ({residue_text}); deterministic second basis vector = ({second_basis_text}).</text>
<text x="700" y="785" text-anchor="middle" font-family="Arial" font-size="17">The computed ordinary groupoid is equivalent to B({automorphism_group}); univalence remains an external HoTT interpretation.</text>
</svg>'''


def verify_manifest(results: Path, filename: str, exact_files: set[str] | None = None) -> None:
    manifest_path = results / filename
    manifest = read_json(manifest_path)
    if manifest.get("manifest_excludes_itself") is not True:
        raise AssertionError(f"{filename} must exclude itself")
    if manifest.get("release") != RELEASE:
        raise AssertionError(f"{filename} release identifier mismatch")
    files = manifest.get("files")
    if not isinstance(files, dict):
        raise AssertionError(f"{filename} file map missing")
    if exact_files is not None and set(files) != exact_files:
        raise AssertionError(
            f"{filename} file set mismatch: missing={sorted(exact_files-set(files))}, extra={sorted(set(files)-exact_files)}"
        )
    enforce_exact_root = filename == "RELEASE_MANIFEST.json" or not (results / "RELEASE_MANIFEST.json").is_file()
    if enforce_exact_root:
        expected_actual = set(files)
        actual_entries = []
        for entry in results.iterdir():
            if entry.name == filename:
                continue
            if entry.is_symlink() or not entry.is_file():
                raise AssertionError(f"{filename} rejects non-regular root entry: {entry.name}")
            actual_entries.append(entry.name)
        if set(actual_entries) != expected_actual:
            raise AssertionError(
                f"{filename} does not cover exact root entries: missing={sorted(expected_actual-set(actual_entries))}, extra={sorted(set(actual_entries)-expected_actual)}"
            )
    for listed, metadata in files.items():
        path = results / listed
        if not path.is_file():
            raise AssertionError(f"{filename} lists missing file: {listed}")
        if set(metadata) != {"bytes", "sha256"}:
            raise AssertionError(f"{filename} metadata fields mismatch for {listed}")
        if path.stat().st_size != metadata["bytes"] or sha256_file(path) != metadata["sha256"]:
            raise AssertionError(f"{filename} hash mismatch: {listed}")
    if filename == "RELEASE_MANIFEST.json":
        if manifest.get("layout") != "flat root":
            raise AssertionError("release layout declaration mismatch")
        if manifest.get("file_count_excluding_manifest") != len(files):
            raise AssertionError("release file count mismatch")


def verify(results: Path, lineage: bool = True) -> None:
    missing = [name for name in [*RESULT_FILES, *GENERATED_FILES, "RUN_MANIFEST.json"] if not (results / name).is_file()]
    if missing:
        raise AssertionError(f"required files missing: {sorted(set(missing))}")

    depths, cumulative, depth5_witnesses = independent_minimal_depths()
    lineage_records = load_and_verify_lineage(results, depths, full=lineage)
    expected = build_expected_results(depths, cumulative, lineage_records)

    for filename, expected_payload in expected.items():
        actual_payload = read_json(results / filename)
        assert_json_equal(filename, actual_payload, expected_payload)

    actual_svg = (results / "FIG_TERNARY_FIBER_TRANSPORT.svg").read_text(encoding="utf-8")
    canonical_svg = expected_svg(
        expected["RESULT_TERNARY_FIBER_TRANSPORT_GROUPOID.json"],
        expected["RESULT_ROW_CODE_MOD3_BRIDGE.json"],
    )
    if actual_svg != canonical_svg:
        raise AssertionError("FIG_TERNARY_FIBER_TRANSPORT.svg is not the canonical data-derived diagram")

    verify_manifest(results, "RUN_MANIFEST.json", exact_files=GENERATED_FILES)
    if (results / "RELEASE_MANIFEST.json").is_file():
        verify_manifest(results, "RELEASE_MANIFEST.json")

    print("independent verifier: PASS")
    print("all seven result JSON objects match independent canonical reconstructions")
    depth5_rows = ", ".join(rows(table) for table in sorted(depth5_witnesses, key=table_string))
    print(f"all 19,683 minimum seed depths independently reconstructed; depth-five witnesses found for {depth5_rows}")
    print(f"lineage witness replay: {'full 19,683-record audit' if lineage else 'compact theorem-embedded audit'}")
    print("3 selected group laws; 3 fibers of 9 points; 81 transport morphisms")
    print("216 reversible; 126 exact-six; row-code and mod-3 bridge verified")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", default="results")
    parser.add_argument("--compact", action="store_true", help="skip replay of every lineage composition witness")
    args = parser.parse_args()
    verify(Path(args.results), lineage=not args.compact)


if __name__ == "__main__":
    main()
