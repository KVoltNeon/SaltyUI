# SaltyUI 0.3.0 control and motion refinements

This intermediate unsigned build in `build/rc-0.3.0-refined` predates the [release validation](release-candidate-0.3.0.md). The [first candidate](candidate-0.3.md) and its native desktop results remain separate. This build adds several behaviors to ordinary controls without asking an application to run timers. [Wheel results and limitations](wheel-latency.md) · [Public controls](view.md) · [Fields and lists](pickers.md) · [Animation](motion.md)

![Gallery with the measured search action, appearance switches, pin, slider and spring preview](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/refined/gallery-940x700-1.png)

[Original Gallery](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/gallery-before.png) · [Earlier candidate](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/gallery.png) · [Dark](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/refined/gallery-940x700-2.png) · [Dialog](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/refined/gallery-940x700-5.png) · [360 DIPs](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/refined/gallery-360x700-1.png) · [768 DIPs](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/refined/gallery-768x700-1.png) · [1280 DIPs](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/refined/gallery-1280x700-4.png) · [Atlas search](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/refined/atlas-popup-final.png)

## Changes developers get by default

- Icon buttons present a delayed hint above the final scene. A labelled icon button collapses to that treatment when the caption no longer fits. Direct and keyed controls share measured placement, stable activation, persistent selection and hidden-label support.
- The switch stretches its thumb inward during hover and press. It reverses with the existing spring. Checks compress on press. A slider keeps its drag geometry while the thumb and rail show interaction. Page keys move ten steps. A formatted string can supply units to accessibility clients.
- Tabs move the underline in the coordinate system of the current measured strip. The ends move at different rates with bounded stretch. The active panel and selection change immediately. A resized strip stays attached during travel.
- Text fields have a focus halo, marked-text underline and an invalid state. Lists distinguish pointer, keyboard and committed selection. Only visible rows participate. The [packaged starter](../tests/consumer/starter.blood.in) replaces its manual label lookup, icon positioning and separate picker calls with one `Frame.dropdown`.
- The frame checks the stationary pointer after reflow. It corrects a changed hit or focus scope before committing the scene. The correction is bounded to one extra layout per measurement pass. Application events are never replayed during that pass. A popup keeps its own focus cue while the background remains visible.
- Stock colors change together across a change of theme surface. Independent color tweens on the old and new palettes made the caption nearly disappear between frames 10 and 12 in the first recording. The corrected render preserves the label while geometric animation continues. This rule does not alter custom color tracks.
- Input-relative scalar animation accepts the event clock. Stepped timelines schedule the next exact edge, including stagger and reverse traversal. [Managed clock tests](../tests/render/animation_tests.blood) include retargeting between paints and a stale clock. [Step tests](../tests/render/stepped_tests.blood) exercise integer rounding, overflow, rest and reduction.

## What the pinned source changed

These are implementation observations and independent SaltyUI tests. No additional upstream feature is classified as verified. The existing [paired clock fixtures](../tools/comparison/animation/README.md) have a narrower scope.

