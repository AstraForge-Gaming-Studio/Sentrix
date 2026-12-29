#!/usr/bin/env python3
"""Build and verify Sentrix's Android renderer plugin without Gradle."""
from __future__ import annotations

import argparse
import os
import re
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build/android"
DIST = ROOT / "dist"
VERSION_FILE = ROOT / "version.properties"

def load_version() -> tuple[str, int]:
    values: dict[str, str] = {}
    if VERSION_FILE.is_file():
        for raw in VERSION_FILE.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    name = values.get("VERSION_NAME", "0.1.0")
    code_text = values.get("VERSION_CODE", "1")
    if not name or any(ch.isspace() for ch in name):
        raise ValueError("VERSION_NAME must be a non-empty value without whitespace")
    try:
        code = int(code_text)
    except ValueError as error:
        raise ValueError("VERSION_CODE must be a positive integer") from error
    if code < 1:
        raise ValueError("VERSION_CODE must be >= 1")
    return name, code

VERSION, VERSION_CODE = load_version()
APK = DIST / f"Sentrix-{VERSION}.apk"
ARTIFACT = ROOT / f"artifacts/Sentrix-{VERSION}.apk"
ABIS = {
    "arm64-v8a": ("aarch64-linux-android", "aarch64-linux-android", "aarch64-linux-android26", 183, 64),
    "armeabi-v7a": ("arm-linux-androideabi", "arm-linux-android", "armv7a-linux-androideabi26", 40, 32),
    "x86": ("i686-linux-android", "x86-linux-android", "i686-linux-android26", 3, 32),
    "x86_64": ("x86_64-linux-android", "x86_64-linux-android", "x86_64-linux-android26", 62, 64),
}
SOURCES = [ROOT / "native" / name for name in ("backend.c", "egl.c", "dispatch.c", "gl_forward.c", "gl_legacy_forward.c", "gl_state.c", "gl_compat.c", "vertex.c", "shader.c", "convert.c", "index.c", "legacy.c")]
LEGACY_SOURCES = sorted(path for directory in ("gl", "gl/wrap", "gl/math") for path in (ROOT / "third_party/gl4es/src" / directory).glob("*.c")) + [ROOT / "third_party/gl4es/src/glx/hardext.c"]
LEGACY_FLAGS = ["-std=gnu11", "-fPIC", "-fvisibility=hidden", "-O3", "-fomit-frame-pointer", "-w", "-fno-stack-protector", "-DSENTRIX_LEGACY", "-DANDROID", "-DNO_LOADER", "-DNO_INIT_CONSTRUCTOR", "-DNOEGL", "-DNOX11", "-DNO_GBM", "-DDEFAULT_ES=2", "-I", ROOT / "third_party/gl4es/include", "-I", ROOT / "third_party/gl4es/src"]


def run(args: list[str | Path], *, env: dict[str, str] | None = None, capture: bool = False) -> subprocess.CompletedProcess[str]:
    command = [str(value) for value in args]
    print("+ " + " ".join(command), flush=True)
    return subprocess.run(command, cwd=ROOT, env=env, check=True, text=True, stdout=subprocess.PIPE if capture else None)


def find(candidates: list[Path | str]) -> Path | None:
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate)
        if path.is_file():
            return path
    return None


def path_command(name: str) -> Path | None:
    value = shutil.which(name)
    return Path(value) if value else None


def tools_root() -> Path | None:
    override = os.environ.get("SENTRIX_ANDROID_TOOLS")
    paths = [Path(override)] if override else []
    paths.extend([Path("/tmp/sentrix-tools"), ROOT / ".android-tools", Path.home() / ".sentrix/android-tools"])
    return next((path for path in paths if path.is_dir()), None)


def sdk_root() -> Path | None:
    paths = [Path(value) for value in (os.environ.get("ANDROID_SDK_ROOT"), os.environ.get("ANDROID_HOME")) if value]
    paths.extend([Path("/opt/android-sdk"), Path("/usr/lib/android-sdk"), Path.home() / "Android/Sdk"])
    return next((path for path in paths if path.is_dir()), None)


