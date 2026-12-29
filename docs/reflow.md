# Reveals in a measured layout

Keep the wrapper and its child declared through both states. A column or stack measures the open child at the available width. It allocates the visible fraction of that height and the adjoining gap. A fixed `length` on the wrapper sets its expanded track size. Use a fixed length in a row for a horizontal drawer.

```blood
let details = salty.View.stack("details", [
    salty.View.body("description","Use the controls below to adjust this item."),
    salty.View.button("reset","Reset")
])
let page = salty.View.stack("page", [
    salty.View.button("show","Details").identified("trigger"),
    salty.View.reveal("panel",open,move details,.{},"trigger"),
    salty.View.button("next","Continue")
],.{ gap: 12.0 })
let _ = f.mount(page)
```

The first presentation of an open track starts expanded. Subsequent changes sample the keyed presence once per paint, including when an ancestor measures a stack inside a column. Reversing starts from the current pose. Reduced motion settles the whole track immediately. An empty closed track adds zero height and zero extra spacing. A standalone `Frame.content_height` reports settled dimensions. A root reveal or a flexible row reveal uses its assigned box for the transition.

The child keeps its expanded dimensions behind the moving clip. Pointer hits respect the clip. Open controls join keyboard navigation immediately. Closing removes targets, actions and accessibility entries on the same paint. Give the trigger an explicit ID and pass it as the final argument to restore focus when a descendant held it. The [Vesper queue](../examples/library.blood) switches from a measured column to a fixed-width drawer at 760 DIPs.

## Reproduce

Run `blood test tests/reflow_tests.blood tests/binding_tests.blood tests/authoring_tests.blood examples/library.blood` with BLOOD 0.0.26. The controlled clock checks sibling movement, entry, exit, interruption, pointer clipping, focus restoration, measured ancestors and reduced motion. On Windows x64 with LLVM, FFmpeg and BLOOD on PATH, capture the software-rendered queue at 96 DPI.

```powershell
python -B tools/premium/offscreen.py --app examples/library.blood --factory "Library {}" --scene reflow --width 1120 --height 800 --times-ms 0 200 240 280 400 500 540 620 720 --click 200 450 728 --click 500 788 728 --watch play --max-step 230
python -B tools/premium/offscreen.py --app examples/library.blood --factory "Library {}" --scene reflow --width 360 --height 800 --times-ms 0 200 240 280 400 500 540 620 720 --click 200 318 427 --click 500 318 768 --watch play --max-step 280
```

Inspect the images and geometry reports in `build/offscreen`. At 1120 DIPs the player centers as the queue leaves. At 360 DIPs the queue reveals vertically below the playback controls. The final frame returns to the original layout.

## Reference scope

Rune Kit's [collapsible](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/containers/collapsible.rs) and [accordion](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/containers/accordion.rs) place keyed content beneath a header. Their [disclosure tests](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/containers/collapsible_tests.rs) informed the focus and input cases. The local tests exercise SaltyUI geometry and interaction. Accordion arrow navigation, platform disclosure roles and matched Rune timing remain outside this comparison.
