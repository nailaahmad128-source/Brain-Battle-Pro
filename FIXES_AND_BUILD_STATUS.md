# Brain Battle Pro — ZIP update notes

## Changes in this package

- The Android CI workflow now formats Dart sources (`dart format lib test`) before static analysis and tests. The supplied failed run stopped at the previous strict formatting check; this allows CI to continue to the checks that have not run yet.
- Added `tool/test_prepare_android.py`, a standard-library regression test for the Android scaffold patcher in Kotlin DSL and Groovy, CI and signed-release modes, and idempotent re-runs.
- Corrected the Android patcher so the R8/resource-shrinking flags are written to `buildTypes.release` only. In Groovy Gradle, `signingConfigs.release` is a different block; shrinking flags must not be placed there.
- Corrected Groovy signing setup insertion so the Gradle `plugins {}` block remains at the top of the script.
- Ensured the patcher writes the modified Gradle file after applying the validated changes.
- Removed the R8 `mapping.txt` artifact requirement because R8 minification is intentionally disabled. Dart obfuscation symbols remain uploaded.
- Added Python cache and bytecode exclusions to `.gitignore`.
- Updated project status and README notes to match the actual CI state.

## Checks performed while preparing this ZIP

- Python syntax compilation: passed.
- Android workflow YAML structure: passed after neutralizing GitHub expression tokens for the local Ruby YAML parser. GitHub Actions itself already accepted the workflow in the supplied run.
- Android patcher regression tests: passed for Kotlin DSL and Groovy, CI and signed-release configurations, including idempotency and release signing placement.
- Required project files and assets: present.
- No Flutter/Dart SDK was available in this environment, so `flutter analyze`, `flutter test`, APK/AAB builds, emulator smoke tests, and physical-device testing have not yet passed. These must be verified by the next GitHub Actions run.
- A signed Google Play AAB still requires the developer's own upload keystore and real AdMob secrets/variables. No credentials are included in this ZIP.
