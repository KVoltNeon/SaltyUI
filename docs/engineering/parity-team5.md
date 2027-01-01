# Media and image comparisons

These four rows remain open. Comparisons use source and adapted assertions from Rune study `4db55851` under `crates/`. No Rust execution, network access, platform playback or visual comparison was involved.

## Web and URL images

Use `ImageUrl.url(url,size_pt,scale)` or `ImageUrl.url_set(sources,size_pt,scale)`. Pass the path from `file_path()` to `image(path)` on success. Use `file_path_result()` to distinguish malformed escapes or UTF-8, disallowed devices and shares, and unsupported URLs. The error preserves Rune’s message including the original URL. The message mentions Rune’s byte loader, which is still missing here.

For a browser response, pass status, final pathname, Content-Type and Content-Length to `ImageResponse.new`. Feed each byte chunk to `push` and stop the reader if it returns false. Call `cancel` to discard partial bytes or `finish` to take the payload. The adapter checks encoded size and preflights PNG, JPEG, GIF, WebP, BMP and ICO/CUR dimensions with `ImageLimits.check_header`. SVG and SVGZ route separately. The adapter still needs a browser transport, timeout handling and a decoder. Other raster formats remain unsupported here.

Compared with `rune-image/src/from_url.rs`, `from_url/path.rs`, `decode.rs` and `from_url_tests.rs`. The 640 and 1280 pixel pair selects 640 at 300 and 310 points at 2x, then 1280 just above 320 points. Tests check sorted descriptors, ties, empty input, capped SVG sizing, localhost, escaped UTF-8, invalid bytes, schemes, drives, shares and DOS devices. Selection equality does not establish handle sharing. The compatibility method `file_path()` collapses errors to None. Windows drive stripping, browser drawing and fetch, lazy loading, redirects, progress, cancellation, stale results, decode, cache coalescing and persistence remain unverified or missing.

## Color profiles, PDF and app icons

Use `png_cicp_gamut` before decoding, `themed_icon_dims` for nominal size, scale and raster edge, and `validate_pdf_input` before opening PDF data. Use `PdfPageRect.fit_page_dimensions` and `page_transform` to plan the bitmap and `ensure_straight_rgba` for premultiplied output.

Compared with `rune-image/src/icc/mod.rs`, `app_icon.rs`, `freedesktop.rs`, `decode.rs`, `pdf/mod.rs` and `pdf/tests.rs`. Tests cover bounded pre-IDAT cICP parsing without CRC verification, three gamuts, 16.1 points at 1.25x yielding (17,2,21), PDF header boundaries, rotated crop corners, 4096 pixel limits and alpha conversion. ICC transforms, HDR, native PDF opening and rasterization, full error mapping, icon lookup, extraction and caching remain open.

## Blur, filters and lighting

Construct `LayerMotionBlurDraw.new` with bounds, pivot, displacement field, maximum radius and shutter smoothing. Set both diagonal coefficients to zero for translation. Use `compose_fields` before limiting velocity and `eval_box_coverage` for solid rectangle coverage.

Compared with `rune-paint/src/effects_pod.rs` and `rune/src/render/layers/motion_blur_tests.rs`. Tests cover rotation and zoom, cancellation, pivot translation, 0.25 pixel threshold, 128 pixel radius, 64 taps, smear bounds, integrated coverage and smooth trail attenuation. Layer identities, invalidation, El integration, GPU sampling, backdrop blur, other filters and lighting remain open.

## Video surfaces and playback

For an opened clip use `VideoPlayback.new(duration,frame_step)` in seconds. Call `advance_virtual(now)`, request a picture at `frame_time()` and record its actual timestamp with `present(pts)`.

Compared with `rune-media-av/src/video/{control,phases,player,tests,clock_tests}.rs`. Tests cover loop and rate changes, seek priority, clock rollback, replay and stepping against supplied quarter-second presentation times from the four-frame example. No MP4 was decoded. Opening, failure, live streams, decoder and surface ownership, generation tracking, native clocks, texture import and teardown remain open.

## Reproduction

Linux x86_64, BLOOD 0.0.27, single job. To isolate concurrent edits the check used a temporary workspace with the 92 tracked source files as present locally, the existing ANSI, chart, clip timeline, diff, dock and node graph sources, these four modules and just these four test files. The package, workspace, native sources and lint configuration were unchanged. The scoped `check_changed.py --plan --brief` selected check, lint and all tests. The matching `--run --brief --jobs 1` passed all three checks with 17 of 17 tests, split 3, 6, 3 and 5 in the order below. This excludes the rest of the repository tests and concurrent additions.

From the project root, reproduce the focused tests with the shared limiter.

~~~sh
export PATH="$PWD/build:$PATH" BLOOD_JOBS=1
limit=../SaltyUI-references/parity-050/limited
for name in image_url image_profiles_icons image_filters_lighting video_playback
do
    "$limit" ./blood.sh test "tests/${name}_tests.blood" || exit $?
done
~~~

The URL suite also passed all three tests in the shared checkout after concurrent syntax fixes.

[Combined check, lint and test results](rune-parity.md#parallel-model-comparisons) cover the integrated sources.
