# Native Windows examples

These are client-area captures from the BLOOD executables on Windows 11 x64, using Direct2D and DirectWrite at 96 DPI. Each view uses the same [desktop API](../api.md). The examples ship with generated or embedded data.

The older captures and two GIF recordings are served from the [frozen v0.3.0 tree](https://github.com/KVoltNeon/SaltyUI/tree/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/). The [historical review tool](https://github.com/KVoltNeon/SaltyUI/blob/v0.4.0/tools/review_bundle.py) is available in the v0.4.0 checkout.

[Earlier Windows gallery, comparison images and recordings](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/README.md)

## Reproduce

Run `./build.ps1` and `python tools/capture.py` in the repository root. Keep the Windows desktop visible and the test windows unobstructed. Use `python tools/premium/screens.py` for the three interactive Atlas captures. The [original script](../../tools/capture.py) captures only the launched processes' client areas. It writes PNG files under build. Review each frame before replacing a reference. Fonts, display scaling and hover state can change pixels. These captures are for inspection and do not prove rendering equivalence to the upstream applications.
