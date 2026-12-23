package com.mahocan44.papasangre2

import android.content.Context
import android.graphics.Canvas
import android.graphics.Paint
import android.util.AttributeSet
import android.view.MotionEvent
import android.view.View
import kotlin.math.PI

/**
 * Wide swipe-to-turn touch strip matching Papa Sangre II's original touch-turning feel.
 * Dragging right turns clockwise (negative radians in engine convention);
 * dragging left turns counter-clockwise (positive radians).
 */
class TurnSwipeView @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null,
    defStyleAttr: Int = 0,
) : View(context, attrs, defStyleAttr) {

    var onTurnRadians: ((Double) -> Unit)? = null
    var swipeEnabled: Boolean = true
    var labelText: String = ""
        set(value) {
            field = value
            invalidate()
        }

    private var activePointerId = MotionEvent.INVALID_POINTER_ID
    private var lastX = 0f
    private var visualPhase = 0f

    private val tickPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = 0x55E53935
        strokeWidth = 3f
    }
    private val textPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = 0xFFE8E4E0.toInt()
        textAlign = Paint.Align.CENTER
        textSize = 38f
    }

    override fun onTouchEvent(event: MotionEvent): Boolean {
        if (!swipeEnabled) return false
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                activePointerId = event.getPointerId(0)
                lastX = event.x
                parent?.requestDisallowInterceptTouchEvent(true)
                isPressed = true
                return true
            }
            MotionEvent.ACTION_MOVE -> {
                val idx = event.findPointerIndex(activePointerId)
                if (idx >= 0) {
                    val x = event.getX(idx)
                    val dx = x - lastX
                    lastX = x
                    val w = width.coerceAtLeast(1).toFloat()
                    // Full width drag = ~220 degrees (comfortable one-thumb turn)
                    val deltaRad = -(dx / w) * (1.22 * PI)
                    if (deltaRad != 0.0) {
                        visualPhase = (visualPhase + dx) % 48f
                        onTurnRadians?.invoke(deltaRad)
                        invalidate()
                    }
                }
                return true
            }
            MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                activePointerId = MotionEvent.INVALID_POINTER_ID
                isPressed = false
                performClick()
                return true
            }
        }
        return super.onTouchEvent(event)
    }

    override fun performClick(): Boolean {
        return super.performClick()
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val w = width.toFloat()
        val h = height.toFloat()
        val step = 48f
        var x = visualPhase
        while (x < w) {
            if (x > 12f && x < w - 12f) {
                canvas.drawLine(x, h * 0.22f, x, h * 0.34f, tickPaint)
                canvas.drawLine(x, h * 0.66f, x, h * 0.78f, tickPaint)
            }
            x += step
        }
        if (labelText.isNotEmpty()) {
            textPaint.textSize = (h * 0.19f).coerceIn(26f, 44f)
            val baseline = h / 2f - (textPaint.descent() + textPaint.ascent()) / 2f
            canvas.drawText(labelText, w / 2f, baseline, textPaint)
        }
    }
}
