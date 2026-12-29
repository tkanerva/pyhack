"""Artifacts: the port of src/artifact.c.

PLAN-EQUIPMENT phase 0 (the ledger truth): this module is the home
for src/artifact.c (76 functions, 2843 lines, per
nethack_index/symbols/artifact.json); the functions themselves land
in phase G1 (the generated 34-row table from include/artilist.h and
the predicates), G2 (the combat: artifact_hit / Mb_hit) and G3 (the
invoke + disclosure + touch family).  Until then every unported
function carries a verified SKIP row below, so the to-do list is
greppable instead of remembered.  The artifact_data.py half of the
home lands in phase G1.

Already ported (stand-ins, re-grounded in phase G1), so no row:
``confers_luck`` (core.attrib, artifact.c 525-533; the artifact arm
is dead) and ``permapoisoned`` (core.weapon, artifact.c 2835-2840;
the Grimtooth arm is dead).  Item.oartifact exists and is always 0.

The save / restore pair (save_artifacts 118-128, restore_artifacts
132-146) waits for PLAN-STATE save-format, not phase G1, so its two
rows carry that token.

SKIP rows (span verified against nethack_index/symbols/artifact.json):

SKIP: artifact.c 86-107 -- needs artifacts -- the artifact table loader (phase G1)
SKIP: artifact.c 110-116 -- needs artifacts -- the artifact table init (phase G1)
SKIP: artifact.c 118-128 -- needs save-format -- the artifact save / restore half (PLAN-STATE save-format)
SKIP: artifact.c 132-146 -- needs save-format -- the artifact save / restore half (PLAN-STATE save-format)
SKIP: artifact.c 150-156 -- needs artifacts -- the artifact name lookup (phase G1)
SKIP: artifact.c 171-309 -- needs artifacts -- the artifact maker (phase G1)
SKIP: artifact.c 311-319 -- needs artifacts -- the original-object disposal (phase G1)
SKIP: artifact.c 328-353 -- needs artifacts -- the artifact display name (phase G1)
SKIP: artifact.c 355-366 -- needs artifacts -- the artifact existence check (phase G1)
SKIP: artifact.c 370-405 -- needs artifacts -- the artifact existence / quest gate (phase G1)
SKIP: artifact.c 408-417 -- needs artifacts -- the found-artifact bookkeeping (phase G1)
SKIP: artifact.c 421-459 -- needs artifacts -- the artifact lookup by name (phase G1)
SKIP: artifact.c 461-471 -- needs artifacts -- the count of existing artifacts (phase G1)
SKIP: artifact.c 477-513 -- needs artifacts -- the artifact origin query (phase G1)
SKIP: artifact.c 515-522 -- needs artifacts -- the special-ability predicate (phase G1)
SKIP: artifact.c 536-550 -- needs artifacts -- the reflection predicate (phase G1)
SKIP: artifact.c 554-571 -- needs artifacts -- the shade-glare predicate (phase G1)
SKIP: artifact.c 574-623 -- needs artifacts -- the name restriction gate (phase G1)
SKIP: artifact.c 625-633 -- needs artifacts -- the attack predicate (phase G1)
SKIP: artifact.c 635-683 -- needs artifacts -- the defence predicate (phase G1)
SKIP: artifact.c 686-694 -- needs artifacts -- the carried-defence predicate (phase G1)
SKIP: artifact.c 697-709 -- needs artifacts -- the protection predicate (phase G1)
SKIP: artifact.c 715-893 -- needs artifacts -- the artifact intrinsic writer (phase G1; the props.artifact_properties hook)
SKIP: artifact.c 907-974 -- needs artifacts -- the touch gate (phase G1)
SKIP: artifact.c 978-990 -- needs artifacts -- the artifact immunity predicate (phase G1)
SKIP: artifact.c 992-1005 -- needs artifacts -- the bane applicability predicate (phase G1)
SKIP: artifact.c 1008-1060 -- needs artifacts -- the special-effect applicability predicate (phase G1)
SKIP: artifact.c 1064-1072 -- needs artifacts -- the special m2 predicate (phase G1)
SKIP: artifact.c 1075-1087 -- needs artifacts -- the special bonus predicate (phase G1)
SKIP: artifact.c 1090-1109 -- needs artifacts -- the special damage bonus predicate (phase G1)
SKIP: artifact.c 1112-1127 -- needs artifacts -- the discovery bookkeeping (phase G1)
SKIP: artifact.c 1130-1143 -- needs artifacts -- the undiscovered-artifact bookkeeping (phase G1)
SKIP: artifact.c 1146-1173 -- needs artifacts -- the discovery listing (phase G3)
SKIP: artifact.c 1176-1209 -- needs artifacts -- the artifact info dump (phase G3)
SKIP: artifact.c 1248-1434 -- needs artifacts -- the monster artifact-hit arm (phase G2)
SKIP: artifact.c 1446-1721 -- needs artifacts -- the artifact hit machine (phase G2)
SKIP: artifact.c 1726-1745 -- needs artifacts -- the invoke family (phase G3)
SKIP: artifact.c 1748-1759 -- needs artifacts -- the invoke family (phase G3)
SKIP: artifact.c 1761-1766 -- needs artifacts -- the invoke family (phase G3)
SKIP: artifact.c 1768-1777 -- needs artifacts -- the invoke family (phase G3)
SKIP: artifact.c 1779-1815 -- needs artifacts -- the invoke family (phase G3)
SKIP: artifact.c 1817-1835 -- needs artifacts -- the invoke family (phase G3)
SKIP: artifact.c 1837-1845 -- needs artifacts -- the invoke family (phase G3)
SKIP: artifact.c 1847-1864 -- needs artifacts -- the invoke family (phase G3)
SKIP: artifact.c 1866-1931 -- needs artifacts -- the invoke family (phase G3)
SKIP: artifact.c 1933-1960 -- needs artifacts -- the invoke family (phase G3)
SKIP: artifact.c 1962-2019 -- needs artifacts -- the invoke family (phase G3)
SKIP: artifact.c 2021-2037 -- needs artifacts -- the invoke family (phase G3)
SKIP: artifact.c 2039-2051 -- needs artifacts -- the invoke family (phase G3)
SKIP: artifact.c 2053-2086 -- needs artifacts -- the invoke family (phase G3)
SKIP: artifact.c 2090-2102 -- needs artifacts -- the invoke family (phase G3)
SKIP: artifact.c 2105-2128 -- needs artifacts -- the invoke family (phase G3)
SKIP: artifact.c 2130-2232 -- needs artifacts -- the invoke family (phase G3)
SKIP: artifact.c 2235-2260 -- needs artifacts -- the invoke family (phase G3)
SKIP: artifact.c 2263-2275 -- needs artifacts -- the artifact light half (phase G1)
SKIP: artifact.c 2278-2296 -- needs artifacts -- the artifact speech half (phase G1)
SKIP: artifact.c 2298-2305 -- needs artifacts -- the invprop predicate (phase G1)
SKIP: artifact.c 2308-2317 -- needs artifacts -- the artifact cost half (phase G1)
SKIP: artifact.c 2319-2341 -- needs artifacts -- the ability-to-adtyp map (phase G1)
SKIP: artifact.c 2343-2370 -- needs artifacts -- the ability-to-spfx map (phase G1)
SKIP: artifact.c 2375-2424 -- needs artifacts -- the what-gives query (phase G1)
SKIP: artifact.c 2426-2433 -- needs artifacts -- the artifact glow colour (phase G1)
SKIP: artifact.c 2441-2448 -- needs artifacts -- the artifact glow strength (phase G1)
SKIP: artifact.c 2450-2462 -- needs artifacts -- the artifact glow verb (phase G1)
SKIP: artifact.c 2465-2502 -- needs artifacts -- the Sting effect arm (phase G2)
SKIP: artifact.c 2507-2591 -- needs artifacts -- the touch family (phase G3)
SKIP: artifact.c 2597-2636 -- needs artifacts -- the touch family (phase G3)
SKIP: artifact.c 2639-2705 -- needs artifacts -- the touch family (phase G3)
SKIP: artifact.c 2707-2749 -- needs artifacts -- the magic-key trap-count helper (phase G2)
SKIP: artifact.c 2752-2770 -- needs artifacts -- the magic-key trap-warn helper (phase G2)
SKIP: artifact.c 2774-2786 -- needs artifacts -- the magic-key predicate (phase G1)
SKIP: artifact.c 2789-2803 -- needs artifacts -- the has-magic-key predicate (phase G1)
SKIP: artifact.c 2807-2813 -- needs artifacts -- the is-artifact predicate (phase G1)
SKIP: artifact.c 2820-2833 -- needs artifacts -- the artifact lookup by index (phase G1)
"""
