# Update policy, file watching, Base64 and UUIDs

Linux x86_64, BLOOD 0.0.27, pinned Rune study 4db55851. Compared source branches and adapted fixture expectations under Rune's MIT license (see [NOTICE](../../NOTICE.md)). No Rust build, network access, system watcher, installation or rollback ran. All four rows remain open.

## Runtime app updates and dependency rollback

Use `UpdateStoreData.record_apply_failure(version,digest,kind)` on a mutable store, then query `is_quarantined` for a build and `is_mechanism_blocked` for a version. Set `installed_release` before calling `clear_failed_apply_if_succeeded` on launch. Use `clear_failed_apply_on_install` after confirmed installation.

Compared `rune-update/src/store.rs` FailedApply and StoreData against the policy portion of `tests/durability_hooks_torture.rs::store_data_failed_apply_json_compat_and_policy`. Two tests cover the two-strike fallback, case-insensitive digest comparison, changed builds, crash quarantine, verification and rollback classifications, missing digest promotion, saturation and clearing. A known failed digest stays recorded when installed evidence is absent or stale. Persistence, receipt decoding, authenticated feeds, scheduling, staged and differential packages, helpers, interruptions, actual swaps and dependency rollback remain open.

## Network fetch and file watching

Pass a UTF-8 line without CRLF to `parse_http_status_line`. On success call `bodyless(is_connect)`. Seed `PollSnapshot.new(entries)` with unique normalized slash-separated UTF-8 paths for one root. Supply each new scan, failed subtree paths and root error flag to `update`. Use zero Unix metadata on other platforms.

Four tests compare `rune-http/src/parse.rs` and `tests/http11.rs` status cases plus `rune-fs-watch/src/{event,poll}.rs` scan merging and diff order. They cover version and code rejection, control bytes, informational and CONNECT rules, directory suppression, inode changes, path ordering, unreadable subtree retention and one rescan per outage. Header framing, raw byte inputs, detailed HTTP errors, URLs, transport, cancellation, watcher registration, scans, concurrency and native events remain open.

## Data formats and compression

Use `Base64 {}` for standard padded encoding or set `url_safe` and `pad` independently. Pass caller-owned bytes to `encode_slice(input,mut output)` or `decode_slice(input,mut output)`. Consume only the prefix reported by `Base64Result.Written` on success.

Three tests compare `rune-base64/src/lib.rs` layout, lengths, alphabet and tail checks with `tests/rfc4648.rs`. They cover section 10 vectors in four modes, binary symbols, suffix preservation, every possible final alphabet symbol for both short tails after a full group, error precedence, positions and length overflow. Review caught writes before tail validation. An invalid tail now leaves its output untouched. Bulk invalid-input buffer contents, optimized blocks, allocating and append APIs, allocation failures, compression codecs, JSON and TOML remain open.

## Shared utilities

Use `Uuid.from_random_bytes_v4` with 16 caller-supplied random bytes. `encode_hyphenated` returns owned lowercase text. `Uuid.parse_str` returns a valid identifier or a length, hyphen or hex error with byte count or offset.

Three tests compare `rune-rand/src/{uuid,error}.rs` with `tests/rand.rs` lines 316 to 425. They cover all-zero and all-one masks, network byte order, nil, mixed case, canonical formatting and 12 malformed inputs including multibyte text. OS entropy, u128 conversions, borrowed output, formatting traits, ordering, hashing, random generators and other shared utilities remain open.

## Reproduction

From the repository root in Bash, run each command serially.

~~~sh
export PATH="$PWD/build:$PATH" BLOOD_JOBS=1
limit=../SaltyUI-references/parity-050/limited
files=(tests/{data_compression,network_watch,shared_utilities,update_store}_tests.blood)
python -B tools/check_changed.py --plan --brief --paths "${files[@]}"
"$limit" python -B tools/check_changed.py --jobs 1 --run --brief --paths "${files[@]}"
"$limit" ./blood.sh test "${files[@]}"
~~~

The focused plan selected check, lint and these four test files. The initial shared checkout failed the check step with 16 refused definitions including borrowed views in browser_accessibility_html and named fields in parity_math_tests. Lint did not run. The direct grouped test command passed all 12 tests. The same 12 passed in a temporary package containing just the four source and test pairs. Consumer integration and milestone validation remain open.

[Combined check, lint and test results](rune-parity.md#parallel-model-comparisons) cover the integrated sources.