def ndk_root() -> Path | None:
    override = os.environ.get("ANDROID_NDK_HOME") or os.environ.get("ANDROID_NDK_ROOT")
    if override and Path(override).is_dir():
        return Path(override)
    sdk = sdk_root()
    if sdk and (sdk / "ndk").is_dir():
        versions = sorted((path for path in (sdk / "ndk").iterdir() if path.is_dir()), reverse=True)
        if versions:
            return versions[0]
    return None


def sdk_tool(name: str) -> Path | None:
    sdk = sdk_root()
    if not sdk:
        return None
    directory = sdk / "build-tools"
    if directory.is_dir():
        for version in sorted(directory.iterdir(), reverse=True):
            path = version / name
            if path.is_file():
                return path
    return None


def sdk_jar(name: str) -> Path | None:
    sdk = sdk_root()
    if not sdk:
        return None
    directory = sdk / "build-tools"
    if directory.is_dir():
        for version in sorted(directory.iterdir(), reverse=True):
            path = version / "lib" / name
            if path.is_file():
                return path
    return None


def java() -> Path:
    temporary = tools_root()
    path = find([os.environ.get("JAVA_HOME", "") + "/bin/java", *([temporary / "jdk4py/java-runtime/bin/java"] if temporary else []), path_command("java")])
    if not path:
        raise RuntimeError("Java not found; set JAVA_HOME or install Java 17+.")
    return path


def java_compiler() -> Path | None:
    temporary = tools_root()
    return find([os.environ.get("JAVA_HOME", "") + "/bin/javac", path_command("javac"), *([temporary / "jdk4py/java-runtime/bin/javac"] if temporary else [])])


def keytool() -> Path:
    temporary = tools_root()
    path = find([os.environ.get("JAVA_HOME", "") + "/bin/keytool", *([temporary / "jdk4py/java-runtime/bin/keytool"] if temporary else []), path_command("keytool")])
    if not path:
        raise RuntimeError("keytool not found; set JAVA_HOME or install a JDK.")
    return path


def android_jar() -> Path:
    explicit = os.environ.get("SENTRIX_ANDROID_JAR")
    sdk = sdk_root()
    temporary = tools_root()
    candidates = [explicit] if explicit else []
    if sdk and (sdk / "platforms").is_dir():
        candidates.extend(path / "android.jar" for path in sorted((sdk / "platforms").iterdir(), reverse=True) if path.name.startswith("android-"))
    if temporary:
        candidates.append(temporary / "android.jar")
    path = find(candidates)
    if not path:
        raise RuntimeError("android.jar not found; set ANDROID_SDK_ROOT or SENTRIX_ANDROID_JAR.")
    return path


def aapt2() -> Path:
    temporary = tools_root()
    candidates = [os.environ.get("SENTRIX_AAPT2", ""), sdk_tool("aapt2"), path_command("aapt2")]
    if temporary:
        candidates.extend([temporary / "aapt2/bin/Linux/aapt2", temporary / "aapt2"])
    path = find(candidates)
    if not path:
        raise RuntimeError("aapt2 not found; install Android build-tools or set SENTRIX_AAPT2.")
    return path


def android_tool_jar(name: str) -> Path:
    explicit = os.environ.get("SENTRIX_" + name.upper().replace(".", "_"))
    temporary = tools_root()
    path = find([explicit, sdk_jar(name), *([temporary / name] if temporary else [])])
    if not path:
        raise RuntimeError(f"{name} not found; install Android build-tools or set SENTRIX_{name.upper().replace('.', '_')}.")
    return path


def ecj() -> Path | None:
    temporary = tools_root()
    return find([os.environ.get("SENTRIX_ECJ_JAR", ""), *([temporary / "ecj-jvm.jar"] if temporary else [])])


