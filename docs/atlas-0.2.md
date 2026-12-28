# Atlas input measurements for 0.2.0

The question was how long a user waits for a visible response when saving or scrolling through the [same photo library](../tools/premium/README.md). The release test uses lower p95 for both discrete inputs than both references, sustained scrolling within 1% of the 144 Hz display rate and zero intervals of 50 ms or longer. This measures one Windows workload.

| Metric | SaltyUI adaptive | Rune | GPUI |
| --- | ---: | ---: | ---: |
| Click median / p95, ms | 6.903 / 11.264 | 9.941 / 14.501 | 13.463 / 16.367 |
| Wheel median / p95, ms | 7.620 / 9.536 | 8.437 / 9.751 | 9.009 / 16.451 |
| Visible scroll changes/s, median trial | 143.954 | 143.927 | 127.932 |
| Continuous interval p95 / max, ms | 7.321 / 7.635 | 7.247 / 7.514 | 13.830 / 14.211 |
| Intervals ≥50 ms | 0 | 0 | 0 |
| Photos visible, median / max, ms | 120.928 / 1852.366 | 93.908 / 204.495 | 506.252 / 703.493 |
| Private / working set, median MiB | 86.520 / 67.043 | 190.012 / 137.105 | 92.359 / 66.562 |
| Idle CPU, median % of one core | 0 | 0 | 0 |

SaltyUI had lower observed p95 for both discrete actions. The 0.215 ms wheel margin over Rune is small enough to vary across runs. Sustained throughput was effectively tied with Rune, which showed slightly tighter continuous intervals and faster startup. GPUI used slightly less working set. SaltyUI's first launch took 1852.366 ms and reached hardware at 1994.826 ms. That observation remains in the sample. The fifth GPUI round needed one retry when the expected pixels did not appear.

## Reproduce

Windows 11 build 26300, Ryzen 9 7940HS, RTX 4060 Laptop, driver 32.0.16.1088, 2560 × 1440, 96 DPI, BLOOD 0.0.25, x86-64. Use the [pinned reference builds](../tools/premium/README.md) and a visible desktop, then run the following commands in order.

~~~powershell
$env:BLOOD_CPU = 'x86-64'
./build.ps1
./tools/windows_gui.ps1
python -B tools/premium/compare.py --apps adaptive rune gpui --rounds 5 --pairs 6 --idle 2
python -B tools/premium/frames/scroll.py --apps adaptive rune gpui --rounds 3 --pairs 40
~~~

The [input samples](../benchmarks/windows-atlas-0.2.json) cover five fresh processes per client, rotating launch order, with 60 clicks and 60 wheel events each. The [continuous samples](../benchmarks/windows-scroll-0.2.json) cover another 240 changes per client. The harness posts messages, then measures visible desktop pixels. The fixtures disable motion and repeat the same images. Physical input latency, general animation throughput, GPU presentation timestamps and large image working sets are outside this test.

Both files record the parent HEAD `56adb66` while the 0.2.0 changes were in the working tree. The implementation is committed in `acb9d80`. The measured Atlas GUI executable has SHA-256 `1a288a24884494a4c52c1e30bd3303d39bd29f8cc93a49cf844ba36a46bc3618`. Reference and JPEG hashes are in both files.
