# Seed-Atlas Group-Law Selection Theorem

Let `T` be the complete binary-operation atlas generated from the primary table
`201/122/010` and the two projections by pointwise primary-seed composition.
The computation verifies

```text
|T| = 19,683
```

and independently reconstructs the minimum seed depth of every member.

Apply the explicitly declared predicate:

```text
unique two-sided identity,
associativity,
two-sided inverse for every carrier element.
```

Exactly three generated tables satisfy it:

```text
012/120/201   identity 0
201/012/120   identity 1
120/201/012   identity 2.
```

All are commutative, occur at minimum seed depth four, and are carrier
relabelings of one another. Selecting the identity-zero coordinate
representative yields

```text
a(x,y)=012/120/201.
```

The generated atlas also contains

```text
z(x,y)=000/000/000   minimum depth 4
n(x,y)=000/222/111   minimum depth 3.
```

Only after these equations and lineages are verified is `(X,a,0,n)` named the
cyclic group of order three.

The seed-generated claim concerns membership and lineage in `T`. The group
predicate and the identity-zero selection convention are explicit external
rules, not claimed autonomous inventions of the seed.

As an analytic cross-check, the number of labeled presentations is

```text
3! / |Aut(C3)| = 6/2 = 3.
```
