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
    private lateinit var btnShake: Button
    private lateinit var btnPosture: Button
    private lateinit var btnUnplug: Button
    private lateinit var btnLeftHand: Button
    private lateinit var btnClap: Button
    private lateinit var btnRightHand: Button
    private lateinit var btnTurnLeft: Button
    private lateinit var turnSwipeView: TurnSwipeView
    private lateinit var btnTurnRight: Button
    private lateinit var btnLeftFoot: Button
    private lateinit var btnJump: Button
    private lateinit var btnRightFoot: Button

    private var speechBridge: AndroidSpeechBridge? = null
    private var audioDecoder: AndroidAudioDecoder? = null
    private var session: PyObject? = null

    private lateinit var sensorManager: SensorManager
    private var gyroSensor: Sensor? = null
    private var accelSensor: Sensor? = null
    private var lastGyroTsNs: Long = 0L
    private var lastShakeMs: Long = 0L

    private var currentMode: String = "loading"
    private var currentLanguage: String = "tr"
    private var currentTurnMode: String = "swipe"
    private var hapticsEnabled: Boolean = true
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
        btnShake = findViewById(R.id.btnShake)
        btnPosture = findViewById(R.id.btnPosture)
        btnUnplug = findViewById(R.id.btnUnplug)
        btnLeftHand = findViewById(R.id.btnLeftHand)
        btnClap = findViewById(R.id.btnClap)
        btnRightHand = findViewById(R.id.btnRightHand)
        btnTurnLeft = findViewById(R.id.btnTurnLeft)
        turnSwipeView = findViewById(R.id.turnSwipeView)
        btnTurnRight = findViewById(R.id.btnTurnRight)
        btnLeftFoot = findViewById(R.id.btnLeftFoot)
        btnJump = findViewById(R.id.btnJump)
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

        // Hold-to-turn buttons
        bindTurnHold(btnTurnLeft, "left")
        bindTurnHold(btnTurnRight, "right")

        // Swipe-to-turn middle pad
        turnSwipeView.onTurnRadians = { rad ->
            if (currentMode == "playing" && (currentTurnMode == "swipe" || currentTurnMode == "both")) {
                session?.callAttr("add_turn_radians", rad)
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
        button.setOnTouchListener { v, event ->
            when (event.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    handledByTouch = true
                    v.isPressed = true
                    vibrate(15L, 70)
                    session?.callAttr("set_turn_hold", direction, true)
                    true
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    v.isPressed = false
                    session?.callAttr("set_turn_hold", direction, false)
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

        currentMode = mode
        currentTurnMode = turnMode
        hapticsEnabled = haptics

        if (lang != currentLanguage) {
            currentLanguage = lang
            speechBridge?.setLanguage(lang)
        } else {
            speechBridge?.setLanguage(lang)
        }
        updateLocalizedControlLabels(lang, orientation, skipAvailable, turnMode)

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
        btnSkip.alpha = if (skipAvailable) 1.0f else 0.35f
        btnSkip.contentDescription = if (tr) {
            if (skipAvailable) "Anlatımı atla, kullanılabilir" else "Atla, şu an kullanılamıyor"
        } else {
            if (skipAvailable) "Skip narration, available" else "Skip, unavailable"
        }

        btnShake.text = if (tr) "Salla" else "Shake"
        btnPosture.text = when (orientation) {
            "portrait" -> if (tr) "Duruş: Dikey" else "Hold: Upright"
            "landscape" -> if (tr) "Duruş: Yatay" else "Hold: Sideways"
            else -> if (tr) "Duruş: Düz" else "Hold: Flat"
        }
        btnUnplug.text = if (tr) "Kulaklık Çıkar" else "Unplug"

        btnLeftHand.text = if (tr) "SOL EL" else "LEFT HAND"
        btnClap.text = if (tr) "ALKIŞ" else "CLAP"
        btnRightHand.text = if (tr) "SAĞ EL" else "RIGHT HAND"

        btnTurnLeft.text = if (tr) "◄ SOLA" else "◄ LEFT"
        btnTurnRight.text = if (tr) "SAĞA ►" else "RIGHT ►"
        turnSwipeView.swipeEnabled = (turnMode == "swipe" || turnMode == "both")
        turnSwipeView.labelText = when (turnMode) {
            "gyro" -> if (tr) "JİROSKOP AKTİF" else "GYRO ACTIVE"
            "both" -> if (tr) "◄ KAYDIR VEYA DÖN ►" else "◄ SWIPE OR GYRO ►"
            "buttons" -> if (tr) "DÜĞMELERLE DÖN" else "BUTTONS MODE"
            else -> if (tr) "◄ KAYDIRARAK DÖN ►" else "◄ SWIPE TO TURN ►"
        }
        turnSwipeView.contentDescription = turnSwipeView.labelText

        btnLeftFoot.text = if (tr) "SOL AYAK" else "LEFT FOOT"
        btnJump.text = if (tr) "ZIPLA" else "JUMP"
        btnRightFoot.text = if (tr) "SAĞ AYAK" else "RIGHT FOOT"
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
            Sensor.TYPE_GYROSCOPE -> {
                if (currentTurnMode != "gyro" && currentTurnMode != "both") {
                    lastGyroTsNs = event.timestamp
                    return
                }
                if (lastGyroTsNs != 0L) {
                    val dt = (event.timestamp - lastGyroTsNs) / 1_000_000_000.0
                    if (dt in 0.0001..0.2) {
                        // In portrait hold, rotating around Y/Z axis turns the player
                        val yawRate = (event.values[1] + event.values[2] * 0.5).toDouble()
                        if (kotlin.math.abs(yawRate) > 0.04) {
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
