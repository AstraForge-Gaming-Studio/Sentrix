# Sentrix Renderer

**Minecraft Java Edition ke liye experimental Android OpenGL renderer/plugin.** MobileGlues jaise launcher plugin model par based; ye Minecraft, launcher, ya GPU driver nahi hai. Target: Android 8.0+ (API 26), OpenGL ES 3.0+ aur **Minecraft Java ke saare versions, latest stable/snapshot inclusive**; 4 GB RAM phones ke liye conservative defaults. Plugin mein koi minimum/maximum Minecraft version filter nahi hai. **Abhi device/game par FPS, smoothness, har version ya universal launcher compatibility verify nahi hui hai.**

## Install / use

1. `artifacts/Sentrix-0.1.0.apk` install karo (downloadable debug-signed copy). `make package` same APK ko `dist/` mein bhi banata hai; agar file nahi hai, neeche build command chalao.
2. **Fold Craft Launcher (FCL)** ya **Zalith Launcher 2** mein renderer settings kholo aur **Sentrix** select karo. Nahi dikhe to launcher fully restart karo. Plugin v1 aur v2 metadata dono present hain; FCL/Zalith mein actual discovery abhi device par test nahi hui.
3. Minecraft Java launch karo. **Pre-classic / Classic / Alpha / Beta / 1.0–1.16** ke liye legacy GL4ES fixed-function path; **1.17+ aur latest** ke liye modern GLES path target hai. Snapshot boundary: `20w44a` aur purane legacy, `20w45a` se modern. **PojavLauncher / Amethyst** ke stock builds mein plugin auto-discovery guaranteed nahi hai; compatible fork ya native integration chahiye. Manual integration mein GL/EGL dono `libsentrix.so` par point karo aur `libsentrix_legacy.so` usi directory mein rakho; sirf APK install karna har launcher ke liye kaafi nahi hai.
4. Agar game launch na ho, launcher ka pehle se working renderer select karke wapas switch karo. Sentrix ke settings screen mein **Copy 4 GB settings** available hai. `options.txt` modify karne se pehle Minecraft band karo; helper backup banata hai.

