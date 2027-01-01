# GPU, shader, voice and network policies

Source and fixture comparison against Rune study `4db55851` under `crates/`. These are pure BLOOD policies with explicit inputs and effects. No Rune executable or live device was run. All four rows remain open.

## GPU adapters and submission

Use `gpu_active_backends` with the target, environment value and build flags. Direct Linux and Android builds force Vulkan even with GL overrides. The test path follows `rune-gpu/src/backend.rs` and `backend_tests.rs` for six GL spellings, non-overrides, Windows DX12 and singleton matching. `gpu_linux_lazy_gl_enabled_for` is the parameterized predicate only. Pass the app choice or compiled default to `gpu_current_backend`. Tests cover the macOS 13 and iOS 16 gates, unknown version, explicit selection and unavailability.

Keep a `StagingRing` per normal ring. Signal large writes immediately, flush payload bytes without padding and consume trim effects. Compared with `rune-staging/src/ring{,_tests}.rs` for 599/600 flushes, the 512 KiB boundary, burst reset, one-time tightening and explicit trim invalidation. Actual chunk ownership, adapter discovery, platform backends, limits, queue submission, damage, loss, fallback, accounting and readback remain open.

## Shaders and compute

Keep a `ShaderStatusStore` per runtime and fresh `ShaderReads` per view. Query through `reads.shader_status(store,hash)` and replay cached reads only on successful validation. Pass committed reads to `sync_shader_statuses` and `reset_shader_statuses` for the dirty decision. Compared with `rune-paint/src/shader_spec.rs`, Rune El and runtime shader status logic and `rune/src/runtime/cx/shader_status_tests.rs`. Cases include absent and explicit Pending, ordered reversals, unwatched updates, stale replay and renderer reset. Hashing, automatic subscriptions and wakes, prewarm, translation, compilation and compute dispatch remain open.

## Audio, voice and recording

Feed `.Start` to `VoiceMachine.step`, execute effects in order and report results back. Schedule the attempt and monotonic nanosecond deadline from `settle_deadline()`. Compared with `rune-media-av/src/voice/{mod,machine,machine_tests}.rs` and `rune-core/src/machine.rs`. Tests cover the 200 ms debounce, stale and repeated timers, rerouting during reset, interruptions, mute and echo controls, failure, retry and shutdown. Deadlines use saturating u64 nanoseconds in place of Rust Instant. Device I/O, ring buffers, DSP, capture permissions, decoding, recording and A/V synchronization remain open.

## Device signals

Use `NetworkWatch.new()` per runtime. Set reader and handler interest after commit. Apply snapshots with an optional generation and consume dirty and notification effects independently. Compared with `rune-core/src/network.rs`, `rune-runtime/src/runtime/cx/network_status.rs` and `rune/src/runtime/cx/network_status_tests.rs`. Cases cover optimistic defaults, sanitized offline state, metering, Wi-Fi roaming and duplicate or stale generations. Host monitoring, automatic read tracking, callback dispatch and recovery, power, presence, idle, lock, cursor scope and native cleanup remain open.

## Reproduction

Linux x86_64, BLOOD 0.0.27. From the checkout run each suite serially.

~~~sh
export PATH="$PWD/build:$PATH" BLOOD_JOBS=1
for name in gpu_submission shader_compute audio_voice device_signals; do
    ../SaltyUI-references/parity-050/limited ./blood.sh test "tests/${name}_tests.blood" || exit $?
done
~~~

All 14 passed in the shared checkout (GPU 3, shader 3, voice 5, network 3). The eight new BLOOD files also passed check, lint and all 14 tests with `tools/check_changed.py --jobs 1 --run --brief` using an isolated build root containing those files, the original workspace and package manifests, native directory, lint config and wrapper.

[Combined check, lint and test results](rune-parity.md#parallel-model-comparisons) cover the integrated sources.
