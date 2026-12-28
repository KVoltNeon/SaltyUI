# SaltyUI desktop starter

Open a terminal in this folder. You need BLOOD 0.0.25 on PATH and the [native tools for your platform](https://github.com/KVoltNeon/SaltyUI#build-from-source). The photo counter uses a measured toolbar, an animated appearance switch and a searchable picker. Resize to see wrapping, reverse the switch mid-slide or type "coast" and press Enter. Its headless test uses a controlled clock.

~~~sh
blood run salty.blood -- offline
blood test
blood build desk.main -o counter.exe
~~~

Open counter.exe. On Linux and macOS change the output name to counter. Edit desk/main.blood to start your application.

## Component catalog and recipes

`components.json` is generated from the shipped BLOOD signatures and validators for this exact starter package and is bound to the runtime SHA-256 digest in `salty.lock`. Inspect it for available `View` controls, required props and defaults, child rules, typed actions, motion roles, built-in icons, validation and platform limits, and runnable recipe pointers.

`desk/recipes.blood` contains runnable offline examples exercising the cataloged controls, typed actions, inspection snapshots and validation checks alongside `desk/main.blood`. Run `blood test` to verify both files against the installed package, and remove or replace `desk/recipes.blood` once your app no longer needs the reference examples.

Start with `settings_form` in `desk/recipes.blood` for a settings screen.

- In `View.segmented`, bind each button with `.on(...)` and derive exactly one `selected` flag from app state. Tab enters the selected enabled button. Return `.Quiet` for unhandled key events so dispatch can send `.Activate` after an arrow key, Enter or Space. Read `f.action<SettingsIntent>(e)` on activation, update the selection and return `.Redraw`.
- In `View.form_field`, keep the `Picker` and `Field` in the app. Route events through `Picker.handle` first, then `Field.handle`, then button actions. See the picker match in `desk/main.blood`. The app validates input and sets `error` to replace `help`. The `required` flag labels the field.

## Manage the runtime

For a local checkout, use `blood run salty.blood -- local ../SaltyUI` before rebuilding. Run it again after editing the checkout. `blood run salty.blood -- sync` restores the locked version. Edit framework code in the checkout. The helper protects the generated salty folder against accidental replacement if you edit it directly.

Commit `salty.lock` and `salty.blood` with your app. The starter includes the pinned package in `.salty-cache` for offline builds. In a fresh clone, use `blood run salty.blood -- sync` to download the exact release via curl.

To change versions, choose a [published tag](https://github.com/KVoltNeon/SaltyUI/releases) and replace `TAG` in `blood run salty.blood -- update TAG`. Review the lock change and retest your app. See [updates and rollback](https://github.com/KVoltNeon/SaltyUI/blob/main/docs/updates.md). Native FFI runs trusted code. Review the source and lock before use.

The starter is licensed under MIT. Keep relevant licenses and runtime notices when distributing your app. See [attribution](https://github.com/KVoltNeon/SaltyUI/blob/main/NOTICE.md).
