package com.mahocan44.papasangre2

import android.media.AudioFormat
import android.media.MediaCodec
import android.media.MediaDataSource
import android.media.MediaExtractor
import android.media.MediaFormat
import java.io.ByteArrayOutputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.min

/**
 * In-memory audio decoder backed by Android's built-in MediaExtractor + MediaCodec.
 * Decodes the original iOS bundle's .m4a (AAC) and .mp3 files straight to interleaved
 * 16-bit signed little-endian PCM without requiring FFmpeg/PyAV.
 */
class AndroidAudioDecoder {

    data class DecodedAudio(
        @JvmField val pcm: ByteArray,
        @JvmField val sampleRate: Int,
        @JvmField val channels: Int,
    )

    private class ByteArrayMediaDataSource(private val data: ByteArray) : MediaDataSource() {
        override fun readAt(position: Long, buffer: ByteArray, offset: Int, size: Int): Int {
            if (position < 0 || position >= data.size) return -1
            val pos = position.toInt()
            val toCopy = min(size, data.size - pos)
            if (toCopy <= 0) return -1
            System.arraycopy(data, pos, buffer, offset, toCopy)
            return toCopy
        }

        override fun getSize(): Long = data.size.toLong()

        override fun close() {}
    }

    fun probeDuration(raw: ByteArray, @Suppress("UNUSED_PARAMETER") path: String): Double {
        val extractor = MediaExtractor()
        return try {
            extractor.setDataSource(ByteArrayMediaDataSource(raw))
            val trackIdx = findAudioTrack(extractor)
            if (trackIdx < 0) {
                0.0
            } else {
                val fmt = extractor.getTrackFormat(trackIdx)
                if (fmt.containsKey(MediaFormat.KEY_DURATION)) {
                    fmt.getLong(MediaFormat.KEY_DURATION) / 1_000_000.0
                } else {
                    0.0
                }
            }
        } catch (_: Exception) {
            0.0
        } finally {
            try {
                extractor.release()
            } catch (_: Exception) {
            }
        }
    }

    fun decode(raw: ByteArray, path: String): DecodedAudio {
        val extractor = MediaExtractor()
        var codec: MediaCodec? = null
        try {
            extractor.setDataSource(ByteArrayMediaDataSource(raw))
            val trackIdx = findAudioTrack(extractor)
            if (trackIdx < 0) {
                throw IllegalArgumentException("No audio track found in $path")
            }
            extractor.selectTrack(trackIdx)
            val format = extractor.getTrackFormat(trackIdx)
            val mime = format.getString(MediaFormat.KEY_MIME)
                ?: throw IllegalArgumentException("Missing MIME type in $path")

            var sampleRate = if (format.containsKey(MediaFormat.KEY_SAMPLE_RATE)) {
                format.getInteger(MediaFormat.KEY_SAMPLE_RATE)
            } else {
                44100
            }
            var channels = if (format.containsKey(MediaFormat.KEY_CHANNEL_COUNT)) {
                format.getInteger(MediaFormat.KEY_CHANNEL_COUNT)
            } else {
                1
            }
            var pcmEncoding = AudioFormat.ENCODING_PCM_16BIT

            codec = MediaCodec.createDecoderByType(mime)
            codec.configure(format, null, null, 0)
            codec.start()

            val outStream = ByteArrayOutputStream(maxOf(raw.size * 4, 8192))
            val info = MediaCodec.BufferInfo()
            var inputDone = false
            var outputDone = false
            var idleSpins = 0

            while (!outputDone && idleSpins < 2000) {
                var progressed = false

                if (!inputDone) {
                    val inIdx = codec.dequeueInputBuffer(5_000L)
                    if (inIdx >= 0) {
                        progressed = true
                        val inBuf = codec.getInputBuffer(inIdx)
                        if (inBuf != null) {
                            inBuf.clear()
                            val sampleSize = extractor.readSampleData(inBuf, 0)
                            if (sampleSize < 0) {
                                codec.queueInputBuffer(
                                    inIdx, 0, 0, 0L,
                                    MediaCodec.BUFFER_FLAG_END_OF_STREAM
                                )
                                inputDone = true
                            } else {
                                val pts = extractor.sampleTime.coerceAtLeast(0L)
                                codec.queueInputBuffer(inIdx, 0, sampleSize, pts, 0)
                                extractor.advance()
                            }
                        }
                    }
                }

                val outIdx = codec.dequeueOutputBuffer(info, 5_000L)
                when {
                    outIdx >= 0 -> {
                        progressed = true
                        val outBuf = codec.getOutputBuffer(outIdx)
                        if (outBuf != null && info.size > 0) {
                            outBuf.position(info.offset)
                            outBuf.limit(info.offset + info.size)
                            appendPcm16(outBuf, info.size, pcmEncoding, outStream)
                        }
                        codec.releaseOutputBuffer(outIdx, false)
                        if ((info.flags and MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0) {
                            outputDone = true
                        }
                    }
                    outIdx == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED -> {
                        progressed = true
                        val outFmt = codec.outputFormat
                        if (outFmt.containsKey(MediaFormat.KEY_SAMPLE_RATE)) {
                            sampleRate = outFmt.getInteger(MediaFormat.KEY_SAMPLE_RATE)
                        }
                        if (outFmt.containsKey(MediaFormat.KEY_CHANNEL_COUNT)) {
                            channels = outFmt.getInteger(MediaFormat.KEY_CHANNEL_COUNT)
                        }
                        if (outFmt.containsKey(MediaFormat.KEY_PCM_ENCODING)) {
                            pcmEncoding = outFmt.getInteger(MediaFormat.KEY_PCM_ENCODING)
                        }
                    }
                    outIdx == MediaCodec.INFO_TRY_AGAIN_LATER -> {
                        if (inputDone) {
                            idleSpins++
                        }
                    }
                }

                if (progressed) {
                    idleSpins = 0
                } else {
                    idleSpins++
                }
            }

            return DecodedAudio(outStream.toByteArray(), sampleRate, channels)
        } finally {
            try {
                codec?.stop()
            } catch (_: Exception) {
            }
            try {
                codec?.release()
            } catch (_: Exception) {
            }
            try {
                extractor.release()
            } catch (_: Exception) {
            }
        }
    }

    private fun findAudioTrack(extractor: MediaExtractor): Int {
        for (i in 0 until extractor.trackCount) {
            val fmt = extractor.getTrackFormat(i)
            val mime = fmt.getString(MediaFormat.KEY_MIME) ?: continue
            if (mime.startsWith("audio/")) {
                return i
            }
        }
        return -1
    }

    private fun appendPcm16(
        buf: ByteBuffer,
        size: Int,
        encoding: Int,
        out: ByteArrayOutputStream,
    ) {
        if (encoding == AudioFormat.ENCODING_PCM_FLOAT) {
            val floatBuf = buf.slice().order(ByteOrder.LITTLE_ENDIAN).asFloatBuffer()
            val count = size / 4
            val tmp = ByteArray(count * 2)
            for (i in 0 until count) {
                val sample = (floatBuf.get(i).coerceIn(-1f, 1f) * 32767f).toInt()
                tmp[i * 2] = (sample and 0xFF).toByte()
                tmp[i * 2 + 1] = ((sample shr 8) and 0xFF).toByte()
            }
            out.write(tmp)
        } else {
            val tmp = ByteArray(size)
            buf.get(tmp)
            out.write(tmp)
        }
    }
}
