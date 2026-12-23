"""Tests for Turkish localization, Android paths/hooks, and mobile controls."""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from papasangre2 import i18n
from papasangre2.assets import pack
from papasangre2.assets.hublist import load_hub_list
from papasangre2.audio import loader
from papasangre2.shell import (
    about_menu,
    achievements_menu,
    adios_menu,
    level_complete_menu,
    level_failed_menu,
    level_menu,
    main_menu,
    pause_menu,
    settings_menu,
)
from papasangre2.tutorial import mobile_about, mobile_lines
from papasangre2.util import paths
from papasangre2.util.settings import Settings


class _Progress:
    def __init__(self, unlocked=(), last=None):
        self.unlocked = set(unlocked)
        self.values = {'lastLevelUnlocked': last} if last else {}

    def is_level_unlocked(self, n):
        return n in self.unlocked

    @property
    def last_unlocked_level(self):
        return self.values.get('lastLevelUnlocked') or 'ps2_Intro'

    def achievement_completed(self, ident):
        return ident == 'level_1'

    def game_center_percent(self, ident):
        return 50.0 if ident == 'act1' else 0.0


def test_all_22_levels_have_turkish_titles_and_objectives():
    entries = load_hub_list(paths.game_bundle())
    assert len(entries) == 22
    for e in entries:
        tr_title = i18n.level_title(e.file_name, e.title, lang='tr')
        assert tr_title and tr_title != e.file_name
        for k, v in e.texts.items():
            tr_obj = i18n.level_pause_text(e.file_name, k, v, lang='tr')
            assert tr_obj


def test_turkish_menus_and_mobile_settings(tmp_path):
    prev = i18n.get_language()
    try:
        i18n.set_language('tr')
        m = main_menu(_Progress(), mobile=True, lang='tr')
        labels = [it.label for it in m.items]
        assert labels == [
            'Oyuna başla',
            'Bölüm Seç',
            'Nasıl Oynanır (Rehber)',
            'Ayarlar',
            'Başarımlar',
            'Hakkında',
            'Çıkış',
        ]
        from papasangre2.shell import guide_menu
        gm = guide_menu(lang='tr')
        assert gm.title == 'Nasıl Oynanır (Rehber)'
        assert len(gm.items) >= 8
        assert i18n.compass_name(0, lang='tr') == 'Kuzey'
        assert i18n.compass_name(90, lang='tr') == 'Doğu'

        lm = level_menu(paths.game_bundle(), _Progress(['ps2_1']), lang='tr')
        assert lm.title == 'Bölüm Seç'
        assert lm.items[0].label == 'Bölüm 1 Oyna: Öldün'
        assert lm.items[1].label == 'Bölüm 2 Oyna: Zihin Bitlerine Dikkat'
        assert lm.items[2].label.endswith('; kilitli')

        s = Settings(str(tmp_path / 'settings.json'))
        s.language = 'tr'
        sm = settings_menu(s, mobile=True, lang='tr')
        slabels = [it.label for it in sm.items]
        assert sm.title == 'Ayarlar'
        assert any(l.startswith('Dil, Türkçe') for l in slabels)
        assert any(l.startswith('Dönüş modu, Kaydırma') for l in slabels)
        assert any(l.startswith('Dokunmatik titreşim, açık') for l in slabels)

        # Cycle turn mode
        tm_idx = next(i for i, it in enumerate(sm.items) if it.value == 'turnMode')
        sm.index = tm_idx
        kind, item = sm.choose()
        assert kind == 'toggled'
        assert s.turn_mode == 'gyro'
        assert 'Jiroskop' in item.label

        # Cycle language to English
        lang_idx = next(i for i, it in enumerate(sm.items) if it.value == 'language')
        sm.index = lang_idx
        sm.choose()
        assert s.language == 'en'

        # Other Turkish menus
        pm = pause_menu('Anı parçalarını topla.', mobile=True, lang='tr')
        assert pm.title == 'Duraklatıldı'
        assert pm.items[0].label == 'Oyuna devam et'
        assert pm.items[-1].label == 'Uygulamadan çık'

        wm = level_complete_menu('ps2_1', 'Aferin!', 'Başarım', lang='tr')
        assert wm.title == 'Bölüm tamamlandı'
        fm = level_failed_menu(lang='tr')
        assert fm.title == 'Hâlâ ölüsün'
        am = adios_menu(lang='tr')
        assert am.title == 'Oyun sonu'
        achm = achievements_menu(load_hub_list(paths.game_bundle()), _Progress(), lang='tr')
        assert achm.title == 'Başarımlar'
        abm = about_menu([], mobile_about('tr'), '2026-09-26', lang='tr')
        assert abm.title == 'Hakkında'
        assert any('Kulaklık' in it.label for it in abm.items)
    finally:
        i18n.set_language(prev)


def test_mobile_tutorial_lines_in_turkish_and_english():
    tr_lines = mobile_lines(lang='tr', turn_mode='swipe')
    en_lines = mobile_lines(lang='en', turn_mode='gyro')
    assert len(tr_lines) >= 60
    assert 'Sol Ayak' in tr_lines['INTRO_SPEECH_prompt_no_walk_SPA_UOS']()
    assert 'Alkış' in tr_lines['INTRO_SPEECH_training_6_SPA_UOS']()
    assert 'kaydır' in tr_lines['INTRO_SPEECH_training_0a_SPA_UOS']()
    assert 'rotating your phone' in en_lines['INTRO_SPEECH_training_0a_SPA_UOS']()


def test_wav_decoder_and_android_decoder_hook():
    wav_path = os.path.join(ROOT, 'requested', 'sounds', 'trip_glass.wav')
    raw = open(wav_path, 'rb').read()
    pcm = loader._decode_wav_bytes(raw)
    assert pcm is not None
    assert pcm.sample_rate > 0 and pcm.frames > 0

    called = []

    def fake_android_decoder(data: bytes, path: str):
        called.append(path)
        return (b'\x00\x00' * 100, 44100, 1)

    loader.set_android_decoder(fake_android_decoder)
    try:
        # WAV still decodes natively without calling MediaCodec
        p_wav = loader.decode(wav_path)
        assert p_wav.frames == pcm.frames
        assert not called
    finally:
        loader.set_android_decoder(None)


def test_pack_mount_apk_slice(tmp_path):
    src = tmp_path / 'src'
    src.mkdir()
    (src / 'hello.txt').write_text('merhaba papa sangre', encoding='utf-8')
    pak = tmp_path / 'gamedata.pak'
    pack.write_pack(str(src), str(pak))
    pak_bytes = pak.read_bytes()

    # Simulate an APK with non-page-aligned leading bytes before gamedata.pak
    fake_apk = tmp_path / 'app.apk'
    prefix = b'PK\x03\x04' + b'X' * 12345
    fake_apk.write_bytes(prefix + pak_bytes + b'TRAILER')

    mount_root = str(tmp_path / 'mounted_gamedata')
    try:
        ok = pack.mount_apk_slice(str(fake_apk), len(prefix), len(pak_bytes), mount_root)
        assert ok is True
        assert pack.read_text(os.path.join(mount_root, 'hello.txt')) == 'merhaba papa sangre'
    finally:
        pack.mount(None, None)