def bionic_headers(temporary: Path | None) -> Path | None:
    explicit = os.environ.get("SENTRIX_BIONIC_HEADERS")
    candidates = [Path(explicit)] if explicit else []
    if temporary:
        candidates.append(temporary / "android-sysroot/usr/include")
    candidates.extend([Path("/tmp/sentrix-deps/android-sysroot/usr/include"), ROOT / ".android-tools/android-sysroot/usr/include"])
    return next((path for path in candidates if (path / "stdio.h").is_file()), None)


def compile_legacy(abi: str, ndk: Path | None, zig: Path | None, temporary: Path | None) -> None:
    ndk_triple, zig_target, clang_target, _, _ = ABIS[abi]
    output = BUILD / "native" / abi / "libsentrix_legacy.so"
    output.parent.mkdir(parents=True, exist_ok=True)
    if ndk:
        clang = next((path for path in ndk.glob("toolchains/llvm/prebuilt/*/bin/clang") if path.is_file()), None)
        if not clang:
            raise RuntimeError(f"NDK clang not found in {ndk}")
        command = [clang, f"--target={clang_target}", f"--sysroot={ndk / 'toolchains/llvm/prebuilt' / clang.parent.parent.name / 'sysroot'}", "-Wl,-z,max-page-size=16384"]
    else:
        stubs = (Path(os.environ["SENTRIX_NDK_STUBS"]) if os.environ.get("SENTRIX_NDK_STUBS") else (temporary / "ndk" if temporary else None))
        headers = bionic_headers(temporary)
        if not stubs or not (stubs / ndk_triple / "libc.so").is_file():
            raise RuntimeError("Zig requires NDK API 26 link stubs; set SENTRIX_NDK_STUBS or ANDROID_NDK_HOME.")
        if not headers or not (headers / ndk_triple).is_dir():
            raise RuntimeError("GL4ES needs Android Bionic headers; set SENTRIX_BIONIC_HEADERS or ANDROID_NDK_HOME.")
        stub = stubs / ndk_triple
        command = [zig, "cc", "-target", zig_target, "-nostdlib", "-Wl,-z,max-page-size=16384", "-isystem", headers, "-isystem", headers / ndk_triple, stub / "crtbegin_so.o"]
        if abi == "armeabi-v7a":
            command.extend(["-mcpu=cortex_a8", "-mfpu=neon", "-mfloat-abi=softfp"])
    command.extend([*LEGACY_FLAGS, "-shared", "-Wl,-soname,libsentrix_legacy.so", "-Wl,--strip-debug", *LEGACY_SOURCES])
    if ndk:
        command.extend(["-ldl", "-lm", "-llog"])
    else:
        command.extend([stub / "libc.so", stub / "libdl.so", stub / "libm.so", stub / "liblog.so", stub / "crtend_so.o"])
    command.extend(["-o", output])
    run(command)
    verify_elf(output, abi, legacy=True)
    print(f"Built {abi} legacy: {output}", flush=True)


