"""Stage assets and build the Papa Sangre II Android APK.

Usage:
    python3 tools/build_android.py              # builds release APK (arm64-v8a + x86_64)
    python3 tools/build_android.py --debug      # builds debug APK
    python3 tools/build_android.py --abis arm64-v8a
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

ANDROID_DIR = os.path.join(ROOT, 'android')
APP_MAIN = os.path.join(ANDROID_DIR, 'app', 'src', 'main')
ASSETS_DIR = os.path.join(APP_MAIN, 'assets')
PYTHON_DIR = os.path.join(APP_MAIN, 'python')
DIST_DIR = os.path.join(ROOT, 'dist')


def sync_python_sources() -> None:
    src = os.path.join(ROOT, 'papasangre2')
    dst = os.path.join(PYTHON_DIR, 'papasangre2')
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    os.makedirs(PYTHON_DIR, exist_ok=True)
    shutil.copytree(
        src,
        dst,
        ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '*.pyo'),
    )
    print(f'Synced Python package to {dst}')


def stage_assets() -> None:
    os.makedirs(os.path.join(ASSETS_DIR, 'hrtf'), exist_ok=True)
    pak_src = os.path.join(ROOT, 'build', 'gamedata.pak')
    if not os.path.isfile(pak_src):
        from tools.build_exes import prepare_game_data           # noqa: PLC0415
        prepare_game_data()
    pak_dst = os.path.join(ASSETS_DIR, 'gamedata.pak')
    shutil.copy2(pak_src, pak_dst)
    print(f'Staged gamedata.pak ({os.path.getsize(pak_dst) / 1e6:.1f} MB)')

    hrtf_dst = os.path.join(ASSETS_DIR, 'hrtf', 'papa_ircam_1050.mhr')
    hrtf_src = os.path.join(ROOT, 'build', 'hrtf', 'papa_ircam_1050.mhr')
    if os.path.isfile(hrtf_src):
        shutil.copy2(hrtf_src, hrtf_dst)
    if not os.path.isfile(hrtf_dst):
        raise SystemExit(f'Missing HRTF dataset: {hrtf_dst}')
    print(f'Staged HRTF dataset ({os.path.getsize(hrtf_dst) / 1024:.1f} KB)')


def ensure_local_properties() -> None:
    lp = os.path.join(ANDROID_DIR, 'local.properties')
    if os.path.isfile(lp):
        return
    sdk = os.environ.get('ANDROID_HOME') or os.environ.get('ANDROID_SDK_ROOT')
    if sdk and os.path.isdir(sdk):
        with open(lp, 'w', encoding='utf-8') as fh:
            fh.write(f'sdk.dir={sdk}\n')
        print(f'Wrote {lp} -> {sdk}')


def main() -> int:
    parser = argparse.ArgumentParser(description='Build Papa Sangre II Android APK')
    parser.add_argument('--debug', action='store_true', help='Build debug APK instead of release')
    parser.add_argument('--abis', default='arm64-v8a,x86_64',
                        help='Comma-separated ABIs (default: arm64-v8a,x86_64)')
    parser.add_argument('--stage-only', action='store_true',
                        help='Only stage Python sources and assets without invoking Gradle')
    args = parser.parse_args()

    sync_python_sources()
    stage_assets()
    ensure_local_properties()

    if args.stage_only:
        return 0

    task = 'assembleDebug' if args.debug else 'assembleRelease'
    gradle_cmd = shutil.which('gradle') or os.path.join(ANDROID_DIR, 'gradlew')
    cmd = [
        gradle_cmd,
        task,
        f'-Pabis={args.abis}',
        f'-PbuildPython={sys.executable}',
        '--no-daemon',
    ]
    print('Running:', ' '.join(cmd))
    subprocess.run(cmd, cwd=ANDROID_DIR, check=True)

    variant = 'debug' if args.debug else 'release'
    apk_dir = os.path.join(ANDROID_DIR, 'app', 'build', 'outputs', 'apk', variant)
    apks = [f for f in os.listdir(apk_dir) if f.endswith('.apk')]
    if not apks:
        raise SystemExit(f'No APK found in {apk_dir}')
    src_apk = os.path.join(apk_dir, apks[0])
    os.makedirs(DIST_DIR, exist_ok=True)
    out_name = 'PapaSangreII-Android-debug.apk' if args.debug else 'PapaSangreII-Android.apk'
    dst_apk = os.path.join(DIST_DIR, out_name)
    shutil.copy2(src_apk, dst_apk)
    print(f'APK ready: {dst_apk} ({os.path.getsize(dst_apk) / 1e6:.1f} MB)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
