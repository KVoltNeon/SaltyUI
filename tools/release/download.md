# SaltyUI 0.5.0

SaltyUI is MIT licensed. See [the notices](Framework/NOTICE.md) for third-party artwork, fonts and libraries.

## Run a demo

On Windows x64, open [Windows](Windows/) and double-click gallery.exe or sona.exe. Keep the assets folder alongside the programs. These 12 unsigned apps run offline. [Demo controls](Windows/Read%20me.txt)

## Make an app

Open a terminal in [App](App/). Install BLOOD 0.0.26 and the [native development tools](Framework/README.md#build-from-source). Then run

~~~sh
blood run salty.blood -- offline
blood test
blood build desk.main -o counter.exe
~~~

On macOS and Linux use `-o counter`. Edit [desk/main.blood](App/desk/main.blood) to change the photo counter. [Examples and recipes](App/README.md) · [Component catalog](App/components.json)

## Explore the framework

[Framework](Framework/) contains the full source, including [examples](Framework/examples/), [tests](Framework/tests/), [tools](Framework/tools/), artwork and [documentation](Framework/docs/authoring.md). Run `blood test` there to test the library. To try framework edits in the app, run `blood run salty.blood -- local ../Framework` from App. Use `blood run salty.blood -- offline` to restore the release.
