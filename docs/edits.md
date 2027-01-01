# Editing a small live layout

An app can expose a part of its typed [View](view.md) to local editing. The app picks the subtree, gives the editable controls explicit IDs, binds its own messages and supplies any button variants. A batch selects existing controls by ID and changes the same description that `Frame.mount` paints.

## Change the queue at revision 12

```blood
@derive(Copy, std.Json)
priv enum QueueAction { Save { item: u64 }, Remove { item: u64 } }

priv fn make_queue() -> salty.EditSurface {
    let tree = salty.View.column("queue",[
        salty.View.row("header",[
            salty.View.text("title","Up next").identified("title")
        ]).identified("header"),
        salty.View.row("items",[
            salty.View.text("song","Fjord"),
            salty.View.icon_action("save","Save",salty.Icon.heart())
                .identified("queue/save").on(QueueAction.Save { item: 7 })
        ]).identified("items")
    ]).identified("queue")
    salty.EditSurface.new(move tree,12)
}

priv fn compact(mut queue: salty.EditSurface) -> Option<salty.ViewIssue> {
    queue.apply(salty.EditBatch { base: 12, edits: [
        .Spacing { target: "queue", gap: 8, padding: 4 },
        .Move { target: "queue/save", into: "header" },
        .Label { target: "title", text: "Queue" }
    ] })
}
```

Store the surface on the app. Call `compact(mut queue)` when the request arrives. A successful call returns `.None` and advances `queue.revision()` to 13. Request a redraw and call `queue.mount(mut f)` in the view. Read `f.action<QueueAction>(e)` during event handling. Moving Save keeps the item ID, focus and typed action. Its new local path is `["queue","header","save"]`. Its stable ID stays `queue/save`.

A `.Some(issue)` result carries the invalid property and a repair hint. Keep the previous screen. Refresh the base revision after a conflicting request. The base tracks accepted document edits independently of frame paints. When the app replaces the source tree, supply a fresh revision and register the allowed choices on the replacement. Editor data in the surface is a snapshot of the app's field or picker at construction.

## Choose a named button

The app can register up to 64 choices. Each choice pairs the caption, parsed local icon and message at one button ID. Registration checks that the original binding decodes as the app's message type and that the icon and label are valid. An action change cancels activation against the previous handle.

```blood
let queue = make_queue()
assert queue.allow_button("queue/save","remove","Remove",salty.Icon.heart_filled(),QueueAction.Remove { item: 7 })
let issue = queue.apply(salty.EditBatch { base: 12, edits: [
    .Button { target: "queue/save", choice: "remove" }
] })
assert issue.is_none()
```

Keep the document small and give it only controls the app permits an editor to rearrange. A move can change inherited style, disabled state and visibility. The app owns authorization for every action. Edits can move existing editor slots and display existing artwork. The operation set carries no new state keys, file references, commands, programs or raw action payloads.

## Schema 1

| Operation | Accepted input |
| --- | --- |
| `Spacing` | Set gap and padding to 0 through 64 whole DIPs on a row, column, stack, toolbar or grid. |
| `Move` | Append a non-root subtree to an identified group of those same kinds. Detaching before lookup makes self and descendant destinations unreachable. |
| `MoveChild` | Reorder an identified direct child within its parent. The zero-based index must be less than the child count. |
| `InsertChild` | Move an existing child to a group at an optional zero-based index. Omit the index with `.None` to append. An index equal to the original child count also appends. |
| `Label` | Replace text, a badge caption or a simple button's name with a nonblank string up to 256 bytes. |
| `Button` | Select a registered choice for a text or icon button. |

A batch that only repeats existing spacing, labels or positions with `Spacing`, `Label`, `Move`, `MoveChild` or `InsertChild` keeps its revision.

An edit names its target and any destination or choice with a nonblank string of up to 96 bytes. NUL is invalid. A batch has schema 1, the exact base revision and 1 to 32 ordered operations. The tree can contain up to 512 nodes and 24 levels below its root. The surface validates the source, applies edits to a bounded copy and calls `View.issue()` on the result. A failed child lookup, invalid move, duplicate sibling or unavailable choice discards the entire copy.

The public input is an in-process `EditBatch`. BLOOD's derived JSON support provides a way to test the variant and field types. Apps accepting external data must bound the input before decoding and reject decode failures. This experiment defines no transport.

## Reproduce the comparison

Run `blood test tests/edits_tests.blood` with [BLOOD 0.0.30](toolchain.md). The Windows x64 window-free queue fixture sends three edits for an existing six-node tree. The batch supplies two numbers, a destination, a label and three targets. It reuses the original artwork, item binding, local names and unchanged controls. The test compares the edited 240 by 88 DIP display list, text and vector bytes, hit target and typed activation to a separately authored tree. Other cases cover rejected batches, registered choices, moved editor state and expired activation. This measures the scope of one update. Transport costs, model performance and native pixel comparisons remain open.
