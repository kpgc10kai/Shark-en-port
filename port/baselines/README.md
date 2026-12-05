# Known profiles

These baselines are derived from real boot images and compared with the values
used by the existing Shark-en engines.

| Baseline | Kernel | boot.img SHA-256 | Result |
| --- | --- | --- | --- |
| `k61157-op12.json` | `6.1.157-android14-11-o-g3d5d51510424` | `CF905E0F435E0049FF0438960D105F93AC8D63E3FB68A730E0F76C32A9978401` | sites + data symbols match |
| `k61258-g925a.json` | `6.12.58-android16-6-g925a103d123c-ab15898589-4k` | `15A9DE8B7912E06D935880EF1A9CF568CC385595394B07DE03F594A5E45FBBC2` | full profile match |
| `k61269-g242.json` | `6.12.69-android16-6-g242e1a07f878-ab15865446-4k` | `1B097649CA8FB62DC474ADF25FF2A3993B4C3298766EE2C09DB632884535A13A` | full profile match |

The OnePlus 12 baseline omits `k_itimer_it`: the engine uses `0x80` while the
embedded BTF reports `0x78`. This is a known engine-side override, not a
derivation error.
