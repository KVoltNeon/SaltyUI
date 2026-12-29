# Labeled fields and pickers

`View.form_field` keeps the label visible after typing or choosing a value. Place it in a measured [stack or grid](flow.md) so the form can grow as the text wraps.

~~~blood
let email = salty.Field.new(10)
let city = salty.Picker.new(11,12,101)
let _ = city.add(101,"Berlin")
let _ = city.add(102,"Lisbon")
let form = salty.View.stack("profile",[
    salty.View.form_field("contact","Email",
        salty.View.field("editor",email,"you@example.com"),
        .{ required: true, help: "Use your work address." }),
    salty.View.form_field("destination","City",
        salty.View.picker("choice",city,"Choose a city","Find city"),
        .{ error: "Choose a city in your delivery area." })
],.{ gap: 18.0 })
~~~

Keep the `Field` and `Picker` in the application model. Rebuild the views from them each frame. Attach `.on(...)` and `.identified(...)` to the interactive child and route edits and popup events through [Field.handle and Picker.handle](pickers.md). The path `f.path(["profile","contact","editor"])` resolves to key 10. The group reserves the local names `label`, `help` and `error`.

The group requires a nonblank label. The wrapped control's caption can be empty or supply a different prompt. A selected picker paints the choice under its persistent label. An explicit search prompt names the popup editor.

`FormField.required` appends “(required)” to the label. The app decides when to validate. A nonblank `error` replaces `help` and marks the rendered editor invalid. Clearing it restores the help and the underlying `Field.invalid` setting. The app owns the document, selection, composition and undo history. The final `Style` argument controls stack spacing, padding, clipping, disabled state and layout motion. Use `Frame.content_height` at the offered width to size the group.

The semantic tree gives the focusable editor or trigger the visible label and current guidance in one accessible name. A picker adds the selected value. The editor continues to expose its text to the native accessibility provider through its value. Inspection snapshots omit the editor's value and preedit. Supply public copy for labels, help and errors because the snapshot records visible text.

## Source and checks

The pinned [Rune Field](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/controls/field.rs) and [field tests](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/controls/field_tests.rs) informed the wrapping, blank-error fallback, error priority and theme checks. SaltyUI composes a stack and uses its existing flat semantic records. Assertive live regions, separate accessible descriptions, prefix text and an info icon remain outside this comparison.

Run `blood test tests/form_field_tests.blood` with BLOOD 0.0.26. The [headless fixtures](../tests/form_field_tests.blood) inspect paint commands, measured rows, semantic names, typed edits, focus, popup recovery and invalid declarations. The local run used Windows x64 and simulated input. Native screen-reader announcements remain unverified.