def compile_native(abis: list[str]) -> None:
    ndk = ndk_root()
    temporary = tools_root()
    zig = find([os.environ.get("SENTRIX_ZIG", ""), path_command("zig"), *([temporary / "ziglang/zig"] if temporary else [])])
    if not ndk and not zig:
        raise RuntimeError("No Android compiler found; set ANDROID_NDK_HOME or install Zig 0.13.0.")
    for abi in abis:
        ndk_triple, zig_target, clang_target, _, _ = ABIS[abi]
        output = BUILD / "native" / abi / "libsentrix.so"
        output.parent.mkdir(parents=True, exist_ok=True)
        if ndk:
            clang = next((path for path in ndk.glob("toolchains/llvm/prebuilt/*/bin/clang") if path.is_file()), None)
            if not clang:
                raise RuntimeError(f"NDK clang not found in {ndk}")
            command = [clang, f"--target={clang_target}", f"--sysroot={ndk / 'toolchains/llvm/prebuilt' / clang.parent.parent.name / 'sysroot'}", "-Wl,-z,max-page-size=16384"]
        else:
            stubs = (Path(os.environ["SENTRIX_NDK_STUBS"]) if os.environ.get("SENTRIX_NDK_STUBS") else (temporary / "ndk" if temporary else None))
            if not stubs or not (stubs / ndk_triple / "libc.so").is_file():
                raise RuntimeError("Zig requires NDK API 26 link stubs; set SENTRIX_NDK_STUBS or ANDROID_NDK_HOME.")
            stub = stubs / ndk_triple
            command = [zig, "cc", "-target", zig_target, "-ffreestanding", "-fno-builtin", "-nostdlib", "-Wl,-z,max-page-size=16384", "-Wl,-soname,libsentrix.so", stub / "crtbegin_so.o"]
            if abi == "armeabi-v7a":
                command.extend(["-mcpu=cortex_a8", "-mfpu=neon", "-mfloat-abi=softfp"])
        command.extend(["-std=c11", "-fPIC", "-fvisibility=hidden", "-O3", "-fomit-frame-pointer", "-Wall", "-Wextra", "-Werror", "-Wno-unused-parameter", "-Wno-unused-function", "-Wno-misleading-indentation", "-fno-stack-protector", f'-DSENTRIX_VERSION="{VERSION}"', "-I", ROOT / "native", "-shared", "-Wl,-soname,libsentrix.so", "-Wl,--strip-debug", *SOURCES])
        if ndk:
            command.extend(["-ldl", "-lm"])
        else:
            command.extend([stub / "libc.so", stub / "libdl.so", stub / "libm.so", stub / "crtend_so.o"])
        command.extend(["-o", output])
        run(command)
        verify_elf(output, abi)
        print(f"Built {abi}: {output}", flush=True)
        compile_legacy(abi, ndk, zig, temporary)


def elf_info(path: Path) -> tuple[int, int, int, list[str], list[str]]:
    data = path.read_bytes()
    if len(data) < 64 or data[:4] != b"\x7fELF" or data[4] not in (1, 2) or data[5] not in (1, 2):
        raise ValueError(f"Not a valid ELF file: {path}")
    bits = 64 if data[4] == 2 else 32
    order = "<" if data[5] == 1 else ">"
    header = struct.unpack_from(order + ("HHIQQQIHHHHHH" if bits == 64 else "HHIIIIIHHHHHH"), data, 16)
    machine, phoff, phsize, phcount = header[1], header[4], header[8], header[9]
    alignments, dynamic_offset, dynamic_size = [], None, 0
    for index in range(phcount):
        offset = phoff + index * phsize
        if bits == 64:
            kind, _, file_offset, _, _, file_size, _, alignment = struct.unpack_from(order + "IIQQQQQQ", data, offset)
        else:
            kind, file_offset, _, _, file_size, _, _, alignment = struct.unpack_from(order + "IIIIIIII", data, offset)
        if kind == 1:
            alignments.append(alignment)
        if kind == 2:
            dynamic_offset, dynamic_size = file_offset, file_size
    if dynamic_offset is None:
        raise ValueError(f"ELF has no dynamic segment: {path}")
    word = 8 if bits == 64 else 4
    dynamic = {}
    for offset in range(dynamic_offset, dynamic_offset + dynamic_size, 2 * word):
        tag, value = struct.unpack_from(order + ("qQ" if bits == 64 else "iI"), data, offset)
        if tag == 0:
            break
        dynamic.setdefault(tag, []).append(value)
    strings = dynamic.get(5, [None])[0]
    string_size = dynamic.get(10, [0])[0]
    if strings is None:
        raise ValueError(f"ELF has no dynamic string table: {path}")
    string_offset = None
    for index in range(phcount):
        offset = phoff + index * phsize
        if bits == 64:
            kind, _, file_offset, virtual, _, file_size, _, _ = struct.unpack_from(order + "IIQQQQQQ", data, offset)
        else:
            kind, file_offset, virtual, _, file_size, _, _, _ = struct.unpack_from(order + "IIIIIIII", data, offset)
        if kind == 1 and virtual <= strings < virtual + file_size:
            string_offset = file_offset + strings - virtual
            break
    if string_offset is None:
        raise ValueError(f"Could not locate ELF strings: {path}")
    table = data[string_offset:string_offset + string_size]
    def text(index: int) -> str:
        end = table.find(b"\0", index)
        return table[index:end if end >= 0 else len(table)].decode("utf-8", errors="replace")
    return machine, bits, max(alignments, default=0), [text(index) for index in dynamic.get(1, [])], [text(index) for index in dynamic.get(14, [])]


