# GPUI geometry reference

[geometry.rs.in](geometry.rs.in) is a reference fixture for the external [GPUI checkout](https://github.com/zed-industries/gpui/tree/ae352876787d0f3ec39592b7ba8fc6186eb4700e). It creates actual `Bounds<Pixels>` values using GPUI's constructors. The [recorded observations](../../../benchmarks/gpui-geometry.json) can be read without Rust or Cargo. Regenerating the observations requires the pinned GPUI source and its build tools.

Run from the SaltyUI root with the clean GPUI checkout in the sibling `SaltyUI-references/gpui` directory. To use another checkout add `--reference PATH`.

~~~powershell
python tools/comparison/gpui/geometry.py --check
~~~

Omit `--check` to regenerate the file. The script validates the revision from [upstream.lock.json](../../../upstream.lock.json), stages one ephemeral example in the external checkout, runs the locked Cargo release target without a window, then removes that example if its contents remain unchanged. The framework build does not run this script.

Run `cargo test --locked --release -j 3 -p gpui --lib geometry::tests::` in the external checkout. Under Windows x64, all three upstream tests passed. [The BLOOD cases](../../../tests/gpui_geometry_tests.blood) reproduce their assertions on pixel conversion, joining empty regions and intersection. This narrower test scope is tracked separately from the eight operations sampled by the corpus.

The input vectors are x, y, width and height in pixels. Rows use zero-based indices into `rects`. The outer iteration visits A in input order, with B varying fastest in the inner iteration. Each row contains actual return values of eight GPUI calls.

| Field | GPUI source and arguments |
| --- | --- |
| contains | [A.contains(B.origin)](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/geometry.rs#L1465) |
| intersect | [A.intersect(B)](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/geometry.rs#L1109) |
| intersects | [A.intersects(B)](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/geometry.rs#L931) |
| is_empty | [A.is_empty()](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/geometry.rs#L1621) |
| center | [A.center()](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/geometry.rs#L967) |
| right | [A.right()](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/geometry.rs#L1320) |
| bottom | [A.bottom()](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/geometry.rs#L1302) |
| union | [A.union(B)](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/geometry.rs#L1151) |

The 100 ordered pairs include identical, nested, partial, edge-touching, disjoint, negative-coordinate, zero-extent and negative-width cases. Centers can include half pixels. The four unary results repeat for each B. The fixture does not cover arbitrary floating-point values, other units, nonfinite coordinates or all GPUI geometry operations.
