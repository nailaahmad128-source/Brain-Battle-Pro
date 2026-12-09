from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

PATCHER = Path(__file__).with_name("prepare_android.py")
PACKAGE = "com.midostudio.brainbattlepro"
PROD_ADMOB_ID = "ca-app-pub-1234567890123456~1234567890"


class PrepareAndroidTests(unittest.TestCase):
    def make_project(self, root: Path, dialect: str, production: bool):
        app = root / "android" / "app"
        main = app / "src" / "main" / "kotlin" / Path(*PACKAGE.split("."))
        main.mkdir(parents=True)
        (main / "MainActivity.kt").write_text(
            f"package {PACKAGE}\nclass MainActivity\n"
        )
        manifest = (
            '<manifest xmlns:android="http://schemas.android.com/apk/res/android">\n'
            '<application android:label="Old label">\n'
            '  <activity android:name=".MainActivity">\n'
            '    <intent-filter>\n'
            '      <action android:name="android.intent.action.MAIN"/>\n'
            '      <category android:name="android.intent.category.LAUNCHER"/>\n'
            '    </intent-filter>\n'
            '  </activity>\n'
            '  <meta-data android:name="flutterEmbedding" android:value="2"/>\n'
            '</application>\n</manifest>\n'
        )
        (app / "src" / "main" / "AndroidManifest.xml").write_text(manifest)

        if dialect == "kts":
            gradle = app / "build.gradle.kts"
            gradle.write_text(
                f'''plugins {{
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}}
android {{
    namespace = "{PACKAGE}"
    compileSdk = flutter.compileSdkVersion
    defaultConfig {{
        applicationId = "{PACKAGE}"
        minSdk = flutter.minSdkVersion
        targetSdk = flutter.targetSdkVersion
    }}
    buildTypes {{
        release {{
            signingConfig = signingConfigs.getByName("debug")
        }}
    }}
}}
'''
            )
        else:
            gradle = app / "build.gradle"
            gradle.write_text(
                f'''plugins {{
    id "com.android.application"
    id "org.jetbrains.kotlin.android"
}}
android {{
    namespace "{PACKAGE}"
    compileSdk flutter.compileSdkVersion
    defaultConfig {{
        applicationId "{PACKAGE}"
        minSdk flutter.minSdkVersion
        targetSdk flutter.targetSdkVersion
    }}
    buildTypes {{
        release {{
            signingConfig signingConfigs.debug
        }}
    }}
}}
'''
            )

        env = os.environ.copy()
        if production:
            (root / "android" / "key.properties").write_text(
                "storePassword=test\nkeyPassword=test\nkeyAlias=test\n"
                "storeFile=upload-keystore.jks\n"
            )
            env["REQUIRE_PROD"] = "true"
            env["ADMOB_APP_ID"] = PROD_ADMOB_ID
        else:
            env.pop("REQUIRE_PROD", None)
            env.pop("ADMOB_APP_ID", None)
        return gradle, env

    def run_patcher(self, root: Path, env):
        return subprocess.run(
            [sys.executable, str(PATCHER)],
            cwd=root,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )

    def assert_release_flags(self, gradle: Path, dialect: str):
        text = gradle.read_text()
        build_types = text.index("buildTypes {")
        release = text.index("release {", build_types)
        close = text.index("\n        }", release)
        release_body = text[release:close]
        if dialect == "kts":
            self.assertIn("isMinifyEnabled = false", release_body)
            self.assertIn("isShrinkResources = false", release_body)
        else:
            self.assertIn("minifyEnabled false", release_body)
            self.assertIn("shrinkResources false", release_body)
            if "signingConfigs {" in text:
                signing = text[text.index("signingConfigs {"):build_types]
                self.assertNotIn("minifyEnabled", signing)
                self.assertNotIn("shrinkResources", signing)
                self.assertLess(text.index("plugins {"), text.index("def keystoreProperties"))

    def test_ci_and_production_scaffolds(self):
        for dialect in ("kts", "groovy"):
            for production in (False, True):
                with self.subTest(dialect=dialect, production=production):
                    with tempfile.TemporaryDirectory() as temp:
                        root = Path(temp)
                        gradle, env = self.make_project(root, dialect, production)
                        result = self.run_patcher(root, env)
                        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                        self.assert_release_flags(gradle, dialect)
                        first = gradle.read_text()
                        second = self.run_patcher(root, env)
                        self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
                        self.assertEqual(gradle.read_text(), first)

    def test_production_without_secrets_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_project(root, "kts", production=False)
            env = os.environ.copy()
            env["REQUIRE_PROD"] = "true"
            env.pop("ADMOB_APP_ID", None)
            result = self.run_patcher(root, env)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("real ADMOB_APP_ID", result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
