package com.mahocan44.papasangre2

import android.annotation.SuppressLint
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import android.media.AudioManager
import android.os.Build
import android.os.Bundle
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import android.provider.Settings as AndroidSettings
import android.view.KeyEvent
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import androidx.activity.OnBackPressedCallback
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import com.chaquo.python.PyObject
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import kotlin.math.abs
import kotlin.math.sqrt

class MainActivity : AppCompatActivity(), SensorEventListener {

    private lateinit var loadingPanel: View
    private lateinit var loadingText: TextView
    private lateinit var splashPanel: View
    private lateinit var splashSubtitle: TextView
    private lateinit var menuPanel: View
    private lateinit var menuTitle: TextView
    private lateinit var menuIntro: TextView
    private lateinit var menuItemsContainer: LinearLayout
    private lateinit var menuBackButton: Button

    private lateinit var playPanel: View
    private lateinit var playLevelTitle: TextView
    private lateinit var btnPause: Button
    private lateinit var btnSkip: Button
    private lateinit var btnStatusHint: Button
    private lateinit var btnShake: Button
    private lateinit var btnPosture: Button
    private lateinit var btnUnplug: Button
    private lateinit var btnJump: Button
    private lateinit var btnLeftHand: Button
    private lateinit var btnClap: Button
    private lateinit var btnRightHand: Button
    private lateinit var btnTurnLeft: Button
    private lateinit var turnSwipeView: TurnSwipeView
    private lateinit var btnTurnRight: Button
    private lateinit var btnLeftFoot: Button
    private lateinit var btnAutoWalk: Button
    private lateinit var btnRightFoot: Button

    private var speechBridge: AndroidSpeechBridge? = null
    private var audioDecoder: AndroidAudioDecoder? = null
    private var session: PyObject? = null

    private lateinit var sensorManager: SensorManager
    private var gyroSensor: Sensor? = null
    private var accelSensor: Sensor? = null
    private var gravitySensor: Sensor? = null
    private var lastGyroTsNs: Long = 0L
    private var lastShakeMs: Long = 0L
    private val gravity = floatArrayOf(0f, 9.81f, 0f)

    private var currentMode: String = "loading"
    private var currentLanguage: String = "tr"
    private var currentTurnMode: String = "swipe"
    private var hapticsEnabled: Boolean = true
    private var canRotateNow: Boolean = false
    private var lastHeadingBucket: Int = -1
    private var headsetPreviouslyPlugged: Boolean = false