| Launcher / integration | Status |
| --- | --- |
| Fold Craft Launcher (FCL) | v1/v2 plugin metadata included; device verification pending |
| Zalith Launcher 2 | v1/v2 plugin metadata included; device verification pending |
| PojavLauncher / Amethyst / other forks | No automatic plugin discovery promised; manual/fork integration needed |
| Minecraft Java pre-classic through 1.16.x | GL4ES fixed-function path bundled; version parsing and mock matrix routing tested, gameplay not verified |
| Minecraft Java 1.17+ / latest stable and snapshots | No upper bound; modern GL 3.3 target, shader/API translation; gameplay not verified |
| Latest stable observed in the public mirror | `26.4.1` ([PrismarineJS](https://github.com/PrismarineJS/minecraft-data/blob/master/data/pc/common/protocolVersions.json), [shader assets](https://github.com/InventivetalentDev/minecraft-assets/tree/26.4.1/assets/minecraft/shaders)); not independently verified against Mojang or on a device |

## 4 GB RAM profile

Ye settings starting point hain; ye renderer FPS guarantee nahi karte. Renderer ka index cache default **4 MiB**, shader-source cache default **2 MiB** hai. GPU, CPU, Android version, launcher, Minecraft version, mods aur thermal throttling performance par effect dalte hain. Heavy shaders/modpacks ke saath smoothness guarantee nahi hai.

| Minecraft option | Suggested value |
| --- | --- |
| Render distance | 6 chunks |
| Simulation distance | 4 chunks |
| Graphics | Fast |
| Particles | Minimal (`2`) |
| Entity distance | 50% |
| Max FPS | 60 (30 if unstable) |
| Mipmaps | 2 |
| Biome blend | 2 |
| Clouds | Off, if available in your version |
| Java heap | 1.5–2 GiB maximum as a starting point, not mandatory |

Helper sirf existing known keys update karta hai, pehli run par `options.txt.sentrix-backup` banata hai, aur missing keys ko report karta hai:

```bash
python3 tools/apply_profile.py /path/to/minecraft/instance/options.txt
```

## What is implemented

- Android native `libsentrix.so` and companion `libsentrix_legacy.so` for `arm64-v8a`, `armeabi-v7a`, `x86`, and `x86_64`; 16 KiB ELF segment and APK native-entry alignment. The legacy library is loaded lazily from beside Sentrix, not preloaded for modern versions.
- GL and EGL dispatch through host GLES/EGL; `eglGetProcAddress` for LWJGL and launcher loading; legacy GL 2.1 compatibility reporting and modern GL 3.3/GLSL 3.30 target. These are compatibility targets, not conformance claims.
- Vendored MIT GL4ES for fixed-function APIs such as `glBegin`, `glEnd`, `glVertex*`, matrix stacks, lighting, fog, display lists, client arrays and legacy texture operations. Sentrix supplies the host resolver and framebuffer-size callback; Android builds avoid emulated TLS runtime imports.
- Base-vertex draw forwarding plus bounded index-buffer fallback; packed vertex and timer query wrappers; texture-buffer forwarding (`glTexBuffer`/`glTexBufferRange`) when the driver exposes it. Shader tracking and translation cover `attribute`/`varying`, texture functions, fragment output bindings, `gl_VertexIndex` to `gl_VertexID`, float suffixes, and basic `subpassInput`/`subpassLoad` syntax lowering.
- Android plugin v1/v2 metadata and an install/settings app; Android 8.0+ minimum, GLES 3.0+ declared. No Minecraft minimum or maximum is imposed.
- Host mock-backend tests, a real GL4ES matrix-routing test against the mock, and Python metadata/profile tests. **This is not a full OpenGL implementation:** desktop-only APIs, compute, geometry/tessellation, advanced shader packs and latest OIT/subpass rendering may fail. The latest terrain shader also uses texture buffers and requires a driver exposing `GL_EXT_texture_buffer`/`GL_OES_texture_buffer`; the subpass syntax fallback does not by itself bind or synchronize Minecraft input-attachment textures. No gameplay, launcher discovery, FPS or shader-pack verification has been performed. No MobileGlues source is bundled.

## Build

Host (Linux): `make all` builds `build/host/libsentrix.so` and `build/host/libsentrix_legacy.so`; `make test` runs shader, modern mock, GL4ES legacy matrix routing, metadata and profile tests. Requires a C11 compiler, Python 3.9+, and GNU Make 4.3+.

Android (Linux, API 26 toolchain):

```bash
make android     # compile native libraries for all four ABIs
make package     # compile, sign and verify dist/Sentrix-0.1.0.apk
make verify      # verify APK signatures and native ELF architectures
```

The script supports a standard Android NDK + SDK build-tools (AAPT2, D8, apksigner, `android.jar`) and a JDK. Set `ANDROID_SDK_ROOT` and `ANDROID_NDK_HOME` if not auto-detected. `SENTRIX_ANDROID_JAR`, `SENTRIX_AAPT2`, `SENTRIX_D8_JAR`, and `SENTRIX_APKSIGNER_JAR` can point to individual tools. The Zig 0.13 fallback can use API 26 NDK link stubs via `SENTRIX_NDK_STUBS` and Android Bionic headers via `SENTRIX_BIONIC_HEADERS` (the `usr/include` directory containing architecture subdirectories). `SENTRIX_ZIG` selects Zig and `SENTRIX_ANDROID_TOOLS` selects a tools directory. `SENTRIX_ECJ_JAR` is optional when `javac` is unavailable. The script does not download tools automatically.

Default signing uses a generated **debug keystore** in ignored `build/android/signing/`; it is not for production distribution. For a release, set `SENTRIX_KEYSTORE`, `SENTRIX_KEY_ALIAS`, `SENTRIX_KEYSTORE_PASSWORD`, and `SENTRIX_KEY_PASSWORD`. Keep private keys outside Git. To target one ABI, use e.g. `python3 tools/build_android.py apk --abi arm64-v8a`.

## Renderer settings / integration

| Environment variable | Default | Purpose |
| --- | --- | --- |
| `SENTRIX_PROFILE` | `low` | Profile label; plugin defaults to low-memory caches |
| `SENTRIX_INDEX_CACHE_KB` | `4096` | Index emulation budget in KiB, 0 disables caching |
| `SENTRIX_SHADER_CACHE_KB` | `2048` | Original shader-source budget in KiB, 0 disables source retention |
| `SENTRIX_ES_VERSION` | `auto` | `auto`, `3`, `31`, `32`, or `2`; `auto` attempts 3.2/3.1/3.0 |
| `SENTRIX_LEGACY` | `auto` | `1`/`legacy` forces GL4ES; `0`/`modern` forces the modern path; `auto` detects version or fixed-function lookup |
| `SENTRIX_MC_VERSION` | unset | Optional exact game version, e.g. `1.12.2` or `26.4.1`, if launcher does not expose it |
| `SENTRIX_LEGACY_LIBRARY` | unset | Optional absolute path to `libsentrix_legacy.so`; otherwise it is loaded beside `libsentrix.so` |
| `SENTRIX_VSYNC` | `auto` | `auto`, `0`, or `1` |
| `SENTRIX_DEBUG` | `0` | `1` enables Android logcat diagnostics |
| `SENTRIX_GLES` | `libGLESv3.so` | Host GLES library; override only when integrating manually |
| `SENTRIX_EGL` | `libEGL.so` | Host EGL library; override only when integrating manually |

Pojav-style integration: renderer GL and EGL path `libsentrix.so`; `LIBGL_ES=3`, `POJAV_RENDERER=opengles3`, `LIBGL_EGL=libsentrix.so`, and `POJAVEXEC_EGL=libsentrix.so` where the launcher supports that variable. The plugin's v2 config uses `**|libsentrix.so` for native directory substitution. Keep `libsentrix_legacy.so` in the same native directory. Do not point `SENTRIX_GLES`/`SENTRIX_EGL` at Sentrix itself.

## License

Sentrix is GPL-3.0 — see [LICENSE](LICENSE). The separate GL4ES backend is MIT-licensed and pinned to `afa2a3466a91b6e84c284e95e7586107c4cbd869`; see [third_party/gl4es/LICENSE](third_party/gl4es/LICENSE) and [third_party/gl4es/README.sentrix.md](third_party/gl4es/README.sentrix.md). Both licenses are included in the APK. MobileGlues is referenced only as a concept/compatibility model; no MobileGlues source is copied into this project.
