# SaltyUI 0.4.0

Compose a desktop screen with rows, columns, text, images and controls. Give a button an icon and a changing caption while keeping one hit target and one accessible name. Bind actions to stable item IDs, animate a drawer with focus return, and test an interrupted transition on a controlled clock.

## Try the demos

Extract [**SaltyUI-v0.4.0.zip**](https://github.com/KVoltNeon/SaltyUI/releases/download/v0.4.0/SaltyUI-v0.4.0.zip) into a writable folder. It includes the complete framework, all drawing and image APIs, examples, tests and documentation under `Framework`. Open `Windows` for 12 unsigned Windows x64 applications and their assets.

- In **Sona**, press N to expand Now Playing and press it again mid-transition. Q toggles the queue. Playback is silent. The app saves `sona-session.json` on exit.
- Open **library.exe** for Vesper's animated queue, **preferences.exe** for keyboard navigation and live form feedback, or **console.exe** to filter an archive log.
- In **Gallery**, reset the controls while using the dark theme. The theme stays selected.

## Start or upgrade an app

Use **BLOOD 0.0.26** and the [native development tools](https://github.com/KVoltNeon/SaltyUI/tree/v0.4.0#build-from-source). Open `App` in the same ZIP for a photo counter, an offline library cache, a component catalog and tested recipes.

~~~sh
blood run salty.blood -- offline
blood test
blood build desk.main -o counter.exe
~~~

For an existing 0.3.0 app, set `toolchain: "0.0.26"` in the root `workspace.blood` and test the app first. Run `blood run salty.blood -- update v0.4.0`, review `salty.lock`, test and rebuild. The updater fetches **SaltyUI-v0.4.0.tar**. The matching recipes and catalog are in `App`. Check downloads against **SHA256SUMS**.

[Authoring guide](https://github.com/KVoltNeon/SaltyUI/blob/v0.4.0/docs/authoring.md) · [Upgrade and rollback](https://github.com/KVoltNeon/SaltyUI/blob/v0.4.0/docs/updates.md)

SaltyUI remains experimental. Web and mobile hosts cover Lights only. Physical mixed-DPI transfers, live CJK input and screen-reader sessions still need hands-on testing.
