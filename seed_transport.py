#!/usr/bin/env python3
"""Youvan.ai v1.0.0: certified ternary ontogenesis capstone engine.

The seed layer begins with the primary seed 201/122/010 and the binary
projections. It regenerates the complete binary atlas. An explicitly declared
finite search grammar then selects the three group laws of order three, chooses
the identity-0 coordinate representative, and instantiates a separately declared
affine-fiber transport construction. The release distinguishes generated data
from externally specified search and construction rules.

No third-party packages are required.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Sequence, Tuple

Table = Tuple[int, ...]
Perm = Tuple[int, int, int]
Vec3 = Tuple[int, int, int]

RELEASE = "youvan-ai-v1.0.0-certified-ternary-ontogenesis"
SEED_ROWS = ("201", "122", "010")
SEED: Table = tuple(int(ch) for row in SEED_ROWS for ch in row)
X_PROJ: Table = tuple(a for a in range(3) for _b in range(3))
Y_PROJ: Table = tuple(b for _a in range(3) for b in range(3))
PERMS: Tuple[Perm, ...] = tuple(itertools.permutations(range(3)))
CARRIER = (0, 1, 2)


def table_string(t: Table) -> str:
    return "".join(str(v) for v in t)


def row_slash(t: Table) -> str:
    s = table_string(t)
    return f"{s[:3]}/{s[3:6]}/{s[6:]}"


def seed_compose(left: Table, right: Table) -> Table:
    """Pointwise primary-seed composition w(left,right)."""
    return tuple(SEED[3 * x + y] for x, y in zip(left, right))


def all_tables() -> Iterable[Table]:
    return itertools.product(CARRIER, repeat=9)


def find_depth5_witness(target: Table, universe: Sequence[Table]) -> Tuple[Table, Table]:
    """Find a seed-composition witness without quadratic scanning."""
    n = len(universe)
    all_mask = (1 << n) - 1
    value_masks = [[0, 0, 0] for _ in range(9)]
    for j, table in enumerate(universe):
        bit = 1 << j
        for i, value in enumerate(table):
            value_masks[i][value] |= bit

    allowed_masks: Dict[Tuple[int, int], int] = {}
    for i in range(9):
        for left_value in CARRIER:
            mask = 0
            for right_value in CARRIER:
                if SEED[3 * left_value + right_value] == target[i]:
                    mask |= value_masks[i][right_value]
            allowed_masks[(i, left_value)] = mask

    for left in universe:
        candidates = all_mask
        for i, value in enumerate(left):
            candidates &= allowed_masks[(i, value)]
            if not candidates:
                break
        if candidates:
            least_bit = candidates & -candidates
            right_index = least_bit.bit_length() - 1
            right = universe[right_index]
            if seed_compose(left, right) != target:
                raise AssertionError("invalid bit-mask witness")
            return left, right
    raise RuntimeError(f"no depth-five witness for {row_slash(target)}")


def generate_seed_closure() -> Tuple[Dict[Table, dict], List[int]]:
    records: Dict[Table, dict] = {
        X_PROJ: {"depth": 0, "kind": "projection_x"},
        Y_PROJ: {"depth": 0, "kind": "projection_y"},
    }
    cumulative = [2]

    for depth in range(1, 5):
        previous = list(records)
        for left in previous:
            for right in previous:
                child = seed_compose(left, right)
                if child not in records:
                    records[child] = {
                        "depth": depth,
                        "kind": "seed_compose",
                        "left": table_string(left),
                        "right": table_string(right),
                    }
        cumulative.append(len(records))

    previous = list(records)
    missing = [table for table in all_tables() if table not in records]
    for target in missing:
        left, right = find_depth5_witness(target, previous)
        records[target] = {
            "depth": 5,
            "kind": "seed_compose",
            "left": table_string(left),
            "right": table_string(right),
        }
    cumulative.append(len(records))

    expected = [2, 6, 38, 1256, 19681, 19683]
    if cumulative != expected:
        raise AssertionError(f"unexpected closure counts: {cumulative}")
    return records, cumulative


def op(t: Table, x: int, y: int) -> int:
    return t[3 * x + y]


def identity_elements(t: Table) -> List[int]:
    return [
        e for e in CARRIER
        if all(op(t, e, x) == x and op(t, x, e) == x for x in CARRIER)
    ]


def is_associative(t: Table) -> bool:
    return all(
        op(t, op(t, x, y), z) == op(t, x, op(t, y, z))
        for x in CARRIER for y in CARRIER for z in CARRIER
    )


def has_two_sided_inverses(t: Table, identity: int) -> bool:
    return all(
        any(op(t, x, y) == identity and op(t, y, x) == identity for y in CARRIER)
        for x in CARRIER
    )


def is_commutative(t: Table) -> bool:
    return all(op(t, x, y) == op(t, y, x) for x in CARRIER for y in CARRIER)


def discover_group_laws(records: Mapping[Table, dict]) -> List[dict]:
    found: List[dict] = []
    for table in records:
        identities = identity_elements(table)
        if len(identities) != 1:
            continue
        identity = identities[0]
        if not is_associative(table) or not has_two_sided_inverses(table, identity):
            continue
        found.append({
            "table": table,
            "table_rows": row_slash(table),
            "identity": identity,
            "commutative": is_commutative(table),
            "seed_depth": records[table]["depth"],
            "lineage_record": records[table],
        })
    found.sort(key=lambda item: item["identity"])
    if len(found) != 3:
        raise AssertionError(f"expected three group laws, found {len(found)}")
    if not all(item["commutative"] for item in found):
        raise AssertionError("group law of order three unexpectedly noncommutative")
    if {item["identity"] for item in found} != {0, 1, 2}:
        raise AssertionError("group-law identities do not cover the carrier")
    return found


def inverse_table(addition: Table, identity: int) -> Table:
    inverses: Dict[int, int] = {}
    for x in CARRIER:
        candidates = [
            y for y in CARRIER
            if op(addition, x, y) == identity and op(addition, y, x) == identity
        ]
        if len(candidates) != 1:
            raise AssertionError("inverse is not unique")
        inverses[x] = candidates[0]
    return tuple(inverses[x] for x in CARRIER for _y in CARRIER)


def constant_table(value: int) -> Table:
    return (value,) * 9


def add3(addition: Table, x: int, y: int) -> int:
    return op(addition, x, y)


def vec_add(addition: Table, u: Vec3, v: Vec3) -> Vec3:
    return tuple(add3(addition, a, b) for a, b in zip(u, v))  # type: ignore[return-value]


def epsilon(addition: Table, v: Vec3) -> int:
    return add3(addition, add3(addition, v[0], v[1]), v[2])


def scalar_multiple(addition: Table, k: int, v: Vec3, zero: Vec3) -> Vec3:
    out = zero
    for _ in range(k):
        out = vec_add(addition, out, v)
    return out


def permutation_order(p: Perm) -> int:
    current: Perm = (0, 1, 2)
    for order in range(1, 7):
        current = tuple(p[current[i]] for i in CARRIER)
        if current == (0, 1, 2):
            return order
    raise AssertionError("not a permutation")


def columns(t: Table) -> Tuple[Perm, Perm, Perm]:
    return (
        (t[0], t[3], t[6]),
        (t[1], t[4], t[7]),
        (t[2], t[5], t[8]),
    )


def is_reversible(t: Table) -> bool:
    return all(tuple(sorted(col)) == CARRIER for col in columns(t))


def gate_order(t: Table) -> int:
    return math.lcm(*(permutation_order(col) for col in columns(t)))


def row_codes(t: Table) -> Vec3:
    return tuple(9 * t[3 * r] + 3 * t[3 * r + 1] + t[3 * r + 2] for r in CARRIER)  # type: ignore[return-value]


def inverse_perm(p: Perm) -> Perm:
    out = [0, 0, 0]
    for old, new in enumerate(p):
        out[new] = old
    return tuple(out)  # type: ignore[return-value]


def relabel(t: Table, sigma: Perm) -> Table:
    inv = inverse_perm(sigma)
    return tuple(
        sigma[t[3 * inv[x] + inv[y]]]
        for x in CARRIER for y in CARRIER
    )


def analyze_v077(records: Mapping[Table, dict]) -> Tuple[dict, dict, dict]:
    """Retain and reverify the full v0.77.0 finite theorem layer."""
    reversible = sorted((t for t in records if is_reversible(t)), key=table_string)
    order_counts = Counter(gate_order(t) for t in reversible)
    exact6 = [t for t in reversible if gate_order(t) == 6]

    layer_counts: Counter[str] = Counter()
    exact_records: List[dict] = []
    for t in exact6:
        orders = tuple(permutation_order(c) for c in columns(t))
        layer = {
            (1, 2, 3): "ITC",
            (2, 2, 3): "TTC",
            (2, 3, 3): "TCC",
        }[tuple(sorted(orders))]
        layer_counts[layer] += 1
        coords = row_codes(t)
        if sum(coords) != 39:
            raise AssertionError("reversible seed escaped x+y+z=39")
        exact_records.append({
            "table": row_slash(t),
            "table_flat": table_string(t),
            "seed_depth": records[t]["depth"],
            "column_orders": list(orders),
            "layer": layer,
            "row_codes": list(coords),
            "augmentation": sum(coords),
            "row_codes_mod3": [value % 3 for value in coords],
        })

    if len(reversible) != 216 or len(exact6) != 126:
        raise AssertionError("v0.77 count mismatch")
    if order_counts != Counter({6: 126, 2: 63, 3: 26, 1: 1}):
        raise AssertionError(f"order partition mismatch: {order_counts}")
    if layer_counts != Counter({"TTC": 54, "ITC": 36, "TCC": 36}):
        raise AssertionError(f"layer mismatch: {layer_counts}")

    exact_set = set(exact6)
    unseen = set(exact6)
    components: List[dict] = []
    while unseen:
        representative = min(unseen, key=table_string)
        orbit = {relabel(representative, sigma) for sigma in PERMS}
        if not orbit <= exact_set:
            raise AssertionError("exact-six family not closed under relabeling")
        stabilizer = [sigma for sigma in PERMS if relabel(representative, sigma) == representative]
        components.append({
            "representative": row_slash(representative),
            "representative_flat": table_string(representative),
            "orbit_size": len(orbit),
            "stabilizer_size": len(stabilizer),
            "stabilizer": [list(sigma) for sigma in stabilizer],
            "automorphism_group": "trivial" if len(stabilizer) == 1 else "C2",
            "members": sorted(row_slash(t) for t in orbit),
        })
        unseen -= orbit

    components.sort(key=lambda item: item["representative_flat"])
    orbit_size_counts = Counter(item["orbit_size"] for item in components)
    automorphism_component_counts = Counter(item["automorphism_group"] for item in components)
    if orbit_size_counts != Counter({6: 20, 3: 2}):
        raise AssertionError("orbit partition mismatch")
    if automorphism_component_counts != Counter({"trivial": 20, "C2": 2}):
        raise AssertionError("automorphism-group partition mismatch")

    witness_hist = Counter()
    total_morphisms = 0
    for source in exact6:
        for target in exact6:
            witness_count = sum(1 for sigma in PERMS if relabel(source, sigma) == target)
            witness_hist[witness_count] += 1
            total_morphisms += witness_count
    if total_morphisms != 126 * 6:
        raise AssertionError("action-groupoid morphism count mismatch")

    reversible_result = {
        "carrier": list(CARRIER),
        "primary_seed": "201/122/010",
        "reversible_seed_count": len(reversible),
        "gate_exact_order_counts": {str(k): order_counts[k] for k in sorted(order_counts)},
        "all_row_code_augmentations_equal": 39,
        "affine_fiber_equation": "x+y+z=39",
        "affine_basepoint": [13, 13, 13],
        "primary_seed_row_codes": list(row_codes(SEED)),
        "primary_seed_gate_order": gate_order(SEED),
    }
    exact_result = {
        "exact_order_six_count": len(exact6),
        "other_than_primary_seed": len(exact6) - 1,
        "layer_counts": dict(sorted(layer_counts.items())),
        "records": exact_records,
    }
    groupoid_result = {
        "finite_model_kind": "ordinary S3 action groupoid",
        "objects": len(exact6),
        "acting_group": "S3",
        "acting_group_order": 6,
        "morphisms": total_morphisms,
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
    return reversible_result, exact_result, groupoid_result


def analyze_ternary_transport(records: Mapping[Table, dict]) -> Tuple[dict, dict, dict]:
    group_laws = discover_group_laws(records)
    selected = next(item for item in group_laws if item["identity"] == 0)
    addition: Table = selected["table"]
    identity = 0
    zero_table = constant_table(identity)
    neg_table = inverse_table(addition, identity)

    if zero_table not in records or neg_table not in records:
        raise AssertionError("derived zero or inverse table lacks seed lineage")

    group_result = {
        "provenance_boundary": {
            "seed_generated": (
                "the complete 19,683-table binary atlas and the lineage certificate for every table"
            ),
            "externally_specified_search_predicate": [
                "unique two-sided identity",
                "associativity",
                "two-sided inverse for every carrier element",
            ],
            "externally_specified_selection_convention": (
                "choose the satisfying table whose two-sided identity has carrier label 0"
            ),
            "nonclaim": (
                "the group predicate, X^3 construction, augmentation, torsor structure, and HoTT interpretation are not claimed to be autonomously generated by the seed"
            ),
        },
        "discovery_policy": (
            "externally specified exhaustive search of the seed-generated 19,683-table atlas for binary tables "
            "satisfying unique two-sided identity, associativity, and two-sided inverses"
        ),
        "group_law_count": len(group_laws),
        "all_group_laws": [
            {
                "table": item["table_rows"],
                "identity": item["identity"],
                "commutative": item["commutative"],
                "seed_depth": item["seed_depth"],
                "lineage_record": item["lineage_record"],
            }
            for item in group_laws
        ],
        "selected_coordinate_representative": {
            "selection_rule": "the generated group law whose two-sided identity is carrier label 0",
            "table": row_slash(addition),
            "identity": identity,
            "seed_depth": records[addition]["depth"],
            "lineage_record": records[addition],
        },
        "derived_constant_zero_table": {
            "table": row_slash(zero_table),
            "seed_depth": records[zero_table]["depth"],
            "lineage_record": records[zero_table],
        },
        "derived_inverse_of_first_argument_table": {
            "table": row_slash(neg_table),
            "seed_depth": records[neg_table]["depth"],
            "lineage_record": records[neg_table],
        },
        "verified_laws": {
            "associative": is_associative(addition),
            "commutative": is_commutative(addition),
            "two_sided_identity": identity,
            "two_sided_inverses": has_two_sided_inverses(addition, identity),
        },
        "post_verification_name": "cyclic group C3 / additive F3 carrier",
    }

    vectors: Tuple[Vec3, ...] = tuple(itertools.product(CARRIER, repeat=3))
    zero_vec: Vec3 = (identity, identity, identity)
    fibers: Dict[int, Tuple[Vec3, ...]] = {
        n: tuple(v for v in vectors if epsilon(addition, v) == n)
        for n in CARRIER
    }
    if any(len(fibers[n]) != 9 for n in CARRIER):
        raise AssertionError("fiber sizes are not 9")

    # Verify epsilon is a surjective homomorphism.
    if not all(
        epsilon(addition, vec_add(addition, u, v))
        == add3(addition, epsilon(addition, u), epsilon(addition, v))
        for u in vectors for v in vectors
    ):
        raise AssertionError("epsilon homomorphism failed")
    if {epsilon(addition, v) for v in vectors} != set(CARRIER):
        raise AssertionError("epsilon is not surjective")

    kernel = fibers[identity]
    if zero_vec not in kernel:
        raise AssertionError("zero vector absent from kernel")

    # Construct a deterministic C3 x C3 coordinate certificate for the kernel.
    # Under the externally declared row-code encoding and modulo-three bridge,
    # the primary seed determines p. q is selected by a declared exhaustive rule
    # from the computed kernel rather than injected as a mathematical constant.
    basis_p: Vec3 = tuple(value % 3 for value in row_codes(SEED))  # type: ignore[assignment]
    if basis_p != (1, 2, 0):
        raise AssertionError("unexpected primary-seed row-code residue")
    if basis_p not in kernel:
        raise AssertionError("primary-seed residue is not in the kernel")

    cyclic_p = {scalar_multiple(addition, i, basis_p, zero_vec) for i in CARRIER}
    basis_q_candidates = [q for q in sorted(kernel) if q not in cyclic_p]
    if not basis_q_candidates:
        raise AssertionError("no independent second kernel generator")
    basis_q: Vec3 = basis_q_candidates[0]
    basis_coordinates: Dict[Vec3, Tuple[int, int]] = {}
    for i in CARRIER:
        for j in CARRIER:
            value = vec_add(
                addition,
                scalar_multiple(addition, i, basis_p, zero_vec),
                scalar_multiple(addition, j, basis_q, zero_vec),
            )
            if value in basis_coordinates:
                raise AssertionError("kernel basis coordinates collided")
            basis_coordinates[value] = (i, j)
    if set(basis_coordinates) != set(kernel):
        raise AssertionError("kernel basis does not span kernel")

    element_orders = Counter()
    for k in kernel:
        current = zero_vec
        for order in range(1, 4):
            current = vec_add(addition, current, k)
            if current == zero_vec:
                element_orders[order] += 1
                break
        else:
            raise AssertionError("kernel element order exceeds 3")
    if element_orders != Counter({3: 8, 1: 1}):
        raise AssertionError(f"unexpected kernel order profile: {element_orders}")

    # K acts freely and transitively on each fiber.
    torsor_checks = {}
    for n in CARRIER:
        fiber = fibers[n]
        for base in fiber:
            orbit = {vec_add(addition, base, k) for k in kernel}
            if orbit != set(fiber):
                raise AssertionError("kernel action is not transitive")
            if len(orbit) != len(kernel):
                raise AssertionError("kernel action is not free")
        torsor_checks[str(n)] = {
            "size": len(fiber),
            "free": True,
            "transitive": True,
            "elements": [list(v) for v in fiber],
        }

    # Translation equivalences between fibers.
    morphisms_by_pair: Dict[Tuple[int, int], List[Vec3]] = {}
    for n in CARRIER:
        for m in CARRIER:
            witnesses = [
                a for a in vectors
                if add3(addition, n, epsilon(addition, a)) == m
            ]
            if len(witnesses) != 9:
                raise AssertionError("expected nine transport witnesses per ordered pair")
            morphisms_by_pair[(n, m)] = witnesses
            seen_maps = set()
            base = fibers[n][0]
            base_images = set()
            for a in witnesses:
                image = tuple(vec_add(addition, v, a) for v in fibers[n])
                if set(image) != set(fibers[m]) or len(set(image)) != 9:
                    raise AssertionError("translation is not a bijection of fibers")
                # Equivariance under kernel addition.
                if not all(
                    vec_add(addition, vec_add(addition, v, k), a)
                    == vec_add(addition, vec_add(addition, v, a), k)
                    for v in fibers[n] for k in kernel
                ):
                    raise AssertionError("translation is not K-equivariant")
                seen_maps.add(image)
                base_images.add(vec_add(addition, base, a))
            if len(seen_maps) != 9 or base_images != set(fibers[m]):
                raise AssertionError("translations do not exhaust K-equivariant torsor maps")

    total_morphisms = sum(len(v) for v in morphisms_by_pair.values())
    if total_morphisms != 81:
        raise AssertionError("transport groupoid morphism count mismatch")

    # Composition and inverses are vector addition and vector inverse.
    inverse_vector: Dict[Vec3, Vec3] = {}
    for a in vectors:
        candidates = [b for b in vectors if vec_add(addition, a, b) == zero_vec]
        if len(candidates) != 1:
            raise AssertionError("vector inverse is not unique")
        inverse_vector[a] = candidates[0]

    for n in CARRIER:
        for m in CARRIER:
            for ell in CARRIER:
                for a in morphisms_by_pair[(n, m)]:
                    for b in morphisms_by_pair[(m, ell)]:
                        composite = vec_add(addition, a, b)
                        if composite not in morphisms_by_pair[(n, ell)]:
                            raise AssertionError("transport composition escaped hom-set")
                for a in morphisms_by_pair[(n, m)]:
                    if inverse_vector[a] not in morphisms_by_pair[(m, n)]:
                        raise AssertionError("transport inverse escaped reverse hom-set")

    transport_result = {
        "carrier_group": row_slash(addition),
        "vector_group_order": len(vectors),
        "construction_policy": (
            "externally declared: form X^3, use componentwise selected group law, and define epsilon(a,b,c)=(a+b)+c"
        ),
        "augmentation": "epsilon(a,b,c)=(a+b)+c in the seed-atlas-selected identity-0 group law",
        "augmentation_surjective": True,
        "augmentation_homomorphism": True,
        "fiber_sizes": {str(n): len(fibers[n]) for n in CARRIER},
        "kernel": {
            "size": len(kernel),
            "elements": [list(v) for v in kernel],
            "element_order_counts": {str(k): element_orders[k] for k in sorted(element_orders)},
            "basis_from_primary_seed_residue": list(basis_p),
            "second_basis_vector": list(basis_q),
            "second_basis_selection_rule": (
                "lexicographically first computed kernel vector outside the cyclic subgroup generated by the primary-seed residue"
            ),
            "basis_coordinate_certificate": [
                {"vector": list(v), "coordinates": list(basis_coordinates[v])}
                for v in sorted(basis_coordinates)
            ],
            "post_verification_name": "C3 x C3",
        },
        "fibers_as_kernel_torsors": torsor_checks,
        "objects": 3,
        "morphisms": total_morphisms,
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

    # Bridge the integer row-code plane from v0.77.0 to the finite ternary fiber.
    reversible = [t for t in records if is_reversible(t)]
    exact6 = [t for t in reversible if gate_order(t) == 6]
    reversible_residues = Counter(tuple(value % 3 for value in row_codes(t)) for t in reversible)
    exact6_residues = Counter(tuple(value % 3 for value in row_codes(t)) for t in exact6)
    permutation_shell = set(PERMS)
    if set(reversible_residues) != permutation_shell:
        raise AssertionError("reversible residues are not exactly the permutation shell")
    if set(exact6_residues) != permutation_shell:
        raise AssertionError("exact-six residues are not exactly the permutation shell")
    if set(reversible_residues.values()) != {36}:
        raise AssertionError("reversible residue multiplicities are not uniform")
    expected_exact6_by_column_order = {1: 12, 2: 20, 3: 27}
    for residue, count in exact6_residues.items():
        order = permutation_order(residue)
        if count != expected_exact6_by_column_order[order]:
            raise AssertionError("exact-six residue multiplicity does not match column order")
    if not all(epsilon(addition, residue) == 0 for residue in permutation_shell):
        raise AssertionError("permutation shell not contained in zero fiber")

    primary_residue = tuple(value % 3 for value in row_codes(SEED))
    bridge_result = {
        "integer_affine_plane": "x+y+z=39",
        "mod3_reduction": "(x,y,z) |-> (x mod 3,y mod 3,z mod 3)",
        "reason_zero_fiber": "39 mod 3 = 0",
        "zero_fiber_size": len(kernel),
        "reversible_image_set": [list(v) for v in sorted(permutation_shell)],
        "reversible_image_description": "the six permutations of (0,1,2) inside F_0",
        "reversible_multiplicity_per_residue": 36,
        "exact6_multiplicity_by_final_column_order": {
            "identity_order_1": 12,
            "each_transposition_order_2": 20,
            "each_three_cycle_order_3": 27
        },
        "exact6_residue_counts": {
            "".join(str(x) for x in residue): exact6_residues[residue]
            for residue in sorted(exact6_residues)
        },
        "primary_seed_integer_row_codes": list(row_codes(SEED)),
        "primary_seed_residue": list(primary_residue),
        "primary_seed_residue_is_kernel_basis_vector": primary_residue == basis_p,
        "identity": (
            "row-code reduction modulo 3 equals the final ternary digit of each row, "
            "hence equals the final permutation column of a reversible table"
        ),
    }
    return group_result, transport_result, bridge_result


def write_json(path: Path, obj: object) -> None:
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def write_transport_svg(path: Path, transport: dict, bridge: dict) -> None:
    """Write a deterministic diagram whose numerical text comes from result data."""
    sizes = transport["fiber_sizes"]
    per_pair = transport["morphisms_per_ordered_object_pair"]
    total = transport["morphisms"]
    objects = transport["objects"]
    loops = transport["automorphisms_per_object"]
    automorphism_group = transport["ordinary_groupoid_equivalence"]["automorphism_group_at_each_object"]
    # The total reversible count follows from the reported image size and uniform multiplicity.
    reversible_count = len(bridge["reversible_image_set"]) * bridge["reversible_multiplicity_per_residue"]
    exact_counts = bridge["exact6_multiplicity_by_final_column_order"]
    row_codes_text = ",".join(map(str, bridge["primary_seed_integer_row_codes"]))
    residue_text = ",".join(map(str, bridge["primary_seed_residue"]))
    second_basis_text = ",".join(map(str, transport["kernel"]["second_basis_vector"]))

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="820" viewBox="0 0 1400 820">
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
    path.write_text(svg, encoding="utf-8")


def prepare_output_directory(output_dir: Path) -> None:
    """Require a dedicated empty directory so stale or hidden artifacts cannot enter a run."""
    if output_dir.exists():
        if output_dir.is_symlink() or not output_dir.is_dir():
            raise ValueError(f"output path is not a real directory: {output_dir}")
        entries = list(output_dir.iterdir())
        if entries:
            raise ValueError(
                f"output directory must be empty; remove {len(entries)} existing entr{'y' if len(entries) == 1 else 'ies'}: {output_dir}"
            )
    else:
        output_dir.mkdir(parents=True)


def run(output_dir: Path) -> dict:
    prepare_output_directory(output_dir)
    records, cumulative = generate_seed_closure()
    reversible, exact6, v077_groupoid = analyze_v077(records)
    group, transport, bridge = analyze_ternary_transport(records)

    closure = {
        "primary_seed": "201/122/010",
        "generators": ["x", "y"],
        "recurrence": "T(d+1)=T(d) union {w(f,g): f,g in T(d)}",
        "cumulative_counts_depth_0_through_5": cumulative,
        "new_counts_depth_0_through_5": [
            cumulative[0],
            *[cumulative[i] - cumulative[i - 1] for i in range(1, len(cumulative))],
        ],
        "complete_binary_atlas": len(records) == 3 ** 9,
    }

    outputs = {
        "RESULT_SEED_CLOSURE.json": closure,
        "RESULT_REVERSIBLE_AFFINE_FIBER.json": reversible,
        "RESULT_EXACT6_CLASSIFICATION.json": exact6,
        "RESULT_V077_RELABELING_GROUPOID.json": v077_groupoid,
        "RESULT_SEED_DERIVED_TERNARY_GROUP.json": group,
        "RESULT_TERNARY_FIBER_TRANSPORT_GROUPOID.json": transport,
        "RESULT_ROW_CODE_MOD3_BRIDGE.json": bridge,
    }
    for filename, payload in outputs.items():
        write_json(output_dir / filename, payload)

    lineage_records = []
    for table, record in sorted(records.items(), key=lambda item: table_string(item[0])):
        lineage_records.append({
            "table": table_string(table),
            "table_rows": row_slash(table),
            **record,
        })
    write_json(output_dir / "BINARY_ATLAS_LINEAGE_CERTIFICATE.json", {
        "schema": "youvan-ai.binary-lineage.v1",
        "primary_seed": "201/122/010",
        "record_count": len(lineage_records),
        "records": lineage_records,
    })

    write_transport_svg(output_dir / "FIG_TERNARY_FIBER_TRANSPORT.svg", transport, bridge)

    generated = sorted(p for p in output_dir.iterdir() if p.is_file())
    manifest = {
        "release": RELEASE,
        "manifest_excludes_itself": True,
        "files": {
            p.name: {"bytes": p.stat().st_size, "sha256": sha256_file(p)}
            for p in generated if p.name != "RUN_MANIFEST.json"
        },
    }
    write_json(output_dir / "RUN_MANIFEST.json", manifest)
    return {
        "closure": closure,
        "reversible": reversible,
        "exact6": exact6,
        "v077_groupoid": v077_groupoid,
        "group": group,
        "transport": transport,
        "bridge": bridge,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="results", help="empty result directory")
    args = parser.parse_args()
    result = run(Path(args.output))
    print("Youvan.ai v1.0.0 certified ternary ontogenesis: PASS")
    print("seed closure:", result["closure"]["cumulative_counts_depth_0_through_5"])
    print("generated group laws:", result["group"]["group_law_count"])
    print("selected law:", result["group"]["selected_coordinate_representative"]["table"])
    print("fiber sizes:", result["transport"]["fiber_sizes"])
    print("transport morphisms:", result["transport"]["morphisms"])
    print("automorphism group:", result["transport"]["ordinary_groupoid_equivalence"]["automorphism_group_at_each_object"])


if __name__ == "__main__":
    main()