    private val headsetReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            val action = intent?.action ?: return
            if (action == AudioManager.ACTION_AUDIO_BECOMING_NOISY) {
                if (currentMode == "playing") {
                    session?.callAttr("trigger_unplug_headphones")
                }
            } else if (action == Intent.ACTION_HEADSET_PLUG) {
                val state = intent.getIntExtra("state", -1)
                if (state == 0 && headsetPreviouslyPlugged && currentMode == "playing") {
                    session?.callAttr("trigger_unplug_headphones")
                }
                if (state == 0 || state == 1) {
                    headsetPreviouslyPlugged = (state == 1)
                }
            }
        }
    }

    /** Callback interface invoked from Python's engine thread. */
    inner class SessionListener {
        @Suppress("unused")
        fun onStateChanged(jsonState: String) {
            runOnUiThread { applyStateJson(jsonState) }
        }

        @Suppress("unused")
        fun onSpeak(text: String, interrupt: Boolean) {
            speechBridge?.speak(text, interrupt)
            runOnUiThread {
                val root = findViewById<View>(android.R.id.content)
                root?.contentDescription = text
            }
        }

        @Suppress("unused")
        fun onError(message: String) {
            runOnUiThread {
                loadingPanel.visibility = View.VISIBLE
                splashPanel.visibility = View.GONE
                menuPanel.visibility = View.GONE
                playPanel.visibility = View.GONE
                loadingText.text = message
            }
        }
    }

    inner class MonoChecker {
        @Suppress("unused")
        fun isMonoEnabled(): Boolean {
            return try {
                AndroidSettings.System.getInt(contentResolver, "master_mono", 0) == 1
            } catch (_: Exception) {
                false
            }
        }
    }

    inner class HapticBridge {
        @Suppress("unused")
        fun rumble() {
            vibrate(95L, 190)
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        volumeControlStream = AudioManager.STREAM_MUSIC

        setContentView(R.layout.activity_main)
        bindViews()
        setupTouchControls()

        sensorManager = getSystemService(Context.SENSOR_SERVICE) as SensorManager
        gyroSensor = sensorManager.getDefaultSensor(Sensor.TYPE_GYROSCOPE)
        accelSensor = sensorManager.getDefaultSensor(Sensor.TYPE_ACCELEROMETER)
        gravitySensor = sensorManager.getDefaultSensor(Sensor.TYPE_GRAVITY)

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (currentMode == "menu" && menuBackButton.visibility != View.VISIBLE) {
                    moveTaskToBack(true)
                } else {
                    session?.callAttr("navigate_back")
                }
            }
        })

        // Pre-load bundled OpenAL Soft so ctypes.CDLL("libopenal.so") resolves immediately
        try {
            System.loadLibrary("openal")
        } catch (_: UnsatisfiedLinkError) {
        }

        speechBridge = AndroidSpeechBridge(this)
        audioDecoder = AndroidAudioDecoder()

        Thread { bootstrapEngine() }.start()
    }

    private fun bindViews() {
        loadingPanel = findViewById(R.id.loadingPanel)
        loadingText = findViewById(R.id.loadingText)
        splashPanel = findViewById(R.id.splashPanel)
        splashSubtitle = findViewById(R.id.splashSubtitle)
        menuPanel = findViewById(R.id.menuPanel)
        menuTitle = findViewById(R.id.menuTitle)
        menuIntro = findViewById(R.id.menuIntro)
        menuItemsContainer = findViewById(R.id.menuItemsContainer)
        menuBackButton = findViewById(R.id.menuBackButton)

        playPanel = findViewById(R.id.playPanel)
        playLevelTitle = findViewById(R.id.playLevelTitle)
        btnPause = findViewById(R.id.btnPause)
        btnSkip = findViewById(R.id.btnSkip)
        btnStatusHint = findViewById(R.id.btnStatusHint)
        btnShake = findViewById(R.id.btnShake)
        btnPosture = findViewById(R.id.btnPosture)
        btnUnplug = findViewById(R.id.btnUnplug)
        btnJump = findViewById(R.id.btnJump)
        btnLeftHand = findViewById(R.id.btnLeftHand)
        btnClap = findViewById(R.id.btnClap)
        btnRightHand = findViewById(R.id.btnRightHand)
        btnTurnLeft = findViewById(R.id.btnTurnLeft)
        turnSwipeView = findViewById(R.id.turnSwipeView)
        btnTurnRight = findViewById(R.id.btnTurnRight)
        btnLeftFoot = findViewById(R.id.btnLeftFoot)
        btnAutoWalk = findViewById(R.id.btnAutoWalk)
        btnRightFoot = findViewById(R.id.btnRightFoot)
    }

    @SuppressLint("ClickableViewAccessibility")
    private fun setupTouchControls() {
        splashPanel.setOnClickListener {
            session?.callAttr("skip_splash")
        }
        menuBackButton.setOnClickListener {
            vibrate(15L, 80)
            session?.callAttr("navigate_back")
        }

        btnPause.setOnClickListener {
            vibrate(25L, 120)
            session?.callAttr("trigger_pause")
        }
        btnSkip.setOnClickListener {
            vibrate(20L, 110)
            session?.callAttr("trigger_skip")
        }
        btnStatusHint.setOnClickListener {
            vibrate(15L, 80)
            session?.callAttr("speak_status_hint")
        }
        btnShake.setOnClickListener {
            vibrate(35L, 170)
            session?.callAttr("trigger_shake")
        }
        btnPosture.setOnClickListener {
            vibrate(20L, 100)
            session?.callAttr("cycle_phone_orientation")
        }
        btnUnplug.setOnClickListener {
            vibrate(30L, 150)
            session?.callAttr("trigger_unplug_headphones")
        }

        // Direct one-tap chord buttons for single-finger and TalkBack accessibility
        btnClap.setOnClickListener {
            vibrate(40L, 180)
            session?.callAttr("send_action", "clap", "down")
        }
        btnJump.setOnClickListener {
            vibrate(45L, 190)
            session?.callAttr("send_action", "jump", "down")
        }

        // Low-latency press/release bindings (also support simultaneous multi-touch chords!)
        bindActionTouch(btnLeftFoot, "foot_left", 24L, 120)
        bindActionTouch(btnRightFoot, "foot_right", 24L, 120)
        bindActionTouch(btnLeftHand, "hand_left", 20L, 130)
        bindActionTouch(btnRightHand, "hand_right", 20L, 130)

        // Smart Walk Forward: hold for continuous steady L->R->L->R steps, or tap for 1 clean step
        bindAutoWalkTouch(btnAutoWalk)

        // Hold-to-turn buttons (plus quick tap / TalkBack double-tap = 30-degree turn!)
        bindTurnHold(btnTurnLeft, "left")
        bindTurnHold(btnTurnRight, "right")

        // Swipe-to-turn middle pad with 30-degree haptic detents and tap-to-hear status
        turnSwipeView.onTurnRadians = { rad ->
            if (currentMode == "playing" && (currentTurnMode == "swipe" || currentTurnMode == "both")) {
                session?.callAttr("add_turn_radians", rad)
            }
        }
        turnSwipeView.onDetentTick = {
            if (canRotateNow) {
                vibrate(12L, 65)
            }
        }
        turnSwipeView.onTapWithoutDrag = {
            vibrate(14L, 75)
            session?.callAttr("speak_status_hint")
        }
    }

    @SuppressLint("ClickableViewAccessibility")
    private fun bindAutoWalkTouch(button: Button) {
        var handledByTouch = false
        button.setOnTouchListener { v, event ->
            when (event.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    handledByTouch = true
                    v.isPressed = true
                    vibrate(22L, 125)
                    session?.callAttr("set_auto_walk_hold", true)
                    true
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    v.isPressed = false
                    session?.callAttr("set_auto_walk_hold", false)
                    if (event.actionMasked == MotionEvent.ACTION_UP) {
                        v.performClick()
                    }
                    handledByTouch = false
                    true
                }
                else -> false
            }
        }
        button.setOnClickListener {
            if (!handledByTouch) {
                vibrate(22L, 125)
                session?.callAttr("step_auto_foot")
            }
        }
    }

    @SuppressLint("ClickableViewAccessibility")
    private fun bindActionTouch(button: Button, action: String, vibMs: Long, amp: Int) {
        var handledByTouch = false
        button.setOnTouchListener { v, event ->
            when (event.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    handledByTouch = true
                    v.isPressed = true
                    vibrate(vibMs, amp)
                    session?.callAttr("send_action", action, "down")
                    true
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    v.isPressed = false
                    session?.callAttr("send_action", action, "up")
                    if (event.actionMasked == MotionEvent.ACTION_UP) {
                        v.performClick()
                    }
                    handledByTouch = false
                    true
                }
                else -> false
            }
        }
        // TalkBack double-tap triggers onClick without MotionEvent.ACTION_DOWN
        button.setOnClickListener {
            if (!handledByTouch) {
                vibrate(vibMs, amp)
                session?.callAttr("send_action", action, "down")
                session?.callAttr("send_action", action, "up")
            }
        }
    }

    @SuppressLint("ClickableViewAccessibility")
    private fun bindTurnHold(button: Button, direction: String) {
        var handledByTouch = false
        var downMs = 0L
        button.setOnTouchListener { v, event ->
            when (event.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    handledByTouch = true
                    downMs = System.currentTimeMillis()
                    v.isPressed = true
                    vibrate(15L, 70)
                    session?.callAttr("set_turn_hold", direction, true)
                    true
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    v.isPressed = false
                    session?.callAttr("set_turn_hold", direction, false)
                    val heldMs = System.currentTimeMillis() - downMs
                    // Quick tap turns a clean 30 degrees instead of a tiny 2-degree twitch
                    if (event.actionMasked == MotionEvent.ACTION_UP && heldMs < 150L) {
                        val deg = if (direction == "left") 25.0 else -25.0
                        session?.callAttr("add_turn_radians", Math.toRadians(deg))
                    }
                    if (event.actionMasked == MotionEvent.ACTION_UP) {
                        v.performClick()
                    }
                    handledByTouch = false
                    true
                }
                else -> false
            }
        }
        button.setOnClickListener {
            if (!handledByTouch) {
                // TalkBack tap nudges turn by 30 degrees for single-tap accessibility
                vibrate(16L, 80)
                val deg = if (direction == "left") 30.0 else -30.0
                session?.callAttr("add_turn_radians", Math.toRadians(deg))
            }
        }
    }

    private fun bootstrapEngine() {
        try {
            val resourceDir = File(filesDir, "ps2_res").apply { mkdirs() }
            val writableDir = File(filesDir, "ps2_data").apply { mkdirs() }
            val hrtfDir = File(resourceDir, "hrtf").apply { mkdirs() }

            // Extract IRCAM 1050 HRTF (78 KB) for OpenAL Soft
            val hrtfTarget = File(hrtfDir, "papa_ircam_1050.mhr")
            if (!hrtfTarget.exists() || hrtfTarget.length() == 0L) {
                assets.open("hrtf/papa_ircam_1050.mhr").use { input ->
                    FileOutputStream(hrtfTarget).use { output -> input.copyTo(output) }
                }
            }

            // Prefer zero-copy memory-mapped gamedata.pak directly inside the APK
            var apkPath = ""
            var pakOffset = 0L
            var pakLength = 0L
            var pakFile = ""
            try {
                assets.openFd("gamedata.pak").use { afd ->
                    apkPath = applicationInfo.sourceDir
                    pakOffset = afd.startOffset
                    pakLength = afd.length
                }
            } catch (_: Exception) {
                val extractedPak = File(resourceDir, "gamedata.pak")
                if (!extractedPak.exists() || extractedPak.length() == 0L) {
                    assets.open("gamedata.pak").use { input ->
                        FileOutputStream(extractedPak).use { output -> input.copyTo(output) }
                    }
                }
                pakFile = extractedPak.absolutePath
            }

            if (!Python.isStarted()) {
                Python.start(AndroidPlatform(this))
            }
            val py = Python.getInstance()
            val mod = py.getModule("papasangre2.mobile_session")
            val sess = mod.callAttr("create_session", SessionListener())
            session = sess
            sess.callAttr(
                "start",
                resourceDir.absolutePath,
                writableDir.absolutePath,
                applicationInfo.nativeLibraryDir,
                apkPath,
                pakOffset,
                pakLength,
                pakFile,
                audioDecoder,
                speechBridge,
                MonoChecker(),
                HapticBridge(),
            )
        } catch (exc: Exception) {
            runOnUiThread {
                loadingText.text = exc.stackTraceToString()
            }
        }
    }

    private fun applyStateJson(jsonStr: String) {
        val state = JSONObject(jsonStr)
        val mode = state.optString("mode", "loading")
        val lang = state.optString("language", "tr")
        val turnMode = state.optString("turnMode", "swipe")
        val haptics = state.optBoolean("haptics", true)
        val skipAvailable = state.optBoolean("skipAvailable", false)
        val orientation = state.optString("phoneOrientation", "flat")
        val levelTitle = state.optString("levelTitle", "")

        val canRotate = state.optBoolean("canRotate", false)
        val canWalk = state.optBoolean("canWalk", false)
        val canHands = state.optBoolean("canHands", false)
        val canJump = state.optBoolean("canJump", false)
        val leftReady = state.optBoolean("leftFootReady", false)
        val rightReady = state.optBoolean("rightFootReady", false)
        val bearingDeg = state.optInt("bearingDeg", 0)
        val compass = state.optString("compass", "")
        val statusText = state.optString("statusText", "")

        currentMode = mode
        currentTurnMode = turnMode
        hapticsEnabled = haptics
        canRotateNow = canRotate

        if (mode == "playing" && canRotate) {
            val bucket = bearingDeg / 30
            if (lastHeadingBucket != -1 && bucket != lastHeadingBucket) {
                vibrate(10L, 55)
            }
            lastHeadingBucket = bucket
        } else {
            lastHeadingBucket = -1
        }

        currentLanguage = lang
        speechBridge?.setLanguage(lang)

        updateLocalizedControlLabels(
            lang = lang,
            orientation = orientation,
            skipAvailable = skipAvailable,
            turnMode = turnMode,
            canRotate = canRotate,
            canWalk = canWalk,
            canHands = canHands,
            canJump = canJump,
            leftReady = leftReady,
            rightReady = rightReady,
            bearingDeg = bearingDeg,
            compass = compass,
            statusText = statusText,
        )

        if (mode == "quit") {
            finish()
            return
        }

        loadingPanel.visibility = if (mode == "loading") View.VISIBLE else View.GONE
        splashPanel.visibility = if (mode == "splash") View.VISIBLE else View.GONE
        menuPanel.visibility = if (mode == "menu") View.VISIBLE else View.GONE
        playPanel.visibility = if (mode == "playing") View.VISIBLE else View.GONE

        if (mode == "menu") {
            renderMenu(state)
        } else if (mode == "playing") {
            playLevelTitle.text = levelTitle.ifBlank { "Papa Sangre II" }
        }
    }

    private fun updateLocalizedControlLabels(
        lang: String,
        orientation: String,
        skipAvailable: Boolean,
        turnMode: String,
        canRotate: Boolean,
        canWalk: Boolean,
        canHands: Boolean,
        canJump: Boolean,
        leftReady: Boolean,
        rightReady: Boolean,
        bearingDeg: Int,
        compass: String,
        statusText: String,
    ) {
        val tr = (lang == "tr")
        splashSubtitle.text = if (tr) {
            "Kulaklık takın • Devam etmek için dokunun"
        } else {
            "Put on headphones • Tap anywhere to continue"
        }
        menuBackButton.text = if (tr) "← Geri" else "← Back"

        btnPause.text = if (tr) "Duraklat" else "Pause"
        btnSkip.text = if (tr) "Atla" else "Skip"
        btnSkip.isEnabled = skipAvailable
        btnSkip.alpha = if (skipAvailable) 1.0f else 0.30f
        btnSkip.background = ContextCompat.getDrawable(
            this,
            if (skipAvailable) R.drawable.bg_pad_foot_ready else R.drawable.bg_pad_action
        )
        btnSkip.contentDescription = if (tr) {
            if (skipAvailable) "Anlatımı atla, kullanılabilir" else "Atla, şu an kullanılamıyor"
        } else {
            if (skipAvailable) "Skip narration, available" else "Skip, unavailable"
        }

        val hintSuffix = if (tr) "İpucu" else "Hint"
        btnStatusHint.text = if (statusText.isNotBlank()) {
            "$statusText • $bearingDeg° $compass"
        } else {
            "$bearingDeg° $compass • $hintSuffix"
        }
        btnStatusHint.contentDescription = if (tr) {
            "$statusText. Yön $bearingDeg derece $compass. Ayrıntılı ipucu için dokunun."
        } else {
            "$statusText. Heading $bearingDeg degrees $compass. Tap for detailed hint."
        }

        btnShake.text = if (tr) "Salla" else "Shake"
        btnPosture.text = when (orientation) {
            "portrait" -> if (tr) "Duruş: Dikey" else "Hold: Upright"
            "landscape" -> if (tr) "Duruş: Yatay" else "Hold: Sideways"
            else -> if (tr) "Duruş: Düz" else "Hold: Flat"
        }
        btnUnplug.text = if (tr) "Kulaklık" else "Unplug"
        btnUnplug.contentDescription = if (tr) "Kulaklığı çıkar" else "Unplug headphones"

        btnJump.text = if (tr) "Zıpla" else "Jump"
        btnJump.alpha = if (canJump) 1.0f else 0.32f
        btnJump.background = ContextCompat.getDrawable(
            this,
            if (canJump) R.drawable.bg_pad_foot_ready else R.drawable.bg_pad_action
        )
        btnJump.contentDescription = if (tr) {
            if (canJump) "Zıpla, açık" else "Zıpla, şu an kilitli"
        } else {
            if (canJump) "Jump, unlocked" else "Jump, currently locked"
        }

        val lockedTag = if (tr) ", şu an kilitli" else ", currently locked"
        val readyTag = if (tr) ", hazır" else ", ready"

        btnLeftHand.text = if (tr) "SOL EL" else "LEFT HAND"
        btnClap.text = if (tr) "ALKIŞ" else "CLAP"
        btnRightHand.text = if (tr) "SAĞ EL" else "RIGHT HAND"
        val handAlpha = if (canHands) 1.0f else 0.30f
        btnLeftHand.alpha = handAlpha
        btnClap.alpha = handAlpha
        btnRightHand.alpha = handAlpha
        btnLeftHand.contentDescription = btnLeftHand.text.toString() + if (canHands) readyTag else lockedTag
        btnClap.contentDescription = btnClap.text.toString() + if (canHands) readyTag else lockedTag
        btnRightHand.contentDescription = btnRightHand.text.toString() + if (canHands) readyTag else lockedTag

        btnTurnLeft.text = if (tr) "◄ SOLA" else "◄ LEFT"
        btnTurnRight.text = if (tr) "SAĞA ►" else "RIGHT ►"
        val rotAlpha = if (canRotate) 1.0f else 0.30f
        btnTurnLeft.alpha = rotAlpha
        btnTurnRight.alpha = rotAlpha
        turnSwipeView.alpha = rotAlpha
        btnTurnLeft.contentDescription = (if (tr) "Sola dön" else "Turn left") + if (canRotate) "" else lockedTag
        btnTurnRight.contentDescription = (if (tr) "Sağa dön" else "Turn right") + if (canRotate) "" else lockedTag

        turnSwipeView.swipeEnabled = canRotate && (turnMode == "swipe" || turnMode == "both")
        turnSwipeView.headingText = "$bearingDeg° $compass"
        turnSwipeView.labelText = if (!canRotate) {
            if (tr) "DÖNME KİLİTLİ" else "TURN LOCKED"
        } else when (turnMode) {
            "gyro" -> if (tr) "JİROSKOP AKTİF" else "GYRO ACTIVE"
            "both" -> if (tr) "◄ KAYDIR VEYA DÖN ►" else "◄ SWIPE OR GYRO ►"
            "buttons" -> if (tr) "DÜĞMELERLE DÖN" else "BUTTONS MODE"
            else -> if (tr) "◄ KAYDIRARAK DÖN ►" else "◄ SWIPE TO TURN ►"
        }
        turnSwipeView.contentDescription = "${turnSwipeView.headingText}, ${turnSwipeView.labelText}"

        btnLeftFoot.text = if (tr) "SOL AYAK" else "LEFT FOOT"
        btnAutoWalk.text = if (tr) "İLERİ\nYÜRÜ" else "WALK\nFORWARD"
        btnRightFoot.text = if (tr) "SAĞ AYAK" else "RIGHT FOOT"

        btnLeftFoot.alpha = if (leftReady) 1.0f else if (canWalk) 0.55f else 0.28f
        btnRightFoot.alpha = if (rightReady) 1.0f else if (canWalk) 0.55f else 0.28f
        btnAutoWalk.alpha = if (canWalk) 1.0f else 0.28f

        btnLeftFoot.background = ContextCompat.getDrawable(
            this,
            if (leftReady) R.drawable.bg_pad_foot_ready else R.drawable.bg_pad_foot
        )
        btnRightFoot.background = ContextCompat.getDrawable(
            this,
            if (rightReady) R.drawable.bg_pad_foot_ready else R.drawable.bg_pad_foot
        )
        btnAutoWalk.background = ContextCompat.getDrawable(
            this,
            if (canWalk) R.drawable.bg_pad_foot_ready else R.drawable.bg_pad_action
        )

        btnLeftFoot.contentDescription = (if (tr) "Sol ayak" else "Left foot") +
            if (leftReady) readyTag else lockedTag
        btnRightFoot.contentDescription = (if (tr) "Sağ ayak" else "Right foot") +
            if (rightReady) readyTag else lockedTag
        btnAutoWalk.contentDescription = if (tr) {
            if (canWalk) "İleri yürü, otomatik adım için basılı tutun veya bir adım için dokunun"
            else "İleri yürü, şu an kilitli"
        } else {
            if (canWalk) "Walk forward, hold for steady steps or tap for one step"
            else "Walk forward, currently locked"
        }
    }

    private fun renderMenu(state: JSONObject) {
        menuTitle.text = state.optString("title", "Papa Sangre II")
        val intro = state.optString("intro", "")
        if (intro.isNotBlank()) {
            menuIntro.text = intro
            menuIntro.visibility = View.VISIBLE
        } else {
            menuIntro.visibility = View.GONE
        }
        menuBackButton.visibility = if (state.optBoolean("cancellable", false)) {
            View.VISIBLE
        } else {
            View.GONE
        }

        menuItemsContainer.removeAllViews()
        val items = state.optJSONArray("items") ?: return
        val density = resources.displayMetrics.density
        val padH = (16 * density).toInt()
        val padV = (14 * density).toInt()
        val gap = (10 * density).toInt()

        for (i in 0 until items.length()) {
            val obj = items.getJSONObject(i)
            val idx = obj.getInt("index")
            val label = obj.getString("label")
            val enabled = obj.optBoolean("enabled", true)
            val adjustable = obj.optBoolean("adjustable", false)

            if (adjustable) {
                val row = LinearLayout(this).apply {
                    orientation = LinearLayout.HORIZONTAL
                    layoutParams = LinearLayout.LayoutParams(
                        LinearLayout.LayoutParams.MATCH_PARENT,
                        LinearLayout.LayoutParams.WRAP_CONTENT
                    ).apply { bottomMargin = gap }
                }
                val minusBtn = makeMenuButton("−", enabled, padH, padV).apply {
                    layoutParams = LinearLayout.LayoutParams(
                        (60 * density).toInt(),
                        LinearLayout.LayoutParams.MATCH_PARENT
                    ).apply { marginEnd = (6 * density).toInt() }
                    contentDescription = if (currentLanguage == "tr") "$label, azalt" else "$label, decrease"
                    setOnClickListener {
                        vibrate(15L, 80)
                        session?.callAttr("adjust_menu_item", idx, -1.0)
                    }
                }
                val mainBtn = makeMenuButton(label, enabled, padH, padV).apply {
                    layoutParams = LinearLayout.LayoutParams(
                        0,
                        LinearLayout.LayoutParams.WRAP_CONTENT,
                        1f
                    )
                    setOnClickListener {
                        vibrate(15L, 80)
                        session?.callAttr("select_menu_item", idx)
                    }
                }
                val plusBtn = makeMenuButton("+", enabled, padH, padV).apply {
                    layoutParams = LinearLayout.LayoutParams(
                        (60 * density).toInt(),
                        LinearLayout.LayoutParams.MATCH_PARENT
                    ).apply { marginStart = (6 * density).toInt() }
                    contentDescription = if (currentLanguage == "tr") "$label, artır" else "$label, increase"
                    setOnClickListener {
                        vibrate(15L, 80)
                        session?.callAttr("adjust_menu_item", idx, +1.0)
                    }
                }
                row.addView(minusBtn)
                row.addView(mainBtn)
                row.addView(plusBtn)
                menuItemsContainer.addView(row)
            } else {
                val btn = makeMenuButton(label, enabled, padH, padV).apply {
                    layoutParams = LinearLayout.LayoutParams(
                        LinearLayout.LayoutParams.MATCH_PARENT,
                        LinearLayout.LayoutParams.WRAP_CONTENT
                    ).apply { bottomMargin = gap }
                    setOnClickListener {
                        vibrate(18L, 90)
                        session?.callAttr("select_menu_item", idx)
                    }
                }
                menuItemsContainer.addView(btn)
            }
        }
    }

    private fun makeMenuButton(text: String, enabled: Boolean, padH: Int, padV: Int): Button {
        return Button(this).apply {
            this.text = text
            isAllCaps = false
            textSize = 17f
            setTextColor(if (enabled) 0xFFF4F1EC.toInt() else 0xFF7B7672.toInt())
            background = ContextCompat.getDrawable(this@MainActivity, R.drawable.bg_menu_button)
            setPadding(padH, padV, padH, padV)
            alpha = if (enabled) 1.0f else 0.55f
            minHeight = (56 * resources.displayMetrics.density).toInt()
        }
    }

    // --------------------------------------------------- Hardware sensors
    override fun onSensorChanged(event: SensorEvent?) {
        if (event == null || currentMode != "playing") return
        when (event.sensor.type) {
            Sensor.TYPE_GRAVITY -> {
                gravity[0] = event.values[0]
                gravity[1] = event.values[1]
                gravity[2] = event.values[2]
            }
            Sensor.TYPE_GYROSCOPE -> {
                if (currentTurnMode != "gyro" && currentTurnMode != "both") {
                    lastGyroTsNs = event.timestamp
                    return
                }
                if (lastGyroTsNs != 0L) {
                    val dt = (event.timestamp - lastGyroTsNs) / 1_000_000_000.0
                    if (dt in 0.0001..0.2) {
                        // Project gyroscope angular velocity onto world-up (gravity) axis
                        // so turning works naturally whether the phone is upright, angled, or flat.
                        val gNorm = sqrt(
                            gravity[0] * gravity[0] +
                                gravity[1] * gravity[1] +
                                gravity[2] * gravity[2]
                        ).coerceAtLeast(0.1f)
                        val yawRate = (
                            event.values[0] * (gravity[0] / gNorm) +
                                event.values[1] * (gravity[1] / gNorm) +
                                event.values[2] * (gravity[2] / gNorm)
                            ).toDouble()
                        if (abs(yawRate) > 0.035) {
                            session?.callAttr("add_turn_radians", yawRate * dt)
                        }
                    }
                }
                lastGyroTsNs = event.timestamp
            }
            Sensor.TYPE_ACCELEROMETER -> {
                val ax = event.values[0]
                val ay = event.values[1]
                val az = event.values[2]
                if (gravitySensor == null) {
                    // Low-pass filter accelerometer to estimate gravity vector
                    gravity[0] = 0.8f * gravity[0] + 0.2f * ax
                    gravity[1] = 0.8f * gravity[1] + 0.2f * ay
                    gravity[2] = 0.8f * gravity[2] + 0.2f * az
                }
                val gForce = sqrt(ax * ax + ay * ay + az * az) / SensorManager.GRAVITY_EARTH
                val nowMs = System.currentTimeMillis()
                if (gForce > 2.35f && nowMs - lastShakeMs > 380L) {
                    lastShakeMs = nowMs
                    vibrate(30L, 160)
                    session?.callAttr("trigger_shake")
                }
            }
        }
    }

    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) {}

    // ---------------------------------------- External keyboard / gamepad
    override fun dispatchKeyEvent(event: KeyEvent): Boolean {
        if (currentMode == "playing") {
            val phase = when (event.action) {
                KeyEvent.ACTION_DOWN -> if (event.repeatCount == 0) "down" else null
                KeyEvent.ACTION_UP -> "up"
                else -> null
            }
            if (phase != null) {
                val mapped = when (event.keyCode) {
                    KeyEvent.KEYCODE_A, KeyEvent.KEYCODE_BUTTON_L2 -> "foot_left"
                    KeyEvent.KEYCODE_D, KeyEvent.KEYCODE_BUTTON_R2 -> "foot_right"
                    KeyEvent.KEYCODE_Q, KeyEvent.KEYCODE_BUTTON_L1 -> "hand_left"
                    KeyEvent.KEYCODE_E, KeyEvent.KEYCODE_BUTTON_R1 -> "hand_right"
                    KeyEvent.KEYCODE_ENTER, KeyEvent.KEYCODE_BUTTON_A -> "skip"
                    KeyEvent.KEYCODE_ESCAPE, KeyEvent.KEYCODE_BUTTON_START -> "pause"
                    KeyEvent.KEYCODE_CTRL_LEFT, KeyEvent.KEYCODE_CTRL_RIGHT,
                    KeyEvent.KEYCODE_BUTTON_Y -> "shake"
                    KeyEvent.KEYCODE_U, KeyEvent.KEYCODE_BUTTON_X -> "unplug_headphones"
                    KeyEvent.KEYCODE_DPAD_UP -> "phone_upright"
                    KeyEvent.KEYCODE_DPAD_DOWN -> "phone_sideways"
                    else -> null
                }
                if (mapped == "pause" && phase == "down") {
                    session?.callAttr("trigger_pause")
                    return true
                }
                if (mapped != null) {
                    session?.callAttr("send_action", mapped, phase)
                    return true
                }
                if (event.keyCode == KeyEvent.KEYCODE_DPAD_LEFT) {
                    session?.callAttr("set_turn_hold", "left", phase == "down")
                    return true
                }
                if (event.keyCode == KeyEvent.KEYCODE_DPAD_RIGHT) {
                    session?.callAttr("set_turn_hold", "right", phase == "down")
                    return true
                }
                if (event.keyCode == KeyEvent.KEYCODE_W) {
                    session?.callAttr("set_auto_walk_hold", phase == "down")
                    return true
                }
                if (event.keyCode == KeyEvent.KEYCODE_H && phase == "down") {
                    session?.callAttr("speak_status_hint")
                    return true
                }
            }
        }
        return super.dispatchKeyEvent(event)
    }

    private fun vibrate(durationMs: Long, amplitude: Int) {
        if (!hapticsEnabled) return
        try {
            val vibrator = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                val vm = getSystemService(Context.VIBRATOR_MANAGER_SERVICE) as VibratorManager
                vm.defaultVibrator
            } else {
                @Suppress("DEPRECATION")
                getSystemService(Context.VIBRATOR_SERVICE) as Vibrator
            }
            if (vibrator.hasVibrator()) {
                vibrator.vibrate(VibrationEffect.createOneShot(durationMs, amplitude.coerceIn(1, 255)))
            }
        } catch (_: Exception) {
        }
    }

    override fun onResume() {
        super.onResume()
        lastGyroTsNs = 0L
        gyroSensor?.let { sensorManager.registerListener(this, it, SensorManager.SENSOR_DELAY_GAME) }
        accelSensor?.let { sensorManager.registerListener(this, it, SensorManager.SENSOR_DELAY_GAME) }
        gravitySensor?.let { sensorManager.registerListener(this, it, SensorManager.SENSOR_DELAY_GAME) }
        val filter = IntentFilter().apply {
            addAction(AudioManager.ACTION_AUDIO_BECOMING_NOISY)
            addAction(Intent.ACTION_HEADSET_PLUG)
        }
        ContextCompat.registerReceiver(this, headsetReceiver, filter, ContextCompat.RECEIVER_NOT_EXPORTED)
        session?.callAttr("on_app_resume")
    }

    override fun onPause() {
        super.onPause()
        sensorManager.unregisterListener(this)
        try {
            unregisterReceiver(headsetReceiver)
        } catch (_: Exception) {
        }
        session?.callAttr("on_app_pause")
    }

    override fun onDestroy() {
        super.onDestroy()
        try {
            session?.callAttr("stop")
        } catch (_: Exception) {
        }
        speechBridge?.shutdown()
    }
}
