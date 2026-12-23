"""Thread-safe mobile session driving Papa Sangre II from Android (Chaquopy).

Runs a dedicated 100 Hz simulation thread that owns the OpenAL Soft context
and game state, while exposing simple, thread-safe command methods to Kotlin:

* Native menus rendered in Kotlin (TalkBack & touch friendly) while audio
  atmosphere, UI button sounds, and localized speech run in sync.
* Full mobile gameplay inputs: left/right foot, smart auto-alternating walk
  (hold or single-tap), jump, left/right hand, clap, multi-touch chord
  resolution, swipe turning, gravity-projected gyroscope yaw turning, hold
  turn buttons, real accelerometer shake + shake button, phone orientation
  (portrait / landscape / flat), headphone unplug, skip, status hint, and pause.
* Live control-gate feedback (visual + spoken Turkish/English unlock cues)
  and live compass direction updates.
"""

from __future__ import annotations

import json
import math
import os
import queue
import threading
import time
import traceback

from . import __version__, i18n
from .accessibility import speech as speech_mod
from .assets import pack
from .assets.nib import text_views
from .audio import loader as audio_loader
from .audio.bank import SoundBank
from .audio.engine import AudioEngine
from .core.game import Game
from .input.chords import ChordResolver
from .input.interpreter import LEFT, ON, RIGHT
from .save import GameProgress
from .shell import (
    about_menu,
    achievement_text,
    achievements_menu,
    adios_menu,
    guide_menu,
    level_complete_menu,
    level_failed_menu,
    level_menu,
    main_menu,
    pause_menu,
    settings_menu,
)
from .tutorial import mobile_about, mobile_lines
from .util import paths, sysaudio
from .util.settings import Settings

FRAME_DT = 0.01
AUTO_WALK_INTERVAL = 0.42          # ~143 steps/min: brisk walk, safely below trip threshold