| Implementation inspected | Decision and remaining difference |
| --- | --- |
| Rune [switch](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/controls/switch.rs#L173), [action skin](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/controls/actions/skin.rs#L40), [slider tests](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/controls/slider_tests.rs#L92) | Draw press, grip and selection details inside a stable hit area. Use inexpensive shape commands for depth. The [control tests](../tests/control_polish_tests.blood) check geometry, access states, contrast and warmed allocations. Mixed values, complete RTL dragging and native assistive value setting remain gaps. |
| Rune [tooltip tests](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-headless/src/tooltip_tests.rs#L31) and GPUI [tooltip lifecycle](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/elements/interactivity/tooltip.rs#L11) | Wait on one deadline, cancel on leave, warm a neighboring trigger and support keyboard focus. Test the [final paint order and dismissal](../tests/feedback_tests.blood). A hint is noninteractive. Interactive hover cards and a semantic described-by relation remain open. |
| Rune [scene edge motion](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-motion/src/scene/layout.rs#L202) and [interruption tests](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-motion/src/scene/phase_tests.rs#L172) | Test a [reversible, parent-relative tab indicator](../tests/tab_motion_tests.blood). General motion across different parents, retained subtree exits and sparse scene storage remain outside this implementation. |
| GPUI [retargeting](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/elements/animation.rs#L294), [step deadlines](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/elements/animation.rs#L441) and [next-frame hit testing](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/window.rs#L4393) | Sample velocity at the event time, sleep across holds and resolve changed hits before presentation. SaltyUI uses integer split products and a bounded search on overflow. GPUI also supports shared repeat epochs and per-animation rate caps. |
| BloodUI [pointer revalidation](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/window.blood#L403), [overlay tests](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/elements_extra_tests.blood#L193), [tabs](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/registry/default/tabs/tabs.blood#L41) and [input](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/registry/default/input/input.blood#L127) | Retain the pointer across layout, check press identity, stage hints after siblings, separate selected and focused states and expose invalid fields. BloodUI keeps an ordered hit stack. SaltyUI resolves the topmost target and publishes a flat semantic snapshot. |
| GPUI [uniform rows](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/elements/uniform_list.rs#L418) and Rune [combobox](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-headless/src/combobox/mod.rs#L489) | Keep scroll math precise before converting local row coordinates. Confirm keyboard reveal after wheeling and Page navigation over disabled rows in the [picker tests](../tests/picker_tests.blood). No fuzzy ranking or multiselect behavior is claimed. |

## Validation and artifacts

Windows 11 x64 build 26200, 96 DPI, BLOOD 0.0.25 and LLVM 23.1.6. The focused runner checked and linted the source, passed 139 BLOOD tests with no skips or refusals and built all eight demo entry points. Four large-copy advisories remain for WidgetStyle, WidgetTheme, BoxMotion and TintMotion. After applying the scoped focus cue to Atlas, its 11 tests passed again and the executable and archive were rebuilt. The ten Python wheel tests passed. The local consumer verifier extracted the current starter, tested and built it, rejected bad inputs and completed a simulated update and rollback.

The [offscreen driver](../tools/premium/offscreen.py) uses a staged copy without the desktop and services translation units. It renders native Direct2D commands and DirectWrite text to WIC bitmaps at 96 DPI. Its H.264 clips in `build/offscreen` use 195 simulated samples at 60 fps each. These verify rendered poses and reversals. They cannot measure hardware frame pacing. The native desktop attempt and its calibration failure are recorded in [wheel latency](wheel-latency.md). Full integration, fresh native GUI coverage, physical high refresh, live CJK input, screen readers, mixed DPI and other platforms remain open for this revision.

~~~powershell
python -B tools/check_changed.py --paths src/animation.blood src/picker.blood src/feedback.blood src/widgets.blood src/timeline.blood src/replay.blood examples/data.blood examples/motion.blood tests/editor_caret_tests.blood --no-gui --run
python -B tools/release/verify.py
python -B tools/premium/offscreen.py --movie
python -B tools/premium/offscreen.py --atlas --movie
./tools/windows_gui.ps1
$dist = Split-Path -Parent (Split-Path -Parent (Get-Command blood.exe).Source)
python -B tools/release/package.py --windows $dist --output build/rc-0.3.0-refined
~~~

| File | SHA-256 |
| --- | --- |
| SaltyUI-Demos-v0.3.0-windows-x64.zip | `b7703ee546ecd1407d904976a0a5e0601d6249e3150dff8a3105d88f857eda70` |
| SaltyUI-Starter-v0.3.0.zip | `722a3cebed1ed9a08be80d0b7a52c8e58c7bcdc0fb0f003cb91a47644b3410e6` |
| SaltyUI-v0.3.0.tar | `f6cc02ab75d24dcd7c1d647abeb566a3be90b615026f42d3cdf05670c5f61f3c` |

No files were tagged, signed, published or sent upstream.
