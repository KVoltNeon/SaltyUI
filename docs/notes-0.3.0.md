# SaltyUI 0.3.0

SaltyUI now animates changes to a control’s appearance and position on the window’s frame clock. Give each control a stable key and declare its target in the view. A second interaction can reverse a transition while it is moving. Springs retain their velocity. Settled windows stop requesting animation frames.

## What to try

- Open Gallery and press Move right. Reverse direction before the sphere lands, change the bounce, switch themes and try the compact layout. The Lists tab uses 10,000 samples.
- In Atlas, choose Find and type a location. Open a photo, dismiss it during expansion and try reversing the collection. An open sort menu now owns its arrow keys. Clicking outside dismisses it without changing a favorite.
- Navigate Workspace with the arrow keys and open a second Inspector. Resize Editor to see the toolbar wrap above the document.
- Turn on reduced motion to see the same final states without transitional frames. Motion and Prism support stepping through poses.

## For application developers

The public framework includes keyed transitions, springs, timelines, semantic themes, focusable controls, measured wrapping and a searchable single-selection picker. Use stable item IDs when filtering. The starter exercises these APIs in a separate application. BLOOD 0.0.25 remains the compiler requirement.

## Downloads

- **SaltyUI-Starter-v0.3.0.zip** includes a pinned library cache for offline development.
- **SaltyUI-Demos-v0.3.0-windows-x64.zip** includes eight unsigned Windows applications and their artwork. Extract the entire directory before launching.
- **SaltyUI-v0.3.0.tar** is the framework archive used by the updater. Verify each download against SHA256SUMS.

## Scope

Search folds ASCII case. Rich editing, general subtree compositing and full upstream equivalence remain outside this release. The Windows capture set uses 96 DPI. Real CJK composition, screen-reader sessions, mixed-DPI monitor transfers and physical 120 Hz output still need hands-on testing.