def elf_undefined(path: Path) -> set[str]:
    data = path.read_bytes()
    bits = 64 if data[4] == 2 else 32
    order = "<" if data[5] == 1 else ">"
    header = struct.unpack_from(order + ("HHIQQQIHHHHHH" if bits == 64 else "HHIIIIIHHHHHH"), data, 16)
    shoff, shsize, shcount = header[5], header[10], header[11]
    sections = []
    for index in range(shcount):
        section = struct.unpack_from(order + ("IIQQQQIIQQ" if bits == 64 else "IIIIIIIIII"), data, shoff + index * shsize)
        sections.append(section)
    for section in sections:
        if section[1] != 11:
            continue
        strings = sections[section[6]]
        table = data[strings[4]:strings[4] + strings[5]]
        names = set()
        for offset in range(section[4], section[4] + section[5], section[9]):
            if bits == 64:
                name, _, _, index, _, _ = struct.unpack_from(order + "IBBHQQ", data, offset)
            else:
                name, _, _, _, _, index = struct.unpack_from(order + "IIIBBH", data, offset)
            if index == 0 and name:
                end = table.find(b"\0", name)
                names.add(table[name:end if end >= 0 else len(table)].decode("utf-8", errors="replace"))
        return names
    return set()


def verify_elf(path: Path, abi: str, legacy: bool = False) -> None:
    machine, bits, alignment, needed, soname = elf_info(path)
    _, _, _, expected_machine, expected_bits = ABIS[abi]
    expected_name = "libsentrix_legacy.so" if legacy else "libsentrix.so"
    if (machine, bits) != (expected_machine, expected_bits):
        raise ValueError(f"Wrong ELF architecture for {abi}: machine={machine}, bits={bits}")
    if alignment < 16384:
        raise ValueError(f"{abi}: ELF LOAD alignment {alignment} is below 16 KiB")
    if soname != [expected_name]:
        raise ValueError(f"{abi}: unexpected SONAME: {soname}")
    if not {"libc.so", "libdl.so"}.issubset(needed):
        raise ValueError(f"{abi}: missing Bionic dependencies: {needed}")
    if legacy:
        if set(needed) - {"libc.so", "libdl.so", "libm.so", "liblog.so"}:
            raise ValueError(f"{abi}: unexpected legacy dependencies: {needed}")
        allowed = {"__cxa_atexit", "__cxa_finalize", "__register_atfork", "__android_log_print", "dlopen", "dlsym", "dlclose", "dlerror", "atof", "atoi", "calloc", "cosf", "fclose", "floorf", "fopen", "fprintf", "fread", "free", "fwrite", "getcwd", "getenv", "gettimeofday", "ldexpf", "malloc", "memcmp", "memcpy", "memmove", "memset", "powf", "printf", "puts", "realloc", "roundf", "setlocale", "sincosf", "sinf", "snprintf", "sprintf", "sqrtf", "stderr", "stdout", "strcat", "strchr", "strcmp", "strcpy", "strdup", "strlen", "strncat", "strncmp", "strncpy", "strrchr", "strstr", "strtod", "strtol", "vfprintf", "vprintf", "vsscanf"}
        unresolved = elf_undefined(path) - allowed
    else:
        allowed = {"__cxa_atexit", "__cxa_finalize", "__register_atfork", "dlopen", "dlsym", "dlclose", "dlerror", "dladdr", "open", "read", "close", "getenv", "malloc", "calloc", "realloc", "free", "memcpy", "memmove", "memset", "memcmp", "strlen", "strcmp", "strncmp", "strchr", "strrchr", "strstr", "strtol", "snprintf", "vsnprintf", "pthread_key_create", "pthread_getspecific", "pthread_setspecific",
                   # Pulled in by the NDK's arm64 atomics runtime; present on all supported API levels.
                   "getauxval", "__system_property_get"}
        unresolved = elf_undefined(path) - allowed
    if unresolved:
        raise ValueError(f"{abi}: unexpected unresolved symbols: {sorted(unresolved)}")


