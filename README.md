<div align="center">

<img src="assets/logo.png" alt="Sentrix Render logo" width="260">

# Sentrix Renderer

### ⚡ Smooth OpenGL for Minecraft: Java Edition on Android ⚡

![Version](https://img.shields.io/badge/version-1.0.0-2dd4bf?style=for-the-badge)
![Minecraft](https://img.shields.io/badge/Minecraft-1.17%2B-62b34a?style=for-the-badge)
![Android](https://img.shields.io/badge/Android-8.0%2B-3ddc84?style=for-the-badge&logo=android&logoColor=white)
![OpenGL ES](https://img.shields.io/badge/OpenGL%20ES-3.0%2B-5586a4?style=for-the-badge)
![License](https://img.shields.io/badge/license-GPL--3.0-blue?style=for-the-badge)

**Built for Minecraft 1.17 all the way to the latest releases.**

[📥 Download](../../releases/latest) · [🚀 Install](#-installation) · [📸 Performance](#-performance) · [🐞 Report a bug](../../issues)

</div>

---

## 🌟 What is Sentrix?

Minecraft: Java Edition speaks desktop OpenGL. Your phone speaks OpenGL ES. **Sentrix translates between the two**, so you can play Java Edition on Android through your favourite launcher.

## ✨ Features

| | |
| --- | --- |
| 🎮 **Modern Minecraft** | Made for 1.17+ up to the latest releases |
| 🔁 **Shader translation** | Converts Minecraft's desktop GLSL to GLSL ES automatically |
| 🚄 **Faster uploads** | Persistent buffer mapping on OpenGL ES 3.2 devices |
| 🔌 **Plugin ready** | TurboCraft Launcher, Fold Craft Launcher and Zalith Launcher 2 |
| 📦 **All common ABIs** | arm64-v8a, armeabi-v7a, x86, x86_64 |
| 🆓 **Open source** | GPL-3.0 |

## 📸 Performance

<div align="center">

| Open sky | Forest terrain |
| :---: | :---: |
| <img src="screenshots/fps-sky.jpg" alt="326 FPS looking at the sky" width="420"> | <img src="screenshots/fps-terrain.jpg" alt="126 FPS looking at forest terrain" width="420"> |
| **326 FPS** | **126 FPS** |

</div>

> Captured on a **Realme 13 Pro 5G**. These are moment-in-time readings, not averages. FPS depends on your device, what is on screen, render distance, game version and mods.

## 📥 Installation

1. Download the latest APK from [**Releases**](../../releases/latest)
2. Install it on your phone
3. Open **TurboCraft Launcher**, **Fold Craft Launcher** or **Zalith Launcher 2**
4. Select **Sentrix** as the renderer
5. Launch Minecraft and enjoy 🎉

> 💡 Sentrix not listed? Restart the launcher.
>
> 🛡️ Android may ask to scan the app on first install. This is common for new apps distributed outside Google Play.

## 📱 Requirements

- Android **8.0** or newer
- OpenGL ES **3.0** or newer (**3.2** recommended)
- Minecraft: Java Edition **1.17** or newer

## ⚙️ Recommended settings

For phones with 4 GB RAM or less:

| Setting | Value |
| --- | --- |
| Render distance | 6 |
| Simulation distance | 4 |
| Graphics | Fast |
| Particles | Minimal |
| Clouds | Off |
| Entity distance | 50% |

## 🧪 Compatibility notes

- Primary test device: Realme 13 Pro 5G
- Vanilla shaders from selected releases between 1.17.1 and 26.2 compile and link on a desktop GLES driver
- Mali and other GPUs, Sodium-style rendering mods and shader packs are **not verified yet**
- Versions below 1.17 use an experimental GL4ES path and are **not officially supported**

## 🛠️ Build from source

```bash
make test       # run host tests
make package    # build the APK into dist/
```

Building needs an Android SDK and NDK. GitHub Actions builds and signs the APK on every push once the signing secrets are set.

## 🐞 Reporting bugs

[Open an issue](../../issues) and include:

- Phone model and Android version
- Launcher and Minecraft version
- Mod list
- Your `latest.log`

## ❤️ Credits

- [GL4ES](https://github.com/ptitSeb/gl4es) (MIT) powers the legacy path

## 📄 License

Released under the [GPL-3.0 License](LICENSE).

---

<div align="center">

**If Sentrix helps you, drop a ⭐ on this repo!**

<sub>Sentrix is an independent project and is not affiliated with Mojang or Microsoft.</sub>

</div>
