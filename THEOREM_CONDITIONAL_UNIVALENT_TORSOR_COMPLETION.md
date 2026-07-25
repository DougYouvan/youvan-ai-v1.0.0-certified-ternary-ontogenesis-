# Conditional Univalent Torsor Completion

The finite precursor is an ordinary groupoid `G` with structured `K`-torsor
objects

```text
F_0, F_1, F_2
```

and all their `K`-equivariant translation equivalences. Its verified morphism
presentation is

```text
Hom_G(F_n,F_m)
  ~= Sigma(a:V). n+epsilon(a)=m.
```

Every witness acts as `tau_a(v)=v+a`, with

```text
tau_b o tau_a = tau_(a+b),
inverse(tau_a)=tau_(-a).
```

The ordinary finite groupoid is connected and has isotropy

```text
Aut_G(F_n) ~= K ~= C3 x C3.
```

Hence it is equivalent, as an ordinary groupoid, to

```text
B(C3 x C3).
```

Conditionally assume, as external HoTT structure, a univalent or Rezk completion

```text
i : G -> G_hat.
```

Then the structured equivalences may be interpreted as identities:

```text
Id_G_hat(iF_n,iF_m) ~= Hom_G(F_n,F_m).
```

The resulting 1-type is connected with loop group `C3 x C3`.

This does not assert that the nine translations are all equivalences between
the underlying bare sets. Each fiber has nine points and therefore `9!` bare
bijections. The exact identity interpretation concerns the structured torsors
and depends on the external univalent completion.
