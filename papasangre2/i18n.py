"""Internationalization (Turkish & English) for Papa Sangre II.

Defaults to Turkish (``'tr'``) on Android and English (``'en'``) on desktop
platforms so existing desktop tests and expectations stay unchanged while
both platforms can switch freely between Turkish and English in Settings.
"""

from __future__ import annotations

from .util import host

SUPPORTED_LANGUAGES: tuple[str, ...] = ('tr', 'en')


def default_language() -> str:
    return 'tr' if getattr(host, 'ANDROID', False) else 'en'


_current_language: str | None = None


def get_language() -> str:
    global _current_language
    if _current_language is None:
        _current_language = default_language()
    return _current_language


def set_language(lang: str | None) -> str:
    global _current_language
    code = str(lang or '').strip().lower()[:2]
    if code not in SUPPORTED_LANGUAGES:
        code = default_language()
    _current_language = code
    return _current_language


def is_turkish(lang: str | None = None) -> bool:
    return (lang or get_language()) == 'tr'


# ------------------------------------------------------------------ UI strings
_STRINGS: dict[str, dict[str, str]] = {
    'en': {
        'lang_name_tr': 'Turkish',
        'lang_name_en': 'English',
        'on': 'on',
        'off': 'off',
        'back': 'Back',
        'empty': '{title}. Empty.',
        'start_game': 'Start the game',
        'continue_level': 'Continue, {title}',
        'select_level': 'Select Level',
        'settings': 'Settings',
        'achievements': 'Achievements',
        'about': 'About',
        'check_updates': 'Check for updates',
        'quit': 'Quit',
        'main_menu': 'Main Menu',
        'main_menu_lower': 'Main menu',
        'level_unlocked': 'Play Level {position}: {name}',
        'level_locked': 'Level {position}: {name}; locked',
        'level_blocked': 'That level is locked.',
        'setting_language': 'Language, {value}',
        'setting_volume_unavail': 'Sound volume, unavailable',
        'setting_volume': 'Sound volume, {db:+.0f} decibels',
        'setting_volume_max': ', maximum',
        'setting_volume_min': ', minimum',
        'setting_turn': 'Turning speed, {rate:.0f} degrees per second',
        'setting_turn_slowest': ', slowest',
        'setting_turn_fastest': ', fastest',
        'setting_turn_mode': 'Turning mode, {mode}',
        'turn_mode_swipe': 'Swipe and buttons',
        'turn_mode_gyro': 'Gyroscope',
        'turn_mode_both': 'Gyroscope and swipe',
        'turn_mode_buttons': 'Buttons only',
        'setting_haptics': 'Touch vibration',
        'setting_blind_intro': 'Blind intro',
        'setting_skip_ping': 'Skip ping',
        'setting_skip_explanation': 'Skip explanation',
        'setting_pc_instructions': 'PC instructions',
        'setting_mobile_instructions': 'Mobile control hints',
        'setting_shake_whoosh': 'Shake sound',
        'setting_check_updates': 'Check for updates at start',
        'setting_keys': 'Keys',
        'setting_buttons': 'Controller buttons',
        'pause_title': 'Pause',
        'continue_game': 'Continue game',
        'restart_level': 'Restart Level',
        'quit_game': 'Quit game',
        'quit_to_os': 'Quit to Windows',
        'quit_app': 'Quit app',
        'level_complete': 'Level complete',
        'continue_btn': 'Continue',
        'play_again': 'Play this again',
        'level_failed': 'You are still dead',
        'the_end': 'The end',
        'achieved': 'achieved',
        'not_achieved': 'not achieved',
        'not_achieved_pct': 'not achieved, {pct} percent',
        'achievement_line': 'Achievement: {title}, {state}. {desc}',
        'version': 'Version {version}',
        'update_available': 'Update available',
        'update_ready': 'Update ready',
        'update_now': 'Update now',
        'not_now': 'Not now',
        'splash_credit': "Developed by Somethin' Else",
        'volume_announce': 'Volume {db:+.0f} decibels.',
        'phone_upright': 'Phone upright.',
        'phone_sideways': 'Phone sideways.',
        'phone_flat': 'Phone flat.',
        'headphones_unplugged': 'Headphones unplugged.',
        'skip_available': 'Skip available.',
        'goodbye': 'Goodbye.',
        'mono_warning_android': (
            'Android mono audio is switched on, which mixes both ears together. '
            'Turn it off in Settings, Accessibility, Audio adjustment.'
        ),
        'headphones_notice': (
            'Headphones are required. Papa Sangre II uses 3D binaural audio to build '
            'a dark world entirely from sound. Make sure left and right earbuds are '
            'in the correct ears and keep volume at a safe level.'
        ),
        'how_to_play': 'How to Play (Guide)',
        'status_listen': 'Listen to the narrator…',
        'status_listen_skip': 'Listen… (Skip is available)',
        'status_tripped': 'You tripped! Wait 2 seconds…',
        'status_ready': 'Ready: {controls}',
        'ctrl_turn': 'Turn',
        'ctrl_walk': 'Walk',
        'ctrl_hands': 'Hands',
        'ctrl_jump': 'Jump',
        'unlock_turn': 'Turning unlocked. Swipe the middle bar or use Left and Right turn buttons.',
        'unlock_walk': 'Walking unlocked. Hold Walk Forward, or tap Left Foot and Right Foot alternately.',
        'unlock_hands': 'Hands unlocked. You can now use Left Hand, Right Hand, or Clap.',
        'unlock_jump': 'Jumping unlocked. Tap Jump or press both feet together.',
        'hint_heading': 'Facing {deg} degrees, {compass}.',
        'hint_controls': 'Active controls: {controls}.',
        'hint_controls_locked': 'Controls are locked right now. Listen to the narration.',
        'hint_skip_on': 'Skip is available.',
        'compass_n': 'North',
        'compass_ne': 'Northeast',
        'compass_e': 'East',
        'compass_se': 'Southeast',
        'compass_s': 'South',
        'compass_sw': 'Southwest',
        'compass_w': 'West',
        'compass_nw': 'Northwest',
    },
    'tr': {
        'lang_name_tr': 'Türkçe',
        'lang_name_en': 'İngilizce',
        'on': 'açık',
        'off': 'kapalı',
        'back': 'Geri',
        'empty': '{title}. Boş.',
        'start_game': 'Oyuna başla',
        'continue_level': 'Devam et, {title}',
        'select_level': 'Bölüm Seç',
        'settings': 'Ayarlar',
        'achievements': 'Başarımlar',
        'about': 'Hakkında',
        'check_updates': 'Güncellemeleri denetle',
        'quit': 'Çıkış',
        'main_menu': 'Ana Menü',
        'main_menu_lower': 'Ana menü',
        'level_unlocked': 'Bölüm {position} Oyna: {name}',
        'level_locked': 'Bölüm {position}: {name}; kilitli',
        'level_blocked': 'Bu bölüm kilitli.',
        'setting_language': 'Dil, {value}',
        'setting_volume_unavail': 'Ses seviyesi, kullanılamıyor',
        'setting_volume': 'Ses seviyesi, {db:+.0f} desibel',
        'setting_volume_max': ', en yüksek',
        'setting_volume_min': ', en düşük',
        'setting_turn': 'Dönüş hızı, saniyede {rate:.0f} derece',
        'setting_turn_slowest': ', en yavaş',
        'setting_turn_fastest': ', en hızlı',
        'setting_turn_mode': 'Dönüş modu, {mode}',
        'turn_mode_swipe': 'Kaydırma ve düğmeler',
        'turn_mode_gyro': 'Jiroskop',
        'turn_mode_both': 'Jiroskop ve kaydırma',
        'turn_mode_buttons': 'Yalnızca düğmeler',
        'setting_haptics': 'Dokunmatik titreşim',
        'setting_blind_intro': 'Erişilebilir giriş anlatımı',
        'setting_skip_ping': 'Atlama uyarı sesi',
        'setting_skip_explanation': 'Atlama açıklaması',
        'setting_pc_instructions': 'Klavye kontrol ipuçları',
        'setting_mobile_instructions': 'Mobil kontrol ipuçları',
        'setting_shake_whoosh': 'Sallama sesi',
        'setting_check_updates': 'Başlangıçta güncellemeleri denetle',
        'setting_keys': 'Klavye tuşları',
        'setting_buttons': 'Oyun kolu düğmeleri',
        'pause_title': 'Duraklatıldı',
        'continue_game': 'Oyuna devam et',
        'restart_level': 'Bölümü yeniden başlat',
        'quit_game': 'Bölümden çık',
        'quit_to_os': 'Oyundan çık',
        'quit_app': 'Uygulamadan çık',
        'level_complete': 'Bölüm tamamlandı',
        'continue_btn': 'Devam et',
        'play_again': 'Tekrar oyna',
        'level_failed': 'Hâlâ ölüsün',
        'the_end': 'Oyun sonu',
        'achieved': 'kazanıldı',
        'not_achieved': 'kazanılmadı',
        'not_achieved_pct': 'kazanılmadı, yüzde {pct}',
        'achievement_line': 'Başarım: {title}, {state}. {desc}',
        'version': 'Sürüm {version}',
        'update_available': 'Güncelleme mevcut',
        'update_ready': 'Güncelleme hazır',
        'update_now': 'Şimdi güncelle',
        'not_now': 'Şimdi değil',
        'splash_credit': "Somethin' Else tarafından geliştirildi",
        'volume_announce': 'Ses seviyesi {db:+.0f} desibel.',
        'phone_upright': 'Telefon dikey tutuluyor.',
        'phone_sideways': 'Telefon yatay tutuluyor.',
        'phone_flat': 'Telefon düz.',
        'headphones_unplugged': 'Kulaklık çıkarıldı.',
        'skip_available': 'Atlama kullanılabilir.',
        'goodbye': 'Hoşça kal.',
        'mono_warning_android': (
            'Android tek kanal mono ses açık; bu ayar iki kulağı birleştirir ve '
            '3 boyutlu sesi bozar. Ayarlar, Erişilebilirlik, Ses bölümünden kapatın.'
        ),
        'headphones_notice': (
            'Kulaklık takmanız şarttır. Papa Sangre II, tamamen sesle 3 boyutlu bir '
            'dünya kurmak için binaural ses kullanır. Sol ve sağ kulaklıkları doğru '
            'kulaklarınıza taktığınızdan emin olun ve sesi güvenli düzeyde tutun.'
        ),
        'how_to_play': 'Nasıl Oynanır (Rehber)',
        'status_listen': 'Anlatımı dinle…',
        'status_listen_skip': 'Anlatımı dinle… (Atla açık)',
        'status_tripped': 'Tökezledin! 2 saniye bekle…',
        'status_ready': 'Açık: {controls}',
        'ctrl_turn': 'Dönme',
        'ctrl_walk': 'Yürüme',
        'ctrl_hands': 'Eller',
        'ctrl_jump': 'Zıplama',
        'unlock_turn': 'Dönme açıldı. Ortayı kaydır veya Sola, Sağa düğmeleriyle yavaşça etrafında dön.',
        'unlock_walk': 'Yürüme açıldı. İleri Yürü düğmesini basılı tut ya da Sol Ayak ve Sağ Ayak düğmelerine sırayla dokun.',
        'unlock_hands': 'Eller açıldı. Sol El, Sağ El veya Alkış düğmesini kullanabilirsin.',
        'unlock_jump': 'Zıplama açıldı. Zıpla düğmesine veya iki ayağa aynı anda bas.',
        'hint_heading': 'Yönün {deg} derece, {compass}.',
        'hint_controls': 'Şu an açık kontroller: {controls}.',
        'hint_controls_locked': 'Kontroller şu an hikâye nedeniyle kilitli, anlatımı dinle.',
        'hint_skip_on': 'Atla düğmesi şu an kullanılabilir.',
        'compass_n': 'Kuzey',
        'compass_ne': 'Kuzeydoğu',
        'compass_e': 'Doğu',
        'compass_se': 'Güneydoğu',
        'compass_s': 'Güney',
        'compass_sw': 'Güneybatı',
        'compass_w': 'Batı',
        'compass_nw': 'Kuzeybatı',
    },
}


