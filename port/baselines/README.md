# Known profiles

These baselines are derived from real boot images and compared with the values
used by the existing Shark-en engines.

| Baseline | Kernel | boot.img SHA-256 | Result |
| --- | --- | --- | --- |
| `k61157-op12.json` | `6.1.157-android14-11-o-g3d5d51510424` | `CF905E0F435E0049FF0438960D105F93AC8D63E3FB68A730E0F76C32A9978401` | sites + data symbols match |
| `k61157-pjd110.json` | `6.1.157-android14-11-o-ge6e1b4945763` | `1DE904CF91AC45AE1E90A0C711805AE769B97F5D992C1F3C251ED6F5B967224B` | full profile match to CPH2573 |
| `k61258-g925a.json` | `6.12.58-android16-6-g925a103d123c-ab15898589-4k` | `15A9DE8B7912E06D935880EF1A9CF568CC385595394B07DE03F594A5E45FBBC2` | full profile match |
| `k61269-g242.json` | `6.12.69-android16-6-g242e1a07f878-ab15865446-4k` | `1B097649CA8FB62DC474ADF25FF2A3993B4C3298766EE2C09DB632884535A13A` | full profile match |
| `k61269-cph2747-eu.json` | `6.12.69-android16-6-g242e1a07f878-ab15865446-4k` | `03FB9CFA5EDFADD5044B442D68CA906225F2733F2CE71045248843BB15943FDC` | full profile match (CPH2747 EU) |
| `k61269-g5fd.json` | `6.12.69-android16-6-g5fd39602326e-ab16372235-4k` | `E38045B1BDB0E51D71833206C848715CBC862F6FDC2039887CD7CD8248DA5A4F` | full profile match (CPH2745 / CPH2747) |
| `k61269-cph2841.json` | `6.12.69-android16-6-g5fd39602326e-ab16372235-4k` | `6D43217A9485D9DC7CBA9A3B8DBDA5327B03435AE3EF257FF39C44542B633E2E` | full profile match (Find X9 Ultra IN/MY) |
| `k61821-gf957.json` | `6.18.21-android17-5-gf957accaf563-ab15926176-4k` | `F45E54F07EA1A21ADB6A108010AC7B76B1D4F345A1F60FDA328704ED21C43F05` | full profile match |
| `k66118-gc4127.json` | `6.6.118-android15-8-gc4127a25dcf3-ab15863337-4k` | `7C893AAA2817F4EB28B5E92E1AA7FECA1947D7CAF71129834A0096CBAD7E001A` | full profile match |
| `k66118-cph2653.json` | `6.6.118-android15-8-gc4127a25dcf3-ab15863337-4k` | `1E22E97C72D0989F2540CAE386619D1A1B30F77FA1A8B773EA3529F58CD736C1` | full profile match (CPH2649 alias) |
| `k66118-cph2653-eu.json` | `6.6.118-android15-8-gc4127a25dcf3-ab15863337-4k` | `B83602958C464A6A344589CD41B1FCEEC49F8E1D2513E215AFCD003F93493BD4` | same Image SHA as GLO |
| `k66118-gb1422.json` | `6.6.118-android15-8-gb1422e39c313-abogki552867473-4k` | `18EE822EDEC1D76EE40CEC8C54906C40C64F5925A14A426A3FB4B1DC26ABE8F9` | full profile match |

The OnePlus 12 baseline omits `k_itimer_it`: the engine uses `0x80` while the
embedded BTF reports `0x78`. This is a known engine-side override, not a
derivation error.

K61821 has no embedded BTF. Its symbols and call sites are recovered from
kallsyms; `task_bytes` uses the engine default (5248 for the gf957 build).
