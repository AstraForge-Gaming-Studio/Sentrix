"""Plugin metadata and Android packaging smoke checks."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_android

ANDROID = "{http://schemas.android.com/apk/res/android}"


class PluginMetadataTests(unittest.TestCase):
    def setUp(self):
        self.manifest = ET.parse(ROOT / "android/AndroidManifest.xml").getroot()
        self.application = self.manifest.find("application")
        self.metadata = {element.get(ANDROID + "name"): element for element in self.application.findall("meta-data")}
        self.resources = ET.parse(ROOT / "android/res/values/strings.xml").getroot()
        self.strings = {element.get("name"): element.text for element in self.resources.findall("string")}

    def test_manifest_basics(self):
        self.assertEqual(self.manifest.get("package"), "com.astraforge.sentrix")
        sdk = self.manifest.find("uses-sdk")
        self.assertEqual(sdk.get(ANDROID + "minSdkVersion"), "26")
        self.assertEqual(sdk.get(ANDROID + "targetSdkVersion"), "34")
        self.assertEqual(self.manifest.find("uses-feature").get(ANDROID + "glEsVersion"), "0x00030000")
        self.assertEqual(self.application.get(ANDROID + "extractNativeLibs"), "true")

    def test_v1_and_v2_match(self):
        config = json.loads(self.strings["sentrix_config"])
        self.assertEqual(self.metadata["fclPlugin"].get(ANDROID + "value"), "true")
        self.assertEqual(self.metadata["zalithRendererPlugin"].get(ANDROID + "value"), "true")
        self.assertEqual(self.metadata["fclPlugin_V2"].get(ANDROID + "resource"), "@string/sentrix_config")
        self.assertEqual(self.metadata["renderer"].get(ANDROID + "value"), "Sentrix:libsentrix.so:libsentrix.so")
        self.assertEqual(config["rendererGLPath"], "**|libsentrix.so")
        self.assertEqual(config["rendererEGLPath"], "**|libsentrix.so")
        self.assertEqual(config["rendererId"], "opengles3")
        self.assertEqual(self.metadata["minMCVer"].get(ANDROID + "value"), "")
        self.assertEqual(self.metadata["maxMCVer"].get(ANDROID + "value"), "")
        self.assertIsNone(config["minMCVer"])
        self.assertIsNone(config["maxMCVer"])
        environment = {entry["key"]: entry["value"] for entry in config["env"]}
        self.assertTrue(all(entry["type"] == "NormalEnv" for entry in config["env"]))
        self.assertEqual(environment["SENTRIX_PROFILE"], "low")
        self.assertEqual(environment["SENTRIX_LEGACY"], "auto")
        self.assertEqual(environment["LIBGL_NOBANNER"], "1")
        self.assertEqual(environment["SENTRIX_INDEX_CACHE_KB"], "1024")
        self.assertEqual(environment["SENTRIX_SHADER_CACHE_KB"], "2048")
        for key, value in environment.items():
            self.assertIn(f"{key}={value}", self.metadata["pojavEnv"].get(ANDROID + "value").split(":"))

    def test_native_abi_mapping(self):
        self.assertEqual(set(build_android.ABIS), {"arm64-v8a", "armeabi-v7a", "x86", "x86_64"})
        for abi, (_, _, _, machine, bits) in build_android.ABIS.items():
            self.assertIn(machine, (3, 40, 62, 183), abi)
            self.assertIn(bits, (32, 64), abi)

    def test_apk_alignment(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "aligned.apk"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr(build_android.aligned_info(archive, "resources.arsc", 4, zipfile.ZIP_STORED), b"abc")
                archive.writestr(build_android.aligned_info(archive, "lib/arm64-v8a/libsentrix.so", 16384, zipfile.ZIP_STORED), b"library")
            with zipfile.ZipFile(path) as archive:
                for info in archive.infolist():
                    alignment = 16384 if info.filename.endswith(".so") else 4
                    data_offset = info.header_offset + 30 + len(info.filename.encode("utf-8")) + len(info.extra)
                    self.assertEqual(data_offset % alignment, 0)


if __name__ == "__main__":
    unittest.main()