def compass_name(degrees: float, lang: str | None = None) -> str:
    idx = int(((degrees % 360.0) + 22.5) // 45.0) % 8
    keys = ('compass_n', 'compass_ne', 'compass_e', 'compass_se',
            'compass_s', 'compass_sw', 'compass_w', 'compass_nw')
    return t(keys[idx], lang=lang)


def guide_rows(lang: str | None = None) -> list[str]:
    """Step-by-step interactive mobile guide shown in the How to Play menu."""
    if is_turkish(lang):
        return [
            '1. Temel Kural (Kulaklarınla Gör): Papa Sangre II tamamen 3 boyutlu sesle oynanır. Hedef ses sol kulağındaysa sola, sağ kulağındaysa sağa dön. Ses iki kulağında eşit ve tam önünde duyulduğunda doğru yöne bakıyorsun demektir.',
            '2. Kontroller Ne Zaman Açılır?: Bölümlerin başında anlatıcı konuşurken kontroller kilitlidir ve düğmeler soluk görünür. Bir kontrol açıldığında uygulama sana Türkçe olarak sesli haber verir. Üstteki İpucu/Durum çubuğuna dokunarak her an açık kontrolleri, yönünü ve hedefini dinleyebilirsin.',
            '3. Dönme Kontrolleri: Ortadaki geniş alanı parmağınla sola veya sağa kaydırarak pürüzsüzce dönebilirsin. İstersen Sola ve Sağa düğmelerine basılı tut, ya da tek dokunuşla (TalkBack ile çift dokunuşla) 30 derece dön. Her 30 derecede hafif titreşim hissedersin. Ayarlardan Jiroskop modunu da açabilirsin.',
            '4. Yürüme ve Kolay Yürüme: Alttaki İLERİ YÜRÜ düğmesini basılı tutarsan karakterin tökezlemeden dengeli adımlarla otomatik yürür; tek dokunuşta ise sıradaki ayağıyla 1 adım atar. İstersen orijinal tarzda Sol Ayak ve Sağ Ayak düğmelerine sırayla dokunarak (Sol, Sağ, Sol, Sağ) kendi hızını ayarlayabilirsin. Aynı ayağa art arda basma veya çok hızlı basma, yoksa tökezlersin.',
            '5. Eller, Alkış ve Zıplama: Üstteki SOL EL ve SAĞ EL düğmeleri kapı açar, silah/fener/fotoğraf makinesi kullanır. Canavarları veya sesleri korkutmak için iki el düğmesine aynı anda bas ya da ortadaki ALKIŞ düğmesine dokun. Zıplama gereken yerlerde iki ayağa aynı anda bas veya ZIPLA düğmesini kullan.',
            '6. Özel Sensör Düğmeleri: Üst çubuktaki Salla düğmesi telefonu sallamak yerine geçer (telefonu gerçekten sallasan da çalışır). Duruş düğmesi telefonu düz, dikey ve yatay konumlar arasında değiştirir. Kulaklık Çıkar düğmesi 18b bölümünde kulaklığını fiziksel olarak çıkarmadan ilerlemeni sağlar. İşaret sesi (çınlama) duyunca Atla düğmesi açılır.',
            '7. Bölüm 1 (Öldün) Nasıl Geçilir?: Önce anlatıcıyı dinle. Dönme açılınca etrafında yavaşça tam bir 360 derece dön (gramofon ve çeşme seslerini geç, sonra anlatıcının sesine dön). İlk anı çınlamasına dön; yürüme açılınca İleri Yürü veya Sol-Sağ Ayak ile sese doğru yürü. Toplam 5 anıyı topla (4. anıdan sonra korkutucu sesler gelince ALKIŞ düğmesine bas). Son olarak kapı sesine yürüyüp Sol El veya Sağ El ile kapıyı aç!',
        ]
    return [
        '1. Core Rule (See With Your Ears): Wear headphones. If a sound is in your left ear, turn left; if in your right ear, turn right. When it sounds centered right in front of you, walk straight toward it.',
        '2. Control Locks: At the start of levels the narrator locks controls until ready; dimmed buttons mean locked. The app announces when Turning, Walking, Hands, or Jump unlock. Tap the Status/Hint bar anytime to hear your heading, active controls, and objective.',
        '3. Turning: Drag left/right on the middle swipe strip, hold Left/Right buttons to turn smoothly, or tap them for 30-degree steps (with haptic clicks every 30 degrees). You can also enable Gyroscope mode in Settings.',
        '4. Walking: Hold WALK FORWARD in the bottom center for steady automatic steps (or tap it once per step), or alternate LEFT FOOT and RIGHT FOOT manually for precise sneaking or sprinting. Avoid tapping too fast or you will trip.',
        '5. Hands, Clap & Jump: Tap LEFT HAND or RIGHT HAND to interact or use items. Press both hands together or tap CLAP to clap. When jumping is enabled, press both feet or tap JUMP.',
        '6. Special Actions: Use Shake (or physically shake the phone), Posture (Flat/Upright/Sideways), Unplug Headphones, Pause, and Skip (when the chime plays).',
        '7. Level 1 Walkthrough: Wait for Turning to unlock, slowly turn 360 degrees past the gramophone and fountain, then face the narrator and the first memory chime. When Walking unlocks, walk into each of the 5 memory chimes, tap CLAP when voices surround you after memory 4, then walk to the exit door and tap either hand to open it.',
    ]


def t(key: str, lang: str | None = None, **kwargs) -> str:
    code = lang or get_language()
    table = _STRINGS.get(code, _STRINGS['en'])
    tmpl = table.get(key, _STRINGS['en'].get(key, key))
    return tmpl.format(**kwargs) if kwargs else tmpl


def onoff(value: bool, lang: str | None = None) -> str:
    return t('on' if value else 'off', lang=lang)


def turn_mode_label(mode: str, lang: str | None = None) -> str:
    key = {
        'swipe': 'turn_mode_swipe',
        'gyro': 'turn_mode_gyro',
        'both': 'turn_mode_both',
        'buttons': 'turn_mode_buttons',
    }.get(mode, 'turn_mode_swipe')
    return t(key, lang=lang)


def language_name(code: str, lang: str | None = None) -> str:
    return t('lang_name_tr' if code == 'tr' else 'lang_name_en', lang=lang)


# ------------------------------------------------------- Rebindable labels (TR)
REBINDABLE_TR: dict[str, str] = {
    'foot_left': 'Sol ayak',
    'foot_right': 'Sağ ayak',
    'hand_left': 'Sol el',
    'hand_right': 'Sağ el',
    'turn_left': 'Sola dön',
    'turn_right': 'Sağa dön',
    'phone_upright': 'Telefonu dik tut',
    'phone_sideways': 'Telefonu yan tut',
    'shake': 'Telefonu salla',
    'unplug_headphones': 'Kulaklığı çıkar',
    'skip': 'Atla',
    'pause': 'Duraklat',
    'confirm': 'Seç',
    'cancel': 'Geri',
    'menu_up': 'Menü yukarı',
    'menu_down': 'Menü aşağı',
    'menu_left': 'Menü sol',
    'menu_right': 'Menü sağ',
    'volume_up': 'Sesi artır',
    'volume_down': 'Sesi azalt',
}


# ---------------------------------------------- All 22 levels (Turkish data)
LEVELS_TR: dict[str, dict[str, object]] = {
    'ps2_Intro': {
        'title': 'Öldün',
        'successText': 'Aferin, kulaklarınla görmeyi öğrendin.',
        'texts': {
            'text1': 'Anı parçalarını topla.',
        },
    },
    'ps2_1': {
        'title': 'Zihin Bitlerine Dikkat',
        'texts': {
            'text1': 'Zihin bitine duyulmadan anı parçalarını topla.',
            'text2': 'İkinci anı parçasına git.',
            'text3': 'Çıkışa koş.',
        },
        'achievement': {
            'title': 'Ölüler Dans Edebilir',
            'achievedDescription': 'Ayağın hiç takılmadan bölümü tamamladın.',
            'unachievedDescription': 'Ayağın takılmadan bölümü tamamla.',
        },
    },
    'ps2_2': {
        'title': 'Zihin Bitleri ve Zihin Bitleri',
        'texts': {
            'text1': 'Zihin bitlerine duyulmadan anı parçalarını topla.',
        },
        'achievement': {
            'title': 'Ayakta Alkış',
            'achievedDescription': '10 kez alkışladın ve yine de zihin bitlerinden kaçtın.',
            'unachievedDescription': 'Zihin bitlerinin önünde 10 kez alkışla ve sağ çık.',
        },
    },
    'ps2_3': {
        'title': 'Ateş ve Bitler',
        'texts': {
            'text1': 'Zihin bitine duyulmadan anı parçalarını topla. Gürültülü zeminlerden hızla uzaklaş.',
        },
        'achievement': {
            'title': 'Uzman Küratör',
            'achievedDescription': 'Anı Müzesi’ndeki gizli maytabı bulduğun için Küratör atandın.',
            'unachievedDescription': 'Papa Sangre’nin Anı Müzesi’ndeki gizli eseri bul.',
        },
    },
    'ps2_4': {
        'title': 'Benekli Ölüm ve Misketler',
        'texts': {
            'text1': 'Zihin bitine duyulmadan anı parçalarını topla.',
            'text2': 'Zihin bitini kapıdan uzaklaştırmak için alkışla ve etrafından dolaşıp çık.',
        },
        'achievement': {
            'title': 'Partinin Cansız Ruhu',
            'achievedDescription': 'Hiç alkışlamadan dışarı çıktın.',
            'unachievedDescription': 'Hiç alkışlamadan dışarı çık.',
        },
    },
    'ps2_5': {
        'title': 'Kavanozlanıyor musun?',
        'texts': {
            'text1': 'Fokurdayan koruyucu sıvı havuzlarına düşmeden anı parçalarını topla.',
        },
        'achievement': {
            'title': 'Ölüler Spor Günü',
            'achievedDescription': 'Ne hız! Ölüler Spor Günü’nde altın madalya.',
            'unachievedDescription': '90 saniyenin altında yolunu bulup çık.',
        },
    },
    'ps2_5a': {
        'title': 'Eve Dönüş Vakti',
        'successText': 'Tebrikler, patronu kızdırdın.',
        'texts': {
            'text1': 'Yaşayanların Dünyasına dönmek için talimatları takip et.',
        },
    },
    'ps2_6': {
        'title': 'Ördekler (Hâlâ Ölüsün)',
        'texts': {
            'text1': 'Ördek standına git.',
            'text2': 'Sol elindeki havalı tüfekle ördekleri vur.',
        },
        'achievement': {
            'title': 'Yok Edici Melek',
            'achievedDescription': 'Tek bir mermi bile boşa gitmedi. İşte sertifikan.',
            'unachievedDescription': 'Tek bir mermi harcamadan tüm ördekleri vur.',
        },
    },
    'ps2_7': {
        'title': 'Cehennemden Kedi',
        'texts': {
            'text1': 'Yanan duvarlara değmeden ve çöken tavanların altında kalmadan yanan evden geç. Kötü kediyi değil, iyi kediyi takip et.',
        },
        'achievement': {
            'title': 'İtfaiyeci',
            'achievedDescription': 'Tam bir profesyonel! Yanan evden rekor sürede kaçtın.',
            'unachievedDescription': '140 saniyenin altında yanan evden çıkış yolunu bul.',
        },
    },
    'ps2_8': {
        'title': 'Penguen Klasikleri',
        'texts': {
            'text1': 'Buzun içine düşmeden köpeği kurtar. Bir penguen çok yaklaşırsa alkışlayıp korkut; ama kutup ayısına dikkat et. Kuşu takip et.',
        },
        'achievement': {
            'title': 'Bak Anne, Ruhum Yok!',
            'achievedDescription': 'Hiç alkışlamadan penguenlerden uzak durdun.',
            'unachievedDescription': 'Hiç alkışlamadan penguenlerin önünde kal.',
        },
    },
    'ps2_9': {
        'title': 'Atomaltı Bilinç',
        'texts': {
            'text1': 'Sıkışan adamı serbest bırak ve kaçış kapağına kadar onu takip et. Radyoaktif buhar patlamalarına dikkat et; tehlikeyi anlamak için Geiger sayacını dinle.',
        },
        'achievement': {
            'title': 'Denizaltıcı',
            'achievedDescription': '2 dakikanın altında denizaltından çıktın.',
            'unachievedDescription': '2 dakikanın altında denizaltından çık.',
        },
    },
    'ps2_10': {
        'title': 'Uçurum İçin 1’i Tuşla',
        'texts': {
            'text1': 'Sağ elindeki cam parçalarını fırlatarak uçurum üzerindeki yolu yokla. Taşa düştüğünü duyarsan önün güvenlidir. Boşluğa düşerse ileri yürüme.',
        },
        'achievement': {
            'title': 'Çevre Bilinci Sertifikası',
            'achievedDescription': '20’den az cam parçası fırlatarak uçurumu geçtin.',
            'unachievedDescription': '20’den az cam parçası fırlatarak uçurumu geç.',
        },
    },
    'ps2_11a': {
        'title': 'Ölüm Sana Yakışıyor',
        'successText': 'Aferin, su tabancasını aldın. Şimdi kendini savunma zamanı...',
        'texts': {
            'text1': 'Birinin başı dertte...',
            'text2': 'Su tabancasını almak için çeşmeye git.',
        },
    },
    'ps2_11b': {
        'title': 'Papa’nın Hayvanat Bahçesi',
        'texts': {
            'text1': 'Anıları geri al. Unutulmuş Adamları vur; su tabancası sol elinde.',
        },
        'achievement': {
            'title': 'Ormanın Kralı',
            'achievedDescription': 'Tek bir atış boşa gitmeden tüm unutulmuş adamları alt ettin. Aferin!',
            'unachievedDescription': 'Tek bir atış boşa harcamadan tüm unutulmuş adamları alt et.',
        },
    },
    'ps2_13': {
        'title': 'Ruh Dalışı',
        'texts': {
            'text1': 'Hayatta kalmak için baloncuklara yüz. İlerlerken anıları parçala.',
        },
        'achievement': {
            'title': 'Yaşayanların 10.000 Fersah Altında',
            'achievedDescription': 'Deniz tabanındaki hazineyi buldun.',
            'unachievedDescription': 'Deniz tabanındaki gizli hazineyi bul.',
        },
    },
    'ps2_12': {
        'title': 'Hareketli Atış',
        'texts': {
            'text1': 'Trene ulaş.',
            'text2': 'Sol elindeki havalı tüfekle ördekleri vur.',
        },
        'achievement': {
            'title': 'Bam Bam, Öldün!',
            'achievedDescription': 'Tek bir atış boşa gitmeden tüm ördekleri vurdun.',
            'unachievedDescription': 'Tek bir atış boşa harcamadan tüm ördekleri vur.',
        },
    },
    'ps2_14': {
        'title': 'Söndür',
        'texts': {
            'text1': 'Tekrar yanan evdesin. Önüne kum serperek yolunu yokla. Anı parçalarına yaklaşıp onları yok etmek için yangın söndürücüyü kullan.',
        },
        'achievement': {
            'title': 'Yaşlılara Yardım',
            'achievedDescription': 'Yaşlı Bay Fletcher’ı kurtardın.',
            'unachievedDescription': 'Yaşlı Bay Fletcher’ı kurtar ve evden güvenle çık.',
        },
    },
    'ps2_15': {
        'title': 'Buz Avı',
        'texts': {
            'text1': 'Anı parçalarını yok etmek için sağ elindeki hançerle kutup ayılarını öldür. Penguenler çok yaklaşırsa alkışlayıp uzaklaştır, yoksa buza düşersin.',
        },
        'achievement': {
            'title': 'Penguen Düşmanı',
            'achievedDescription': '10 penguen öldürdün; bu PENGUENLERDEN NEFRET EDİYORUM tişörtünü hak ettin.',
            'unachievedDescription': '10 penguen öldür ve sağ çık.',
        },
    },
    'ps2_16': {
        'title': 'Gök Gürültüsü Domuzları',
        'texts': {
            'text1': 'Anı parçalarını yok et. Yalnızca gök gürültüsü esnasında hareket ederek ayak seslerini gizle.',
        },
        'achievement': {
            'title': 'Fırtına Avcısı',
            'achievedDescription': 'Tüm adımlarını gök gürültüsünün altında gizledin. Aferin!',
            'unachievedDescription': 'Attığın her adımı gök gürültüsünün altında gizle.',
        },
    },
    'ps2_17': {
        'title': 'Kabuklar',
        'texts': {
            'text1': 'Yok ettiğin anıların kabukları arasından yolunu bul.',
        },
        'achievement': {
            'title': 'Anı Yarışçısı',
            'achievedDescription': '4 dakikanın altında anı kabuklarından geçtin.',
            'unachievedDescription': '4 dakikanın altında anı kabuklarından geç.',
        },
    },
    'ps2_18': {
        'title': 'Paparazzi',
        'texts': {
            'text1': 'Bekleme müziğini topla. Sol elindeki su tabancasıyla Papa’nın güçlerini vur. Koşmayı SAKIN bırakma.',
            'text2': 'Sağ elindeki fotoğraf makinesiyle Papa’nın fotoğrafını çekmek için ona yeterince yaklaş.',
        },
        'achievement': {
            'title': 'Film Tasarrufu',
            'achievedDescription': 'Fotoğraf makinenle yalnızca üç kare çekerek Papa Sangre’yi yok ettin.',
            'unachievedDescription': 'Film pahalı, üçten fazla fotoğraf çekme.',
        },
    },
    'ps2_18b': {
        'title': 'Fişten Çekili',
        'texts': {
            'text1': 'Yaşayanların Dünyasına dönmek için neredeyse özgürsün...',
        },
    },
}

GAME_CENTER_NAMES_TR: dict[str, str] = {
    'act1': '1. Perde',
    'act2': '2. Perde',
    'act3': '3. Perde',
    'memoryLost': 'Kayıp anılar',
    '10000steps': '10.000 adım',
    '1000000steps': 'Bir milyon adım',
    'kill25': '25 etkisizleştirme',
    'kil100': '100 etkisizleştirme',
    'kill500': '500 etkisizleştirme',
    'superBullet': 'Süper mermi',
}


def level_title(file_name: str, fallback: str = '', lang: str | None = None) -> str:
    if is_turkish(lang):
        info = LEVELS_TR.get(file_name)
        if info and info.get('title'):
            return str(info['title'])
    return fallback or file_name


def level_pause_text(file_name: str, key: str, fallback: str = '',
                     lang: str | None = None) -> str:
    if is_turkish(lang):
        info = LEVELS_TR.get(file_name)
        texts = info.get('texts') if info else None
        if isinstance(texts, dict) and key in texts:
            return str(texts[key])
    return fallback


def level_success_text(file_name: str, fallback: str = '',
                       lang: str | None = None) -> str:
    if is_turkish(lang):
        info = LEVELS_TR.get(file_name)
        if info and info.get('successText'):
            return str(info['successText'])
    return fallback


def level_achievement_info(file_name: str, ach: dict | None,
                           lang: str | None = None) -> dict:
    ach = dict(ach or {})
    if is_turkish(lang):
        info = LEVELS_TR.get(file_name)
        tr_ach = info.get('achievement') if info else None
        if isinstance(tr_ach, dict):
            ach.update(tr_ach)
    return ach


def game_center_name(ident: str, fallback: str = '', lang: str | None = None) -> str:
    if is_turkish(lang) and ident in GAME_CENTER_NAMES_TR:
        return GAME_CENTER_NAMES_TR[ident]
    return fallback or ident


def game_center_help_tr(ident: str, entries) -> str:
    from .save.achievements import LEVEL_CHECKS  # noqa: PLC0415

    number = {e.file_name: i for i, e in enumerate(entries, 1)}
    title = {
        e.file_name: ' '.join(level_title(e.file_name, e.title, lang='tr').split())
        for e in entries
    }
    ach = {}
    for e in entries:
        a = level_achievement_info(e.file_name, getattr(e, 'achievement', None), lang='tr')
        aid = str(a.get('id', ''))
        if aid:
            ach[aid] = (e.file_name, ' '.join(str(a.get('title', '')).split()))

    def level(fn):
        return f'Bölüm {number.get(fn, "?")}, {title.get(fn, fn)}'

    if ident in ('act1', 'act2', 'act3'):
        levels = [fn for fn, (_t, _a, act, _p) in LEVEL_CHECKS.items() if act == ident]
        nums = sorted(number[fn] for fn in levels if fn in number)
        last = next(fn for fn, (_t, _a, act, p) in LEVEL_CHECKS.items()
                    if act == ident and p >= 100)
        return (f'{nums[0]}. bölümden {nums[-1]}. bölüme kadar tamamla. '
                f'İlerledikçe artar ve {level(last)} bitince kazanılır.')
    if ident == 'memoryLost':
        return (f'Kayıp anılarından 24 tanesini dinle. '
                f'{number.get("ps2_1")}. bölümden ({title.get("ps2_1")}) '
                f'{number.get("ps2_4")}. bölüme ({title.get("ps2_4")}) kadar öldüğünde, '
                f'anlatıcının o ölüm için tüm sözlerini zaten dinlediysen '
                f'yerine kayıp bir anını duyarsın.')
    if ident == '10000steps':
        return 'Bitirdiğin veya yarım bıraktığın tüm oyunlarda toplam yaklaşık 5.000 adım at.'
    if ident == '1000000steps':
        return 'Adına rağmen tüm oyunlarında toplam yaklaşık 42.000 adımda tamamlanır.'
    if ident in ('kill25', 'kil100', 'kill500'):
        n = {'kill25': 25, 'kil100': 100, 'kill500': 500}[ident]
        return (f'Tüm oyunlarında toplam {n} hedefi etkisiz hale getir. '
                'Vurduğun veya bıçakladığın her canavar, ördek, penguen ya da kutup ayısı '
                've yangın söndürücüyle söndürdüğün her ateş sayılır.')
    if ident == 'superBullet':
        parts = []
        for a in ('level_6', 'level_11b', 'level_12'):
            fn, title_str = ach.get(a, ('', a))
            parts.append(f'Bölüm {number.get(fn, "?")} - {title_str}')
        return ('Hiç mermi israf etmeme başarımlarının üçünü de kazan: '
                + ', '.join(parts[:-1]) + f' ve {parts[-1]}. Her biri üçte birini oluşturur.')
    return ''
