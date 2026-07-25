# Row-Code Reduction Bridge

Every reversible ternary table has row-code vector

```text
E(w)=(x,y,z)
```

satisfying

```text
x+y+z=39.
```

Reduction modulo three therefore gives

```text
E(w) mod 3 in F_0,
```

because `39 mod 3=0` for the selected ternary augmentation.

The residue of a base-three row code is its final digit. Thus `E(w) mod 3` is
exactly the final column of `w`. For a reversible table this column is a
permutation of `(0,1,2)`. Consequently the 216 reversible tables map onto the
six-point permutation shell inside the nine-point fiber `F_0`, with
multiplicity 36 at every shell point.

For the 126 exact-order-six tables, the multiplicity is determined by the order
of the final permutation column:

```text
order 1: 12
order 2: 20 for each transposition
order 3: 27 for each three-cycle.
```

The counts have direct checks. With an identity final column, the first two
columns must contain one transposition and one three-cycle:

```text
2·3·2=12.
```

With an order-two final column, at least one of the first two columns must have
order three:

```text
6^2-4^2=20.
```

With an order-three final column, at least one of the first two columns must
have order two:

```text
6^2-3^2=27.
```

The primary seed satisfies

```text
E(201/122/010)=(19,17,3),
E(201/122/010) mod 3=(1,2,0),
```

which is the first vector in the deterministic kernel coordinate certificate.
