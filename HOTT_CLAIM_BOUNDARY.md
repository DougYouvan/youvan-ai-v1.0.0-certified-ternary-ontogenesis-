# HoTT Claim Boundary

## Machine-verified finite content

1. Complete closure of all 19,683 binary tables from `201/122/010`, `x`, and
   `y`.
2. Independent reconstruction of the minimum seed depth of every table.
3. Valid seed-composition lineage witnesses for all tables.
4. Exhaustive application of an explicitly declared group-law predicate,
   selecting exactly three group tables.
5. Selection and exact seed lineage of the identity-zero representative
   `012/120/201`.
6. Exact seed lineages for `000/000/000` and `000/222/111`.
7. All finite group equations on the three-element carrier.
8. The explicitly declared 27-vector componentwise construction and the
   verified surjective augmentation.
9. Three fibers of size nine and a kernel of size nine.
10. A deterministic two-generator coordinate certificate for the kernel, with
    one identity and eight order-three elements.
11. Free and transitive kernel action on each fiber.
12. Nine translation equivalences for each ordered fiber pair.
13. Exhaustion of all kernel-equivariant torsor equivalences by those
    translations.
14. Ordinary groupoid identities, composition, inverses, 81 morphisms,
    connectedness, and nine automorphisms per object.
15. The inherited 216 reversible and 126 exact-six table theorems.
16. The integer equation `x+y+z=39` and its finite reduction into `F_0`.
17. The exact-six final-column multiplicities `12`, `20`, and `27`.
18. The inherited exact-six relabeling structure as an ordinary `S3` action
    groupoid, with hom-sets and automorphism groups computed finitely.

## Precise ordinary-groupoid statement

Let `G` be the finite groupoid whose objects are the three structured
`K`-torsors `F_0,F_1,F_2`. The verified morphism presentation is

```text
Hom_G(F_n,F_m)
  ~= Sigma(a:V). n+epsilon(a)=m.
```

Each witness acts by translation `tau_a(v)=v+a`. This is a hom-set or morphism
witness statement in the ordinary finite groupoid. It is not yet a literal
identity-type statement.

## External HoTT interpretation

Given a separately supplied univalent or Rezk completion

```text
i : G -> G_hat,
```

one may interpret

```text
Id_G_hat(iF_n,iF_m) ~= Hom_G(F_n,F_m).
```

The resulting connected 1-type has loop group `C3 x C3` and is equivalent to
`B(C3 x C3)` in the appropriate external HoTT setting.

Python does not prove:

1. that every finite groupoid has been realized as a 1-type inside a particular
   formal system;
2. that the relevant universe or category of structured torsors is univalent;
3. the univalence axiom;
4. the computation and coherence laws of the univalence map.

## Important distinction

The computed morphisms are the nine **kernel-equivariant translations** between
any ordered pair of structured torsors. The underlying fibers are also bare
nine-element sets, between which there are `9!` bijections. The release does not
identify those two equivalence notions.

## Provenance distinction

The seed generates the complete binary table atlas. The group-law predicate,
identity-zero selection convention, `X^3` construction, augmentation, fiber and
torsor viewpoint, and HoTT completion are declared mathematical grammar. They
are used transparently and are not represented as autonomous seed discoveries.

## Machine-result naming rule

Machine-generated JSON uses `Hom` and `Aut` for ordinary groupoids. Identity
types and loop spaces appear only inside fields explicitly marked as conditional
on a separately supplied univalent or Rezk completion.
