# Contributing

Open an issue labeled bug for confirmed defects, research for open questions, experiment for comparisons, feature for new capabilities or debt for maintenance. Include a minimal reproduction, versions and expected behavior. Use synthetic fixtures. Never attach raw preferences, account data, proprietary assets or private paths.

Keep patches small. Run `python3 -m unittest discover -v`. Include regression tests and describe hardware validation separately. For settings changes, document the UI control, observed values, persistence after restart and rollback. Follow the [protocol](docs/benchmark.md) for performance claims.

Use external diagnostics and supported settings. Exclude gameplay automation, process injection, network interception, bypasses, binary changes and undocumented registry tweaks. Check applicable game terms and license obligations before proposing deeper integration.