def compile_resources() -> Path:
    directory = BUILD / "generated"
    directory.mkdir(parents=True, exist_ok=True)
    flat = BUILD / "resources.zip"
    linked = BUILD / "linked.apk"
    manifest = BUILD / "AndroidManifest.xml"
    template = (ROOT / "android/AndroidManifest.xml").read_text(encoding="utf-8")
    manifest.write_text(
        template.replace("${SENTRIX_VERSION_CODE}", str(VERSION_CODE)).replace("${SENTRIX_VERSION_NAME}", VERSION),
        encoding="utf-8",
    )
    resources = BUILD / "res"
    shutil.rmtree(resources, ignore_errors=True)
    shutil.copytree(ROOT / "android/res", resources)
    # GitHub Actions sets GITHUB_REPOSITORY; the app's update and bug buttons use it.
    repository = os.environ.get("GITHUB_REPOSITORY", "")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        repository = ""
    strings = resources / "values/strings.xml"
    strings.write_text(strings.read_text(encoding="utf-8").replace("__GITHUB_REPOSITORY__", repository), encoding="utf-8")
    run([aapt2(), "compile", "--dir", resources, "-o", flat])
    run([aapt2(), "link", "-I", android_jar(), "--manifest", manifest, "--java", directory, "-o", linked, flat])
    return linked


def compile_java() -> Path:
    classes = BUILD / "classes"
    dex = BUILD / "dex"
    classes.mkdir(parents=True, exist_ok=True)
    dex.mkdir(parents=True, exist_ok=True)
    sources = [ROOT / "android/src/com/astraforge/sentrix/MainActivity.java", BUILD / "generated/com/astraforge/sentrix/R.java"]
    javac = java_compiler()
    if javac:
        run([javac, "-source", "7", "-target", "7", "-encoding", "UTF-8", "-classpath", android_jar(), "-d", classes, *sources])
    else:
        compiler = ecj()
        if not compiler:
            raise RuntimeError("javac or ECJ not found; install a JDK or set SENTRIX_ECJ_JAR.")
        run([java(), "-jar", compiler, "-proc:none", "-7", "-encoding", "UTF-8", "-cp", android_jar(), "-d", classes, *sources])
    files = sorted(classes.rglob("*.class"))
    if not files:
        raise RuntimeError("Java compiler produced no classes")
    run([java(), "-cp", android_tool_jar("d8.jar"), "com.android.tools.r8.D8", "--min-api", "26", "--lib", android_jar(), "--output", dex, *files])
    if not (dex / "classes.dex").is_file():
        raise RuntimeError("D8 did not produce classes.dex")
    return dex / "classes.dex"


