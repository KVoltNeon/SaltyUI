# Visual review of the local 0.4.0 candidate

**Hold the release.** Six VM diagnostics reproduced defects in the working tree based on `7c993e9`. The [later local candidate](engineering/rune-study/changes.md) adds regression tests and fixes for all six. The original reproduction steps below describe the earlier behavior. The diagnostics asserted the faulty behavior. Their passing results confirmed the bugs.

## Recreate the six failures

The original review used the pre-fix working sources based on `7c993e9` and BLOOD 0.0.25. The report, images and isolated probes were local to `build/visual-audit/`. On the current [BLOOD 0.0.27](toolchain.md) checkout, run the [regression tests](engineering/rune-study/changes.md) instead. For example, button 32 is already present in the picker fixture. Use a focused frame for keyboard tests, dispatch events and redraw with `draw_at` in nanoseconds. Sizes are client DIPs.

1. **Clicks pass through a closing picker.** In [picker tests](../tests/picker_tests.blood), add button 32 at (48, 50, 110, 32) immediately before `f.picker` in `PickerProbe.view`. Draw `picker_probe(true)` at 0, show it at 1 ms and settle at 201 ms. Dispatch Escape, draw again at 201 and 231 ms, then press and release at (55, 57). The opaque popup still covers that point but `leaks` rises to one. Dispatch directly because `picker_input` advances 200 ms. Keep the [popup hit shield](../src/picker.blood#L477) until the last visible frame, then confirm one ordinary click works.
2. **Focus returns without a ring.** In [reflow tests](../tests/reflow_tests.blood), enable reduced motion, draw the open stack with `disclosure_at`, focus field 59, redraw and collapse. Focus and the accessibility flag return to `expand`, with no pending animation. Only a second draw at the same time paints the 2 DIP focus stroke. Check [focus recovery](../src/transitions.blood#L100) and [paint order](../src/app.blood#L186). Require the ring on the first closed frame and identical styling on repeat.
3. **Save becomes unreadable.** Draw [Preferences](../examples/preferences.blood#L112) at 860 × 560, clear the heading at 1 ms and sample at 51 ms. Compare the Save preferences text and fill in the scene using linear sRGB relative luminance. Contrast falls to about 1.05:1 in light and 1.10:1 in dark. Coordinate [button colors](../src/widgets.blood#L168). Sample every 10 ms through disabling and enabling in both themes. No pair should fall below the lower endpoint contrast.
4. **Gallery Reset erases the preset.** At 940 × 700 append ` test` to field 22, enable dark mode, pin, save and move the spring. Focus `actions/reset` and press Enter. [Reset](../examples/gallery.blood#L341) recreates the entire panel. Reset only the spring and preserve “Coastal blue test”, appearance, pin and saved state.
5. **Gallery tabs into clipped actions.** At 768 × 540 Tab from field 22. Save, Delete, Pin, Move and Reset have just 6 DIPs visible at y534 and scroll stays at zero. Update [Gallery scrolling](../examples/gallery.blood#L318) to reveal the full focused control and outline. Traverse both ways there and at 360 × 800. Retest wheel and Page Down.
6. **Vesper ignores keyboard seeking.** At 1120 × 800 focus `library/spread/stage/player/timeline/position` and press Right. The typed change requests 67 seconds but elapsed stays at 66. Pointer seeking works. Handle the slider before [global shortcuts](../examples/library.blood#L247). Verify Right, Page Up, Home and End keep elapsed time, thumb and accessible value together on the same track.

Run the new tests alongside the existing cases, then use the focused checks.

```powershell
$blood = & .\tools\toolchain\install.ps1
& $blood test tests/picker_tests.blood tests/reflow_tests.blood --engine vm
& $blood test examples/preferences.blood examples/gallery.blood examples/library.blood --engine vm
python -B tools/check_changed.py --plan
python -B tools/check_changed.py --run
```

## Other findings to check before sign-off

| Observed in captures or offscreen frames | Next check |
| --- | --- |
| [Archive log](../examples/console.blood#L110) loses Mark reviewed at 600 × 530. [Preferences](../examples/preferences.blood#L142) loses the note and Saved status at 680 × 560. | Add scrolling with a visible rail and focus reveal. Cross 629/630 and 719/720 in both directions at fixed height. Expand Reading details and finish by keyboard without resizing. |
| [Field notes](../examples/editor.blood#L49) cuts off line three at 360 DIPs. | Share a horizontal offset across text, selection, caret and IME placement. Type past the edge, press End, select backwards and press Home. |
| A cold Large reader at 360 × 900 changes line four from “entry” to “his” between 0 and 100 ms. The note rises one DIP. | Check the [draw pass limit](../src/app.blood#L399) and [word measurements](../src/typography.blood#L64). Require stable line endings and bounds before any input. |
| At 360 × 800 Atlas loses Save series, Motion loses time and seeking, and Prism loses Reset. | Compare keyboard commands at both widths. Use another row or overflow menu. Check the timeline name, value, range and keyboard actions. |

## Matched Rune comparison

Only Atlas had a live Rune comparison. Follow the [fixture instructions](../tools/premium/rune/README.md) with [anomalyco/rune](https://github.com/anomalyco/rune/tree/51fd90cb4d27dcfc0317040b0ed0053e9c358b75) pinned at `51fd90cb4d27dcfc0317040b0ed0053e9c358b75`. Compare 1200 × 800 clients at 96 DPI using the same JPEGs and `ATLAS_REDUCED=1` for SaltyUI. The Rune release hello fixture implements only Save and scrolling. The still comparison establishes composition alone. Other Rune references came from source and an upstream popup image.

Keep the 40 DIP margins, 1120 × 306 hero, 20 DIP gutters and 38 DIP heart targets. Try title weight 600 alongside 650 on the same crop. Assess Discover text fringing separately with DirectWrite default and grayscale rendering at 96, 144 and 192 DPI before changing defaults.

## Secondary review queue

- Give Archive selection its own edge and strengthen dark segmented selection. Reselecting Medium should preserve Saved. Remove the stale Gallery 0.3.0 badge.
- In [Batch explorer](../examples/data.blood#L105), report 14 visible rows separately from 15 including overscan. Support rail drag and paging, and keep Records available in compact details.
- Label Workspace's chart units and peak, keep the Lights switch simple and retain Vesper's filled Play and outlined neighbors. Preserve starter picker space and focus cues, clarify Reset scope at 300 DIPs and distinguish Pin, Share and Automatic in recipes.
- **Source risks awaiting reproduction.** Test Atlas title bar dragging at 360, 768, 774 and 775 DIPs. Save only the first two photos and reverse their order at 1200 × 800, checking overlap and hit targets near 110 ms. Check mixed Hebrew and Latin selection at 1× and 2× on each host, tiny progress fills at 1% and 5%, and in-place image overwrites on Linux and macOS.

## Validation boundary

The Windows 11 x64 build 26300 audit at 96 DPI passed 24/24 integration checks, including 319 BLOOD tests, 81 Python tests, four offline starter tests and 13 builds. All three archive digests matched and all 11 extracted demos passed their scripted interactions. IME placement ran, but en-US supplied no nonempty composition or result text. Other scales and hosts need separate runs. Web and mobile coverage is limited to a Lights subset.

After fixes, build affected demos and repeat [full validation](validation.md), including `python -B tools/check_changed.py --all --run --keep-going`. Run GUI checks serially on an unobstructed 96 DPI desktop without changing user settings. Capture cold, first interaction and settled frames in both themes with normal and reduced motion.
