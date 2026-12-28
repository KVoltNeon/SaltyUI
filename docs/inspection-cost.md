# Inspection cost on a ten-node panel

Run `python -B tools/bench/inspection.py` from the repository root with BLOOD 0.0.25 on PATH. On Windows with the [sibling toolchain](toolchain.md), use

```powershell
python -B tools/bench/inspection.py --blood ../SaltyUI-references/blood-0.0.25/bin/blood.exe
```

The [runner](../tools/bench/inspection.py) copies the package manifest, current sources, native providers and [fixture](../tools/bench/inspection.blood.in) into a temporary folder under `build/`, then builds one release executable. Both modes rebuild a 420 by 420 DIP playback panel with a formatted caption and logical ID, switch, checkbox, slider, icon action and buttons. A frame includes `begin_at`, tree construction, mount and commit. The fixture advances the clock by 16 ms per frame with reduced motion enabled. It uses the windowless text estimates.

Six paired rounds alternate which mode runs first. Each mode creates a fresh frame, warms it for 64 commits and measures 4,096 more. After each block the probe checks scene and accessibility counts and expects zero snapshot nodes with recording disabled or ten with recording enabled. The snapshot row measures 4,096 repeated captures of the last enabled frame including disposal. It excludes JSON serialization.

## Local observation

Windows 11 build 26300 x64, BLOOD 0.0.25 (#02fef4fd), release with `BLOOD_CPU=x86-64`. The staged input SHA-256 was `cc4591f43b15f6f2f0c0eb36414e166b4f8223bd579b3d75185b04cb1a1f4315`. Both modes produced 26 scene commands and eight accessibility entries. Each row reports the median of six sample means per operation. Ranges show the fastest and slowest sample means.

| Operation | Median ns | Range ns | Heap allocations | Allocated bytes |
| --- | ---: | ---: | ---: | ---: |
| Frame with inspection disabled | 10,751.6 | 10,090.5 to 11,851.0 | 73 | 30,536 |
| Frame with inspection enabled | 9,649.0 | 9,238.3 to 10,381.3 | 74 | 30,600 |
| Snapshot of enabled frame | 777.2 | 618.6 to 968.4 | 2 | 3,144 |

Recording added one allocation and 64 bytes per warmed frame in this run. The timing ranges overlap, so this run leaves the direction of the timing effect unresolved. BLOOD heap counters track allocation traffic. Retained memory, cold startup, native presentation, input latency and the cost of disabled code relative to a build without inspection remain unmeasured.