def aligned_info(output: zipfile.ZipFile, name: str, alignment: int, compression: int, original: zipfile.ZipInfo | None = None) -> zipfile.ZipInfo:
    if original:
        info = zipfile.ZipInfo(original.filename, original.date_time)
        info.external_attr = original.external_attr
        info.create_system = original.create_system
        info.internal_attr = original.internal_attr
        info.comment = original.comment
        info.extra = original.extra
    else:
        info = zipfile.ZipInfo(name, (2024, 1, 1, 0, 0, 0))
        info.external_attr = 0o100644 << 16
    info.compress_type = compression
    filename_bytes = name.encode("utf-8")
    if any(ord(char) > 127 for char in name):
        info.flag_bits |= 0x800
    base = len(info.extra)
    offset = output.fp.tell() + 30 + len(filename_bytes) + base
    padding = (-offset) % alignment
    if padding and padding < 4:
        padding += alignment
    if padding:
        info.extra += struct.pack("<HH", 0xD935, padding - 4) + b"\0" * (padding - 4)
    return info


def assemble(linked: Path, dex: Path, abis: list[str]) -> Path:
    unsigned = BUILD / "unsigned.apk"
    with zipfile.ZipFile(linked) as source, zipfile.ZipFile(unsigned, "w", allowZip64=True) as output:
        for item in source.infolist():
            if item.filename in ("classes.dex",) or item.filename.startswith("lib/"):
                continue
            alignment = 4 if item.compress_type == zipfile.ZIP_STORED else 1
            info = aligned_info(output, item.filename, alignment, item.compress_type, item)
            output.writestr(info, source.read(item), compress_type=item.compress_type)
        output.writestr(aligned_info(output, "classes.dex", 4, zipfile.ZIP_STORED), dex.read_bytes(), compress_type=zipfile.ZIP_STORED)
        for name, path in (("assets/licenses/gl4es-LICENSE.txt", ROOT / "third_party/gl4es/LICENSE"), ("assets/licenses/Sentrix-LICENSE.txt", ROOT / "LICENSE")):
            output.writestr(aligned_info(output, name, 4, zipfile.ZIP_STORED), path.read_bytes(), compress_type=zipfile.ZIP_STORED)
        for abi in abis:
            for library in ("libsentrix.so", "libsentrix_legacy.so"):
                path = BUILD / "native" / abi / library
                if not path.is_file():
                    raise RuntimeError(f"Missing native library: {path}; run 'make android' first.")
                name = f"lib/{abi}/{library}"
                output.writestr(aligned_info(output, name, 16384, zipfile.ZIP_STORED), path.read_bytes(), compress_type=zipfile.ZIP_STORED)
    return unsigned


def signing() -> tuple[Path, str, str, str]:
    explicit = os.environ.get("SENTRIX_KEYSTORE")
    if explicit:
        path = Path(explicit)
        if not path.is_file():
            raise RuntimeError(f"Keystore does not exist: {path}")
        alias = os.environ.get("SENTRIX_KEY_ALIAS", "sentrix")
        password = os.environ.get("SENTRIX_KEYSTORE_PASSWORD")
        key_password = os.environ.get("SENTRIX_KEY_PASSWORD", password)
        if not password or not key_password:
            raise RuntimeError("Set SENTRIX_KEYSTORE_PASSWORD and SENTRIX_KEY_PASSWORD for your keystore.")
        return path, alias, password, key_password
    # Kept outside build/ so "make clean" does not change the key: Android only
    # installs an update when it is signed with the same key as before.
    path = Path.home() / ".sentrix/signing/sentrix-debug.jks"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.is_file():
        run([keytool(), "-genkeypair", "-keystore", path, "-storetype", "JKS", "-storepass", "android", "-keypass", "android", "-alias", "sentrix", "-keyalg", "RSA", "-keysize", "2048", "-validity", "10000", "-dname", "CN=Sentrix Development,O=AstraForge,C=IN"])
    return path, "sentrix", "android", "android"


