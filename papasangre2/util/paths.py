"""Resolve resource paths the same way whether running from source or frozen.

PyInstaller unpacks a one-file build into a temporary directory and points
``sys._MEIPASS`` at it.  Everything the game loads at runtime — the OpenAL DLL,
the recovered HRTF, the audio tree — goes through here so the two cases behave
identically.
"""

from __future__ import annotations

import os
import sys
import tempfile

FROZEN = getattr(sys, 'frozen', False)

_ANDROID_RESOURCE_ROOT: str | None = None
_ANDROID_WRITABLE_ROOT: str | None = None
_ANDROID_NATIVE_LIB_DIR: str | None = None


def configure_android(resource_dir: str, writable_dir: str,
                      native_lib_dir: str = '') -> None:
    """Configure runtime directories when embedded in an Android APK."""
    global _ANDROID_RESOURCE_ROOT, _ANDROID_WRITABLE_ROOT, _ANDROID_NATIVE_LIB_DIR
    _ANDROID_RESOURCE_ROOT = resource_dir
    _ANDROID_WRITABLE_ROOT = writable_dir
    _ANDROID_NATIVE_LIB_DIR = native_lib_dir or None


def resource_root() -> str:
    """Directory holding bundled data files."""
    if _ANDROID_RESOURCE_ROOT:
        return _ANDROID_RESOURCE_ROOT
    env_res = os.environ.get('PS2_RESOURCE_ROOT')
    if env_res:
        return env_res
    if FROZEN:
        return getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def writable_root() -> str:
    """Directory we may write to (config, saves, logs).

    A one-file build's resource root is a temporary directory that disappears on
    exit, so anything that must persist goes beside the executable.  On the
    Mac, though, a quarantined .app can be run from a *translocated* read-only
    mount (Gatekeeper's App Translocation), where nothing inside the bundle is
    writable — so there the equivalent of "next to the executable" is the
    application-support directory, which is where Mac apps keep per-user
    state.  Windows keeps the exact behaviour it has always had.
    """
    if _ANDROID_WRITABLE_ROOT:
        os.makedirs(_ANDROID_WRITABLE_ROOT, exist_ok=True)
        return _ANDROID_WRITABLE_ROOT
    env_wr = os.environ.get('PS2_WRITABLE_ROOT')
    if env_wr:
        os.makedirs(env_wr, exist_ok=True)
        return env_wr
    if FROZEN:
        from . import host                                   # noqa: PLC0415
        if host.MAC:
            base = (os.environ.get('HOME') or os.path.expanduser('~'))
            return os.path.join(base, 'Library', 'Application Support',
                                'Papa Sangre II')
        exe_dir = os.path.dirname(sys.executable)
        if running_from_throwaway():
            base = os.environ.get('LOCALAPPDATA') or os.path.expanduser('~')
            return os.path.join(base, 'Papa Sangre II')
        return exe_dir
    return resource_root()


def running_from_throwaway() -> bool:
    """True when the executable sits somewhere Windows will delete.

    Double-clicking the exe **inside** the downloaded zip does not extract it.
    Explorer unpacks to a folder under ``%TEMP%`` and runs it from there, so a
    save written beside the executable goes into that folder and is thrown
    away with it.  What the player sees is a game that remembers nothing, no
    matter how far they get - reported as "the game saves nothing" and easy to
    mistake for the save code being broken, when the save code has already
    written the file and it is the folder that is temporary.

    The same answer covers an executable somewhere it may not write at all,
    like Program Files: better a save in the user's own directory than no save
    and no way to tell.
    """
    if not FROZEN:
        return False
    exe_dir = os.path.dirname(sys.executable)
    try:
        tmp = os.path.realpath(tempfile.gettempdir())
        here = os.path.realpath(exe_dir)
        if os.path.commonpath([here, tmp]) == tmp:
            return True
    except (OSError, ValueError):
        pass                      # different drives, or a path we cannot read
    return not _can_write(exe_dir)


def _can_write(d: str) -> bool:
    """Whether a file can actually be created in ``d``.

    ``os.access`` lies often enough on Windows to be worth not trusting, so
    this writes something and removes it again.
    """
    probe = os.path.join(d, '.papasangre2_write_test')
    try:
        with open(probe, 'w', encoding='utf-8') as fh:
            fh.write('')
        os.remove(probe)
        return True
    except OSError:
        return False


