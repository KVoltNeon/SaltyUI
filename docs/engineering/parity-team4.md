# Secret entry, spelling, speech and flights

Arch Linux x86_64, BLOOD 0.0.27, Rune study 4db55851. Comparisons below use pinned source and translated fixture assertions. No Rune binary, live services, rendering or GUI checks ran. All four rows remain open. Source paths below are relative to Rune's crates directory. See NOTICE.md for attribution.

## Secret entry

Use `SecretInput.new` with an owned string. Route focused typing and paste to `handle`, read the borrowed `display()` only for immediate use and call `clear_and_hide()` before disposal. After `take_secret()`, the caller must wipe the transferred value. Keep secrets out of history, recording, inspection and ordinary text measurement caches.

Six tests in `tests/secret_entry_tests.blood` adapt `rune-edit/src/secret_tests.rs`, `secure.rs`, `replace.rs` and `input.rs`. The nine bytes of päss🔐 give five bullets. Reveal, repeat reveal and hide give revisions 1, 1 and 2. Hidden multiline display uses twelve bullets when nonempty and pins hits to the end. Edits replace pristine or selected hidden multiline content. CRLF and CR become LF there. Single-line paste removes line breaks. Copy, cut, undo and composition leave the model unchanged even when revealed. Tests cover transfer, concealment, scalar budgets with whole grapheme truncation, accent backspace and forward emoji deletion.

The model explicitly zeroizes replaced strings and sanitation buffers. Automatic drop, allocator and compiler copies, volatile erasure, timing and full debug redaction are unverified. No El binding or native IME policy is installed. A commit delivered as ordinary Text is indistinguishable from typing and must be filtered upstream. Full key navigation, UTF-16 budgets and accessibility remain open.

## Spelling and lookup

Call `resolve_spell_languages(available,chosen,preferred)` for original dictionary tags. Keep a `SpellWatch {}` for the focused nonsecret field. Pass its path ID, text, byte selection, seconds and delivery count to `observe`. Leave the returned caret word unmarked. Use `tick` with the same clock and counter for the next absolute wake and redraw decision.

Five tests in `tests/spelling_lookup_tests.blood` adapt `rune-spell/src/lib.rs` lines 322 to 395, `pause.rs` and `tests.rs`. Exact, bare and regional matching preserve explicit dialects, deduplicate defaults and add available US English only without English. A second edit at 2.6 supersedes the 3.0 wake until 3.6. Selection, focus switches, invalid clocks and deliveries exercise resets. The watch uses XXH64 and numeric paths in place of FxHasher and string paths, with one replaceable deadline. Dictionary services, suggestions, stale edits, ignore and learn, field integration and platform lookup remain open.

## Speech

Use `FakeSpeech {}` with `set_voices`, `speak` for replacement or `enqueue` for FIFO. Drive callbacks with `step_word`, `pause`, `resume` and `finish_active`. Drain `take_events()` between updates.

Four tests in `tests/speech_tests.blood` compare `rune-speech/src/{model,machine,fake,utf16}.rs` against `fake_tests.rs` and `machine_tests.rs`. In Hello 😀 world, UTF-16 offset 9 and length 5 map to bytes 11 through 16 exclusive. Cases cover empty versus unloaded voices, interruption, cancellation order, blank and failed requests, rate, pitch and volume clamps, the 1 MiB input cap and preserving start and finish in 256 events. This is the single-owner test driver. Native audio, platform offsets, comprehensive Unicode segmentation, locale matching, wakers, concurrent shutdown and queue performance remain open.

## Text and item flights

Measure `TextFlight.new(source,now_ns)` against a live target each pass. Construct `ItemFlight` from the source pen, inset, destination, parent shift and optional slot. Add `offset_fix` to parent translation and apply `slot_clip` in pixels. Pass live=false for isolated captures.

Four tests in `tests/text_item_flights_tests.blood` adapt `rune-el/src/flight.rs`, `rune-runtime/src/runtime/motion/{flights,launches}.rs` and `rune/src/runtime/motion/flights_tests.rs`. Moving the target keeps progress near 0.465584 at 80 ms. The rewrap fade is zero at 20 ms and about 0.06103 at 30 ms. Reduced motion reaches equal alphas at 75 ms and finishes at 150 ms. Scroll corrections follow 0, 0, 0, 0, 16, 10, 0 with an isolated capture. Repaints yield 40 then 32, slowdown yields 20, and the slot clips from 425 to 680. Keyed transactions, gates, zoom, launch timing, rise, glyph capture, paint integration, live frames and exact settling remain open.

## Reproduction

~~~sh
export PATH="$PWD/build:$PATH" BLOOD_JOBS=1
limit=../SaltyUI-references/parity-050/limited
files=(tests/{secret_entry,spelling_lookup,speech,text_item_flights}_tests.blood)
"$limit" ./blood.sh test "${files[@]}"
python -B tools/check_changed.py --plan --brief --paths "${files[@]}"
"$limit" python -B tools/check_changed.py --run --keep-going --jobs 1 --paths "${files[@]}" >build/team4-recheck.log 2>&1
~~~

Final focused run passed check, lint and all 19 tests with zero skips or refusals. The first flight run exposed an incorrect zero-alpha expectation at 30 ms. The revised test checks both sides of Rune's 0.1 progress threshold. Review removed implicit copies of the two large flight models and replaced a retained spell text copy with a fingerprint. No full suite or milestone claim.

[Combined check, lint and test results](rune-parity.md#parallel-model-comparisons) cover the integrated sources.
