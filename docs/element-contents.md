# Boxless groups

Use `.contents()` to keep a group name and text style while its children take
individual slots in the surrounding layout. For example, the last tag and the
Add button can wrap onto the same line.

```blood
let tags = col().named("tags").contents().font(14.0,500).color(0x286555ff)
    .child(text("Amber").named("amber").w(80.0).h(24.0))
    .child(text("Blue").named("blue").w(80.0).h(24.0))
    .child(text("Pine").named("pine").w(80.0).h(24.0))
let line = toolbar().gap(8.0).padding(10.0,6.0)
    .child(move tags).child(text("Add").w(80.0).h(24.0).on_press(7,"Add tag"))
```

At 220 DIPs wide, Amber and Blue occupy the first line. Pine and Add occupy
the second. The path to Blue remains `f.path(["tags","blue"])` even when
you switch to `.contents(false)` and restore the column. Nested names remain
scoped. Children may override the inherited caption font and color.

The surrounding row, column, grid, toolbar, overlay or scrolling column
allocates the slots. Its spacing, alignment and clipping apply. The wrapper
has no separate size, padding, fill, border, clip, press target or tab stop.
Put actions on its children. Use a container for the wrapper and place text,
icons, embedded controls and scroll panes inside it. The root keeps its box.
Closing a boxless group with `.shown(false)` removes the entire branch
immediately. Use a boxed disclosure for an animated entrance or exit.

Inspection reports the union of allocated child rectangles. Empty groups
have zero size at the parent's origin. Gaps remain available for other
input. Explicit group roles keep their label and clipped bounds in SaltyUI's
flat accessibility list. Group names alone do not create spoken labels.
The union describes layout slots during child motion and sticky scrolling.
It does not follow each child's paint transform.

## Reproduce the checks

Run `blood test tests/element_contents_tests.blood` with BLOOD 0.0.30.
The Windows headless checks cover wrapping, removal and restoration, grid
placement, scroll clipping, inherited styles, scoped keys, tab and pointer
targets, stale press cancellation and rollback. The wrapping case uses
Rune `4db55851`, `crates/rune/src/runtime/tests/contents.rs`, with an
80 DIP trailing sibling. The 220 DIP case measured group bounds of
`(10, 6, 168, 56)`, `(10, 6, 80, 24)` and `(0, 0, 0, 0)` for three, one
and zero chips in both headless runtimes. Native accessibility hierarchy,
platform rendering and wrapped text field growth are outside this check.
