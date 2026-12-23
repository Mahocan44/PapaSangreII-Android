package com.mahocan44.papasangre2

import android.content.Context
import android.media.AudioAttributes
import android.speech.tts.TextToSpeech
import java.util.Locale

/**
 * Android TextToSpeech bridge supporting live Turkish (tr-TR) and English (en-US) switching.
 */
class AndroidSpeechBridge(context: Context) : TextToSpeech.OnInitListener {

    private val lock = Any()
    private var tts: TextToSpeech? = TextToSpeech(context.applicationContext, this)
    private var ready = false
    private var currentLang = "tr"
    private val pending = ArrayDeque<Pair<String, Boolean>>()

    override fun onInit(status: Int) {
        synchronized(lock) {
            if (status == TextToSpeech.SUCCESS) {
                ready = true
                tts?.setAudioAttributes(
                    AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_ASSISTANCE_ACCESSIBILITY)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                        .build()
                )
                applyLocaleLocked(currentLang)
                while (pending.isNotEmpty()) {
                    val (text, interrupt) = pending.removeFirst()
                    speakLocked(text, interrupt)
                }
            }
        }
    }

    fun setLanguage(langCode: String) {
        synchronized(lock) {
            val normalized = if (langCode.lowercase(Locale.ROOT).startsWith("en")) "en" else "tr"
            if (normalized == currentLang && ready) return
            currentLang = normalized
            if (ready) {
                applyLocaleLocked(normalized)
            }
        }
    }

    fun speak(text: String, interrupt: Boolean) {
        if (text.isBlank()) return
        synchronized(lock) {
            if (!ready) {
                if (interrupt) pending.clear()
                pending.addLast(text to interrupt)
                return
            }
            speakLocked(text, interrupt)
        }
    }

    fun cancel() {
        synchronized(lock) {
            pending.clear()
            tts?.stop()
        }
    }

    fun shutdown() {
        synchronized(lock) {
            pending.clear()
            ready = false
            tts?.stop()
            tts?.shutdown()
            tts = null
        }
    }

    private fun applyLocaleLocked(code: String) {
        val locale = if (code == "tr") Locale("tr", "TR") else Locale.US
        val res = tts?.setLanguage(locale) ?: TextToSpeech.LANG_NOT_SUPPORTED
        if (res == TextToSpeech.LANG_MISSING_DATA || res == TextToSpeech.LANG_NOT_SUPPORTED) {
            tts?.language = Locale.getDefault()
        }
    }

    private fun speakLocked(text: String, interrupt: Boolean) {
        val mode = if (interrupt) TextToSpeech.QUEUE_FLUSH else TextToSpeech.QUEUE_ADD
        tts?.speak(text, mode, null, "ps2_${System.nanoTime()}")
    }
}