class MobileSession:
    """Single-thread engine controller bridged to Android Kotlin."""

    def __init__(self, listener=None) -> None:
        self.listener = listener
        self._cmd_q: queue.Queue = queue.Queue()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

        self.engine: AudioEngine | None = None
        self.settings: Settings | None = None
        self.progress: GameProgress | None = None
        self.game: Game | None = None
        self.chords = ChordResolver()
        self.base: str = ''

        # State machine
        self.mode: str = 'loading'     # loading | splash | menu | playing | quit
        self.menu_kind: str = ''       # main | levels | guide | settings | achievements | about | pause | win | lose | adios
        self.menu = None
        self._return_to_pause: bool = False
        self._splash_sound = None
        self._splash_started: float = 0.0

        # Live gameplay inputs
        self._hold_left: bool = False
        self._hold_right: bool = False
        self._hold_auto_walk: bool = False
        self._next_auto_foot: str = LEFT
        self._last_auto_step_at: float = 0.0
        self._pending_turn_rad: float = 0.0
        self._last_hud_sig = None
        self._prev_gates = (False, False, False, False)   # (rotate, walk, hands, jump)
        self._app_paused: bool = False
        self._paused_by_lifecycle: bool = False

    # ------------------------------------------------------------ lifecycle
    def start(
        self,
        resource_dir: str,
        writable_dir: str,
        native_lib_dir: str,
        apk_path: str = '',
        pak_offset: int = 0,
        pak_length: int = 0,
        pak_file: str = '',
        audio_decoder=None,
        speech_bridge=None,
        mono_checker=None,
        haptic_fn=None,
    ) -> None:
        """Configure Android bridges and start the 100 Hz engine thread."""
        os.environ['PS2_ANDROID'] = '1'
        paths.configure_android(resource_dir, writable_dir, native_lib_dir)

        gamedata_root = paths.resource('gamedata')
        if apk_path and pak_length > 0:
            pack.mount_apk_slice(apk_path, int(pak_offset), int(pak_length), gamedata_root)
        elif pak_file and os.path.isfile(pak_file):
            pack.mount_file(pak_file, gamedata_root)

        if audio_decoder is not None:
            def _decode_bridge(raw: bytes, path: str):
                res = audio_decoder.decode(raw, path)
                pcm = res.getPcm() if hasattr(res, 'getPcm') else res.pcm
                rate = res.getSampleRate() if hasattr(res, 'getSampleRate') else res.sampleRate
                ch = res.getChannels() if hasattr(res, 'getChannels') else res.channels
                return (bytes(pcm), int(rate), int(ch))

            def _probe_bridge(raw: bytes, path: str) -> float:
                return float(audio_decoder.probeDuration(raw, path))

            audio_loader.set_android_decoder(_decode_bridge, _probe_bridge)

        if speech_bridge is not None:
            speech_mod.set_android_speech(
                lambda text, interrupt=False: speech_bridge.speak(str(text), bool(interrupt)),
                lambda: speech_bridge.cancel(),
            )

        if mono_checker is not None:
            sysaudio.set_android_mono_checker(lambda: bool(mono_checker.isMonoEnabled()))

        self._haptic_fn = haptic_fn
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, name='ps2-engine', daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._cmd_q.put(('shutdown', None))
        self._stop_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2.0)

    # ------------------------------------------------- commands from Kotlin
    def select_menu_item(self, index: int) -> None:
        self._cmd_q.put(('menu_select', int(index)))

    def adjust_menu_item(self, index: int, delta: float) -> None:
        self._cmd_q.put(('menu_adjust', (int(index), float(delta))))

    def navigate_back(self) -> None:
        self._cmd_q.put(('back', None))

    def skip_splash(self) -> None:
        self._cmd_q.put(('skip_splash', None))

    def send_action(self, action: str, phase: str = 'down') -> None:
        self._cmd_q.put(('action', (str(action), str(phase))))

    def set_auto_walk_hold(self, held: bool) -> None:
        self._cmd_q.put(('auto_walk_hold', bool(held)))

    def step_auto_foot(self) -> None:
        self._cmd_q.put(('auto_step', None))

    def set_turn_hold(self, direction: str, held: bool) -> None:
        self._cmd_q.put(('turn_hold', (str(direction), bool(held))))

    def add_turn_radians(self, radians: float) -> None:
        self._cmd_q.put(('turn_delta', float(radians)))

    def trigger_shake(self) -> None:
        self._cmd_q.put(('shake', None))

    def set_phone_orientation(self, orientation: str) -> None:
        self._cmd_q.put(('orientation', str(orientation)))

    def cycle_phone_orientation(self) -> None:
        self._cmd_q.put(('cycle_orientation', None))

    def trigger_unplug_headphones(self) -> None:
        self._cmd_q.put(('unplug', None))

    def trigger_skip(self) -> None:
        self._cmd_q.put(('skip', None))

    def trigger_pause(self) -> None:
        self._cmd_q.put(('pause', None))

    def speak_status_hint(self) -> None:
        self._cmd_q.put(('status_hint', None))

    def on_app_pause(self) -> None:
        self._cmd_q.put(('lifecycle_pause', None))

    def on_app_resume(self) -> None:
        self._cmd_q.put(('lifecycle_resume', None))

    def request_state(self) -> None:
        self._cmd_q.put(('emit_state', None))

    # ------------------------------------------------------------ callbacks
    def _say(self, text: str, interrupt: bool = True) -> None:
        if not text:
            return
        if self.listener is not None:
            try:
                self.listener.onSpeak(str(text), bool(interrupt))
            except Exception:                                    # noqa: BLE001
                pass

    def _rumble(self) -> None:
        if self.settings is not None and not self.settings.haptics:
            return
        if self._haptic_fn is not None:
            try:
                self._haptic_fn.rumble()
            except Exception:                                    # noqa: BLE001
                pass

    def _emit_state(self) -> None:
        if self.listener is None:
            return
        payload = self._snapshot()
        try:
            self.listener.onStateChanged(json.dumps(payload, ensure_ascii=False))
        except Exception:                                        # noqa: BLE001
            pass

    def _emit_error(self, msg: str) -> None:
        if self.listener is not None:
            try:
                self.listener.onError(str(msg))
            except Exception:                                    # noqa: BLE001
                pass

    def _live_controls(self) -> tuple[bool, bool, bool, bool, bool, bool, bool, int]:
        if self.game is None:
            return (False, False, False, False, False, False, False, 0)
        mi = self.game.interpreter
        tripped = (mi.player_state == 3)
        can_rot = bool(mi.player_can_rotate)
        can_walk = bool(mi.player_can_walk and not tripped)
        can_hands = bool(mi.player_can_use_hands and not tripped)
        can_jump = bool(mi.player_can_jump and not tripped)
        left_ready = bool(can_walk and mi.feet.get(LEFT) == ON)
        right_ready = bool(can_walk and mi.feet.get(RIGHT) == ON)
        bearing = 0
        if self.game.level is not None and self.game.level.player is not None:
            bearing = int(round(self.game.level.player.bearing_degrees)) % 360
        return (can_rot, can_walk, can_hands, can_jump, left_ready, right_ready, tripped, bearing)

    def _status_text(self, lang: str, can_rot: bool, can_walk: bool,
                     can_hands: bool, can_jump: bool, tripped: bool,
                     skip_available: bool) -> str:
        if tripped:
            return i18n.t('status_tripped', lang=lang)
        active = []
        if can_rot:
            active.append(i18n.t('ctrl_turn', lang=lang))
        if can_walk:
            active.append(i18n.t('ctrl_walk', lang=lang))
        if can_hands:
            active.append(i18n.t('ctrl_hands', lang=lang))
        if can_jump:
            active.append(i18n.t('ctrl_jump', lang=lang))
        if not active:
            return i18n.t('status_listen_skip' if skip_available else 'status_listen', lang=lang)
        return i18n.t('status_ready', lang=lang, controls=', '.join(active))

    def _snapshot(self) -> dict:
        lang = self.settings.language if self.settings else i18n.get_language()
        turn_mode = self.settings.turn_mode if self.settings else 'swipe'
        haptics = self.settings.haptics if self.settings else True
        items = []
        title = 'Papa Sangre II'
        intro = ''
        cancellable = False
        if self.menu is not None and self.mode in ('menu', 'paused', 'after_level'):
            title = self.menu.title
            intro = self.menu.intro
            cancellable = bool(self.menu.cancellable)
            for idx, item in enumerate(self.menu.items):
                items.append({
                    'index': idx,
                    'label': item.label,
                    'action': item.action,
                    'enabled': bool(item.enabled),
                    'adjustable': item.adjust is not None and item.action == 'adjust',
                    'toggleable': item.adjust is not None and item.action in ('toggle', 'cycle'),
                })
        level_name = self.game.level_name if self.game else ''
        level_title = self.game.title(level_name) if (self.game and level_name) else ''
        orientation = (self.game.phone.orientation or 'flat') if self.game else 'flat'
        skip_available = bool(self.game.skip_button) if self.game else False
        can_rot, can_walk, can_hands, can_jump, left_ready, right_ready, tripped, bearing = (
            self._live_controls()
        )
        compass = i18n.compass_name(bearing, lang=lang)
        status_text = self._status_text(
            lang, can_rot, can_walk, can_hands, can_jump, tripped, skip_available
        )
        return {
            'mode': 'menu' if self.mode in ('menu', 'paused', 'after_level') else self.mode,
            'menuKind': self.menu_kind,
            'title': title,
            'intro': intro,
            'cancellable': cancellable,
            'language': lang,
            'turnMode': turn_mode,
            'haptics': haptics,
            'levelName': level_name,
            'levelTitle': level_title,
            'skipAvailable': skip_available,
            'phoneOrientation': orientation,
            'canRotate': can_rot,
            'canWalk': can_walk,
            'canHands': can_hands,
            'canJump': can_jump,
            'leftFootReady': left_ready,
            'rightFootReady': right_ready,
            'tripped': tripped,
            'bearingDeg': bearing,
            'compass': compass,
            'statusText': status_text,
            'items': items,
        }

    # --------------------------------------------------------- engine loop
    def _init_engine(self) -> None:
        self.base = paths.game_bundle()
        self.settings = Settings()
        i18n.set_language(self.settings.language)
        self.progress = GameProgress()

        self.engine = AudioEngine(period_size=512)
        try:
            self.engine.open(require_hrtf=True)
        except Exception:                                        # noqa: BLE001
            self.engine.open(require_hrtf=False)

        menu_bank = SoundBank(self.engine, self.base)
        menu_bank.load_playlist('ps2_menu')

        def bank_factory(name: str):
            b = SoundBank(self.engine, self.base)
            b.load_playlist(name)
            return b

        self.game = Game(
            self.base,
            self.progress,
            self.settings,
            bank_factory,
            menu_bank=menu_bank,
            say=lambda txt: self._say(txt, interrupt=False),
            rumble=self._rumble,
            engine=self.engine,
            tutorial_lines=mobile_lines(self.settings.language, self.settings.turn_mode),
        )
        for warning in sysaudio.warnings_for(self.engine.device_name):
            self._say(warning, interrupt=False)

        self._enter_splash()

    def _refresh_tutorials(self) -> None:
        if self.game is not None and self.settings is not None:
            self.game.tutorial_lines = mobile_lines(
                self.settings.language, self.settings.turn_mode
            )

    def _enter_splash(self) -> None:
        self.mode = 'splash'
        self.menu = None
        self.menu_kind = ''
        self._splash_started = time.perf_counter()
        self._say(i18n.t('splash_credit'), interrupt=True)
        self.game.play_ui_sound('papa_engine_splash_UOS')
        self._splash_sound = (
            self.game.menu_bank.sound('papa_engine_splash_UOS')
            if self.game.menu_bank else None
        )
        self._emit_state()

    def _enter_main_menu(self, start_atmos: bool = True) -> None:
        if start_atmos:
            self.game.play_menu_atmos()
        titles = {n: e.title for n, e in self.game.hub.items()}
        self._return_to_pause = False
        self._open_menu(
            'main',
            main_menu(self.progress, titles=titles, mobile=True, lang=self.settings.language),
            mode='menu',
        )

    def _open_menu(self, kind: str, menu, mode: str = 'menu', speak: bool = True) -> None:
        self.mode = mode
        self.menu_kind = kind
        self.menu = menu
        self._emit_state()
        if speak and menu is not None:
            self._say(menu.announce(), interrupt=True)

    def _open_about(self) -> None:
        texts = []
        nib = os.path.join(self.base, 'CreditsViewController.nib')
        if pack.isfile(nib):
            try:
                texts = text_views(nib)
            except Exception:                                    # noqa: BLE001
                texts = []
        note = mobile_about(self.settings.language)
        self._open_menu(
            'about',
            about_menu(list(reversed(texts)), note, __version__, lang=self.settings.language),
            mode='menu',
        )

    def _start_level(self, name: str) -> None:
        self.progress.player_did_unlock_level(name)
        self.chords.clear()
        self._hold_left = False
        self._hold_right = False
        self._hold_auto_walk = False
        self._next_auto_foot = LEFT
        self._last_auto_step_at = 0.0
        self._pending_turn_rad = 0.0
        self._last_hud_sig = None
        self._return_to_pause = False
        self.menu = None
        self.menu_kind = ''
        self.mode = 'playing'
        self._refresh_tutorials()
        self.game.load(name)
        mi = self.game.interpreter
        self._prev_gates = (
            bool(mi.player_can_rotate),
            bool(mi.player_can_walk),
            bool(mi.player_can_use_hands),
            bool(mi.player_can_jump),
        )
        self._emit_state()

    def _pause_game(self) -> None:
        if self.mode != 'playing':
            return
        self.game.pause()
        self.chords.clear()
        self._hold_left = False
        self._hold_right = False
        self._hold_auto_walk = False
        self._pending_turn_rad = 0.0
        self._open_menu(
            'pause',
            pause_menu(self.game.pause_text, mobile=True, lang=self.settings.language),
            mode='paused',
        )

    def _enter_after_level(self) -> None:
        self._hold_left = False
        self._hold_right = False
        self._hold_auto_walk = False
        self._pending_turn_rad = 0.0
        kind, name, other = self.game.outcome
        lang = self.settings.language
        if kind == 'end':
            self._open_menu('adios', adios_menu(lang=lang), mode='after_level')
            return
        if kind == 'win':
            entry = self.game.hub.get(name)
            succ = i18n.level_success_text(name, entry.success_text if entry else '', lang=lang)
            ach = achievement_text(entry, self.progress, lang=lang) if entry else ''
            nxt = other if self.game.has_level(other) else None
            self._open_menu(
                'win',
                level_complete_menu(nxt, succ, ach, lang=lang),
                mode='after_level',
            )
        else:
            self._open_menu('lose', level_failed_menu(lang=lang), mode='after_level')

    def _handle_menu_select(self, index: int) -> None:
        if self.menu is None or not (0 <= index < len(self.menu.items)):
            return
        self.menu.index = index
        item = self.menu.current
        chosen = self.menu.choose()
        if chosen is None:
            return
        act, val = chosen
        if act == 'blocked':
            self._say(i18n.t('level_blocked'), interrupt=True)
            return
        if act == 'toggled':
            self.game.play_ui_sound('click_button')
            if item.value == 'language':
                i18n.set_language(self.settings.language)
                self._refresh_tutorials()
                self._open_menu(
                    'settings',
                    settings_menu(self.settings, self.engine, mobile=True,
                                  lang=self.settings.language),
                    mode='paused' if self._return_to_pause else 'menu',
                    speak=False,
                )
                self._say(item.label, interrupt=True)
                return
            if item.value == 'turnMode':
                self._refresh_tutorials()
            self._emit_state()
            self._say(val.label, interrupt=True)
            return
        if act == 'info':
            self._say(item.label if item is not None else '', interrupt=True)
            return
        if act == 'explain':
            self._say(val or (item.label if item is not None else ''), interrupt=True)
            return
        if act == 'adjust':
            self._say(item.label if item is not None else '', interrupt=True)
            return

        sound = item.ui_sound() if item is not None else None
        if sound:
            self.game.play_ui_sound(sound)
        self._dispatch_menu_result(act, val)

    def _handle_menu_adjust(self, index: int, delta: float) -> None:
        if self.menu is None or not (0 <= index < len(self.menu.items)):
            return
        self.menu.index = index
        item = self.menu.current
        said = self.menu.adjust_current(delta)
        if not said:
            return
        self.game.play_ui_sound('click_button')
        if item is not None and item.value == 'language':
            i18n.set_language(self.settings.language)
            self._refresh_tutorials()
            self._open_menu(
                'settings',
                settings_menu(self.settings, self.engine, mobile=True,
                              lang=self.settings.language),
                mode='paused' if self._return_to_pause else 'menu',
                speak=False,
            )
            self._say(said, interrupt=True)
            return
        if item is not None and item.value == 'turnMode':
            self._refresh_tutorials()
        self._emit_state()
        self._say(said, interrupt=True)

    def _handle_back(self) -> None:
        if self.mode == 'splash':
            self._finish_splash()
            return
        if self.mode == 'playing':
            self._pause_game()
            return
        if self.menu is None or not self.menu.cancellable:
            return
        sound = self.menu.cancel.ui_sound()
        if sound:
            self.game.play_ui_sound(sound)
        self._dispatch_menu_result(self.menu.cancel.action, self.menu.cancel.value)

    def _dispatch_menu_result(self, act: str, val) -> None:
        lang = self.settings.language
        if act == 'quit':
            self._say(i18n.t('goodbye'), interrupt=True)
            self.mode = 'quit'
            self._emit_state()
            self._stop_event.set()
            return
        if act == 'continue' and val:
            self._start_level(val)
            return
        if act == 'play' and val:
            self._start_level(val)
            return
        if act == 'next' and val:
            self._start_level(val)
            return
        if act == 'replay':
            self._start_level(self.game.level_name)
            return
        if act == 'restart':
            self._start_level(self.game.level_name)
            return
        if act == 'resume':
            self.menu = None
            self.menu_kind = ''
            self.mode = 'playing'
            self.game.resume()
            self._emit_state()
            return
        if act == 'levels':
            self._open_menu('levels', level_menu(self.base, self.progress, lang=lang), mode='menu')
            return
        if act == 'guide':
            self._return_to_pause = (self.mode == 'paused')
            self._open_menu(
                'guide',
                guide_menu(lang=lang),
                mode='paused' if self._return_to_pause else 'menu',
            )
            return
        if act == 'settings':
            self._return_to_pause = (self.mode == 'paused')
            self._open_menu(
                'settings',
                settings_menu(self.settings, self.engine, mobile=True, lang=lang),
                mode='paused' if self._return_to_pause else 'menu',
            )
            return
        if act == 'achievements':
            self._open_menu(
                'achievements',
                achievements_menu(list(self.game.hub.values()), self.progress, lang=lang),
                mode='menu',
            )
            return
        if act == 'about':
            self._open_about()
            return
        if act == 'main':
            self.game.unload()
            self._enter_main_menu(start_atmos=True)
            return
        if act == 'back':
            if self.menu_kind in ('settings', 'guide') and self._return_to_pause:
                self._return_to_pause = False
                self._open_menu(
                    'pause',
                    pause_menu(self.game.pause_text, mobile=True, lang=lang),
                    mode='paused',
                )
            elif self.menu_kind == 'levels' and self.game.finished:
                self._enter_after_level()
            else:
                self._enter_main_menu(start_atmos=False)

    def _finish_splash(self) -> None:
        if self._splash_sound is not None:
            self._splash_sound.stop()
            self._splash_sound = None
        self._enter_main_menu(start_atmos=True)

    def _step_auto_foot(self, now: float) -> None:
        """Take one clean alternating step using whichever foot is currently ready."""
        g = self.game
        mi = g.interpreter
        if not mi.player_can_walk or mi.player_state == 3:
            return
        g.bus.now = g.now
        order = (self._next_auto_foot, RIGHT if self._next_auto_foot == LEFT else LEFT)
        for foot in order:
            if mi.feet.get(foot) == ON:
                if mi.foot_pressed(foot):
                    mi.foot_released(foot)
                    self._next_auto_foot = RIGHT if foot == LEFT else LEFT
                    self._last_auto_step_at = now
                break
        g.bus.update(g.now)

    def _speak_status_hint(self) -> None:
        lang = self.settings.language
        can_rot, can_walk, can_hands, can_jump, _lr, _rr, tripped, bearing = self._live_controls()
        parts = []
        if self.game.pause_text:
            parts.append(self.game.pause_text)
        if tripped:
            parts.append(i18n.t('status_tripped', lang=lang))
        else:
            active = []
            if can_rot:
                active.append(i18n.t('ctrl_turn', lang=lang))
            if can_walk:
                active.append(i18n.t('ctrl_walk', lang=lang))
            if can_hands:
                active.append(i18n.t('ctrl_hands', lang=lang))
            if can_jump:
                active.append(i18n.t('ctrl_jump', lang=lang))
            if active:
                parts.append(i18n.t('hint_controls', lang=lang, controls=', '.join(active)))
            else:
                parts.append(i18n.t('hint_controls_locked', lang=lang))
        parts.append(i18n.t('hint_heading', lang=lang, deg=bearing,
                            compass=i18n.compass_name(bearing, lang=lang)))
        if self.game.skip_button:
            parts.append(i18n.t('hint_skip_on', lang=lang))
        self._say(' '.join(parts), interrupt=True)

    def _apply_play_action(self, action: str) -> None:
        g = self.game
        mi = g.interpreter
        g.bus.now = g.now
        if action in ('foot_left', 'foot_right'):
            foot = LEFT if action == 'foot_left' else RIGHT
            if mi.foot_pressed(foot):
                mi.foot_released(foot)
                self._next_auto_foot = RIGHT if foot == LEFT else LEFT
        elif action == 'jump':
            mi.jump()
        elif action in ('hand_left', 'hand_right'):
            mi.hand_pressed(LEFT if action == 'hand_left' else RIGHT)
        elif action == 'clap':
            mi.hands_clapped()
        elif action == 'skip':
            g.skip()
        elif action == 'shake':
            g.bus.post('PGE_ACTION_Shake', {})
        elif action == 'phone_upright':
            g.phone.rotate('portrait')
            self._emit_state()
        elif action == 'phone_sideways':
            g.phone.rotate('landscape')
            self._emit_state()
        elif action == 'phone_flat':
            g.phone.rotate(None)
            self._emit_state()
        elif action == 'unplug_headphones':
            g.bus.post('PGE_MESSAGE_AudioRouteChanged', {'unplugged': True})
            self._say(i18n.t('headphones_unplugged'), interrupt=True)
        elif action == 'volume_up':
            self.engine.adjust_master_volume(+2.0)
            self._say(i18n.t('volume_announce', db=self.engine.master_volume_db), interrupt=True)
        elif action == 'volume_down':
            self.engine.adjust_master_volume(-2.0)
            self._say(i18n.t('volume_announce', db=self.engine.master_volume_db), interrupt=True)
        g.bus.update(g.now)

    def _process_command(self, kind: str, payload, now: float) -> bool:
        if kind == 'shutdown':
            return False
        if kind == 'emit_state':
            self._emit_state()
            return True
        if kind == 'lifecycle_pause':
            self._app_paused = True
            if self.mode == 'playing' and self.game is not None:
                self._paused_by_lifecycle = True
                self._pause_game()
            elif self.game is not None:
                for s in self.game.atmos:
                    s.pause()
            return True
        if kind == 'lifecycle_resume':
            self._app_paused = False
            if self.game is not None and not self._paused_by_lifecycle:
                for s in self.game.atmos:
                    s.resume()
            self._paused_by_lifecycle = False
            return True
        if kind == 'skip_splash' and self.mode == 'splash':
            self._finish_splash()
            return True
        if kind == 'back':
            self._handle_back()
            return True
        if kind == 'menu_select':
            self._handle_menu_select(payload)
            return True
        if kind == 'menu_adjust':
            self._handle_menu_adjust(payload[0], payload[1])
            return True
        if kind == 'pause':
            if self.mode == 'playing':
                self._pause_game()
            elif self.mode == 'paused':
                self._dispatch_menu_result('resume', None)
            return True
        if self.mode != 'playing':
            return True
        if kind == 'status_hint':
            self._speak_status_hint()
            return True
        if kind == 'auto_walk_hold':
            self._hold_auto_walk = bool(payload)
            if self._hold_auto_walk and (now - self._last_auto_step_at >= AUTO_WALK_INTERVAL * 0.65):
                self._step_auto_foot(now)
            return True
        if kind == 'auto_step':
            self._step_auto_foot(now)
            return True
        if kind == 'action':
            act, phase = payload
            if act in ('jump', 'clap', 'skip', 'shake', 'unplug_headphones',
                       'phone_upright', 'phone_sideways', 'phone_flat',
                       'volume_up', 'volume_down'):
                if phase == 'down':
                    self._apply_play_action(act)
            else:
                for press in self.chords.feed(act, phase, now):
                    self._apply_play_action(press.action)
        elif kind == 'turn_hold':
            direction, held = payload
            if direction == 'left':
                self._hold_left = held
            elif direction == 'right':
                self._hold_right = held
        elif kind == 'turn_delta':
            self._pending_turn_rad += payload
        elif kind == 'shake':
            self._apply_play_action('shake')
        elif kind == 'unplug':
            self._apply_play_action('unplug_headphones')
        elif kind == 'skip':
            self._apply_play_action('skip')
        elif kind == 'orientation':
            val = None if payload == 'flat' else payload
            self.game.phone.rotate(val)
            self._emit_state()
        elif kind == 'cycle_orientation':
            cur = self.game.phone.orientation
            nxt = 'portrait' if cur is None else ('landscape' if cur == 'portrait' else None)
            self.game.phone.rotate(nxt)
            key = 'phone_upright' if nxt == 'portrait' else (
                'phone_sideways' if nxt == 'landscape' else 'phone_flat'
            )
            self._say(i18n.t(key), interrupt=True)
            self._emit_state()
        return True

    def _check_control_unlocks(self) -> None:
        mi = self.game.interpreter
        cur = (
            bool(mi.player_can_rotate),
            bool(mi.player_can_walk),
            bool(mi.player_can_use_hands),
            bool(mi.player_can_jump),
        )
        prev = self._prev_gates
        self._prev_gates = cur
        if not self.settings.pc_instructions:
            return
        lang = self.settings.language
        if cur[0] and not prev[0]:
            self._say(i18n.t('unlock_turn', lang=lang), interrupt=False)
        if cur[1] and not prev[1]:
            self._say(i18n.t('unlock_walk', lang=lang), interrupt=False)
        if cur[2] and not prev[2]:
            self._say(i18n.t('unlock_hands', lang=lang), interrupt=False)
        if cur[3] and not prev[3]:
            self._say(i18n.t('unlock_jump', lang=lang), interrupt=False)

    def _run_loop(self) -> None:
        try:
            self._init_engine()
        except Exception as exc:                                 # noqa: BLE001
            self._emit_error(f'{exc}\n{traceback.format_exc()}')
            return

        last = time.perf_counter()
        try:
            while not self._stop_event.is_set():
                now = time.perf_counter()
                dt = min(max(0.0, now - last), 0.1)
                last = now

                # Drain queued commands from Kotlin UI / sensors
                while True:
                    try:
                        kind, payload = self._cmd_q.get_nowait()
                    except queue.Empty:
                        break
                    if not self._process_command(kind, payload, now):
                        return

                if self.mode == 'splash':
                    self.game.menu_update(dt)
                    done = (
                        self._splash_sound is None
                        or not self._splash_sound.playing
                        or (now - self._splash_started) >= 12.0
                    )
                    if done:
                        self._finish_splash()
                elif self.mode == 'playing' and not self._app_paused:
                    for press in self.chords.update(now):
                        self._apply_play_action(press.action)

                    if self._hold_auto_walk and (now - self._last_auto_step_at >= AUTO_WALK_INTERVAL):
                        self._step_auto_foot(now)

                    turn_rad = self._pending_turn_rad
                    self._pending_turn_rad = 0.0
                    rate = self.settings.turn_rate
                    if self._hold_left:
                        turn_rad += math.radians(rate * dt)
                    if self._hold_right:
                        turn_rad -= math.radians(rate * dt)
                    if turn_rad and self.game.level is not None and not self.game.level.paused_game:
                        self.game.interpreter.rotate_by(turn_rad)

                    self.game.update(dt)
                    self._check_control_unlocks()

                    can_rot, can_walk, can_hands, can_jump, lr, rr, tripped, bearing = (
                        self._live_controls()
                    )
                    hud_sig = (
                        bool(self.game.skip_button),
                        can_rot, can_walk, can_hands, can_jump,
                        lr, rr, tripped,
                        bearing // 5,
                    )
                    if hud_sig != self._last_hud_sig:
                        self._last_hud_sig = hud_sig
                        self._emit_state()

                    if self.game.finished:
                        self._enter_after_level()
                elif self.game is not None and not self._app_paused:
                    self.game.menu_update(dt)

                spent = time.perf_counter() - now
                sleep_for = FRAME_DT - spent
                if sleep_for > 0.001:
                    time.sleep(sleep_for)
        except Exception as exc:                                 # noqa: BLE001
            self._emit_error(f'{exc}\n{traceback.format_exc()}')
        finally:
            try:
                if self.game is not None:
                    self.game.unload()
                    self.game.stop_menu_audio()
            except Exception:                                    # noqa: BLE001
                pass
            try:
                if self.engine is not None:
                    self.engine.close()
            except Exception:                                    # noqa: BLE001
                pass


# Global singleton convenience API for Chaquopy
_session: MobileSession | None = None


def create_session(listener) -> MobileSession:
    global _session
    if _session is not None:
        _session.stop()
    _session = MobileSession(listener=listener)
    return _session