def resource(*parts: str) -> str:
    return os.path.join(resource_root(), *parts)


def openal_dll() -> str:
    """The OpenAL Soft library to load, platform for platform.

    Windows keeps the exact names it has always had - ``soft_oal.dll``, at the
    frozen root first (PyInstaller's ``--add-binary`` puts it there), then the
    source-tree vendor directory.  The Mac carries the same OpenAL Soft built
    as ``libopenal.dylib`` in ``vendor/openal-mac``, with the same order of
    preference.  Android loads ``libopenal.so`` from the APK's native lib dir.
    """
    from . import host                                       # noqa: PLC0415
    if host.ANDROID or _ANDROID_NATIVE_LIB_DIR or os.environ.get('PS2_NATIVE_LIB_DIR'):
        native_dir = _ANDROID_NATIVE_LIB_DIR or os.environ.get('PS2_NATIVE_LIB_DIR', '')
        candidates = []
        if native_dir:
            candidates.append(os.path.join(native_dir, 'libopenal.so'))
        candidates.append(resource('libopenal.so'))
        for candidate in candidates:
            if os.path.exists(candidate):
                return candidate
        return 'libopenal.so'
    if host.MAC:
        for candidate in (resource('libopenal.dylib'),
                          resource('vendor', 'openal-mac',
                                   'libopenal.dylib')):
            if os.path.exists(candidate):
                return candidate
        return resource('vendor', 'openal-mac', 'libopenal.dylib')
    for candidate in (resource('soft_oal.dll'),
                      resource('vendor', 'openal', 'soft_oal.dll')):
        if os.path.exists(candidate):
            return candidate
    return resource('vendor', 'openal', 'soft_oal.dll')


def hrtf_dir() -> str:
    for candidate in (resource('hrtf'), resource('build', 'hrtf')):
        if os.path.isdir(candidate):
            return candidate
    return resource('build', 'hrtf')


def config_dir() -> str:
    """Where the player's own settings live, next to the executable.

    Keys, options, the outdoor reverb choice and the save file.  Things a
    person is meant to be able to open and change.
    """
    d = os.path.join(writable_root(), 'config')
    os.makedirs(d, exist_ok=True)
    return d


def config_path() -> str:
    """Where OpenAL Soft's own ``alsoft.ini`` goes - **not** next to the game.

    This file is not a setting, it is plumbing: it is rewritten from scratch on
    every start, and its ``hrtf-paths`` is an absolute path to wherever this
    run unpacked itself, so it is meaningless on any other machine and stale
    within seconds on this one.  Worse, it offers ``hrtf = true`` as something
    editable, and this game is the HRTF - switching it off leaves you with a
    flat mix and no way to tell why.

    So it is written into the system temp directory, where it does the job
    OpenAL needs and is not presented to anyone as a knob to turn.
    """
    from . import host                                       # noqa: PLC0415
    if host.ANDROID or _ANDROID_WRITABLE_ROOT:
        d = os.path.join(writable_root(), 'openal')
        os.makedirs(d, exist_ok=True)
        return os.path.join(d, 'alsoft.ini')
    d = os.path.join(tempfile.gettempdir(), 'papasangre2')
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        d = tempfile.gettempdir()
    return os.path.join(d, 'alsoft.ini')


BUNDLE_NAME = 'Papa Sangre II.app'


def game_bundle() -> str:
    """The original app's data: ``levels/``, ``meta/`` and ``sounds/``.

    Frozen builds carry it encrypted in the exe (``assets/pack.py``), served
    as if it were ``gamedata/``; an older build carried the loose files there;
    from source it is the extraction in ``reference/``.
    """
    from . import host                                       # noqa: PLC0415
    from ..assets import pack                                # noqa: PLC0415
    if pack.mounted():
        return resource('gamedata')
    if FROZEN or host.ANDROID or _ANDROID_RESOURCE_ROOT:
        if pack.auto_mount(resource('gamedata')):
            return resource('gamedata')
    for base in (resource('gamedata'), resource('reference', 'Payload', BUNDLE_NAME)):
        if os.path.isdir(base):
            return base
    return resource('reference', 'Payload', BUNDLE_NAME)


def game_audio(*parts: str) -> str:
    """A file inside the original app bundle."""
    return os.path.join(game_bundle(), *parts)