def package(abis: list[str]) -> Path:
    compile_native(abis)
    linked = compile_resources()
    dex = compile_java()
    unsigned = assemble(linked, dex, abis)
    keystore, alias, password, key_password = signing()
    env = dict(os.environ, SENTRIX_KEYSTORE_PASSWORD=password, SENTRIX_KEY_PASSWORD=key_password)
    DIST.mkdir(parents=True, exist_ok=True)
    if APK.exists():
        APK.unlink()
    sign = [java(), "-jar", android_tool_jar("apksigner.jar"), "sign", "--ks", keystore, "--ks-key-alias", alias, "--ks-pass", "env:SENTRIX_KEYSTORE_PASSWORD", "--key-pass", "env:SENTRIX_KEY_PASSWORD", "--min-sdk-version", "26", "--v1-signing-enabled", "true", "--v2-signing-enabled", "true", "--v3-signing-enabled", "true", "--out", APK, unsigned]
    at = sign.index("sign") + 1
    try:
        # build-tools 35+ rewrites library alignment unless told to keep our 16 KiB one.
        run([*sign[:at], "--alignment-preserved", "true", *sign[at:]], env=env)
    except subprocess.CalledProcessError:
        print("apksigner has no --alignment-preserved; signing without it", flush=True)
        run(sign, env=env)
    verify(APK, abis)
    ARTIFACT.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(APK, ARTIFACT)
    return APK


def verify(apk: Path, abis: list[str] | None = None) -> None:
    if not apk.is_file():
        raise RuntimeError(f"APK not found: {apk}; run 'make package' first.")
    apk_data = apk.read_bytes()
    with zipfile.ZipFile(apk) as package_zip:
        names = set(package_zip.namelist())
        if not {"AndroidManifest.xml", "resources.arsc", "classes.dex", "assets/licenses/gl4es-LICENSE.txt", "assets/licenses/Sentrix-LICENSE.txt"}.issubset(names):
            raise ValueError("APK is missing the Android manifest, resources or DEX")
        present = sorted({name.split("/")[1] for name in names if name.startswith("lib/") and name.endswith("/libsentrix.so")})
        if not present or (abis and set(present) != set(abis)):
            raise ValueError(f"Unexpected APK ABIs: {present}; expected {abis or list(ABIS)}")
        for abi in present:
            if abi not in ABIS:
                raise ValueError(f"Unknown ABI: {abi}")
            for library in ("libsentrix.so", "libsentrix_legacy.so"):
                name = f"lib/{abi}/{library}"
                if name not in names:
                    raise ValueError(f"APK is missing {name}")
                item = package_zip.getinfo(name)
                header = struct.unpack_from("<IHHHHHIIIHH", apk_data, item.header_offset)
                data_offset = item.header_offset + 30 + header[-2] + header[-1]
                if item.compress_type != zipfile.ZIP_STORED or data_offset % 16384:
                    raise ValueError(f"{abi} {library} is compressed or not 16 KiB aligned (method={item.compress_type}, offset={data_offset})")
                temporary = BUILD / "verify" / abi / library
                temporary.parent.mkdir(parents=True, exist_ok=True)
                temporary.write_bytes(package_zip.read(item))
                verify_elf(temporary, abi, legacy=library=="libsentrix_legacy.so")
        if package_zip.testzip() is not None:
            raise ValueError("APK contains corrupt ZIP data")
    run([java(), "-jar", android_tool_jar("apksigner.jar"), "verify", "--verbose", "--min-sdk-version", "26", apk])
    print(f"Verified {apk} ({', '.join(present)})", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("native", "apk", "verify"))
    parser.add_argument("--abi", choices=tuple(ABIS), action="append", help="repeat to restrict native/APK ABIs; default: all four")
    parser.add_argument("--apk", type=Path, help="APK to verify; default: dist output, then the downloadable artifact")
    args = parser.parse_args()
    abis = list(dict.fromkeys(args.abi)) if args.abi else list(ABIS)
    if args.action == "native":
        compile_native(abis)
    elif args.action == "apk":
        print(package(abis))
    else:
        default = APK if APK.is_file() or not ARTIFACT.is_file() else ARTIFACT
        verify(args.apk or default, abis if args.abi else None)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Sentrix build failed: {error}", file=sys.stderr)
        sys.exit(1)
