package com.mahocan44.papasangre2

import android.content.Context
import android.graphics.Canvas
import android.graphics.Paint
import android.util.AttributeSet
import android.view.MotionEvent
import android.view.View
import kotlin.math.PI
import kotlin.math.abs

/**
 * Wide swipe-to-turn touch strip with live compass heading, haptic 30-degree detents,
 * and tap-for-heading accessibility support.
 */
class TurnSwipeView @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null,
    defStyleAttr: Int = 0,
) : View(context, attrs, defStyleAttr) {

    var onTurnRadians: ((Double) -> Unit)? = null
    var onDetentTick: (() -> Unit)? = null
    var onTapWithoutDrag: (() -> Unit)? = null
    var swipeEnabled: Boolean = true

    var labelText: String = ""
        set(value) {
            field = value
            invalidate()
        }

    var headingText: String = ""
        set(value) {
            field = value
            invalidate()
        }

    private var activePointerId = MotionEvent.INVALID_POINTER_ID
    private var lastX = 0f
    private var totalDragPx = 0f
    private var visualPhase = 0f
    private var detentAccumRad = 0.0

    private val tickPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = 0x55E53935
        strokeWidth = 3f
    }
    private val headingPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = 0xFFFFE082.toInt()
        textAlign = Paint.Align.CENTER
        textSize = 36f
        isFakeBoldText = true
    }
    private val labelPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = 0xFFD7D2CC.toInt()
        textAlign = Paint.Align.CENTER
        textSize = 28f
    }

    override fun onTouchEvent(event: MotionEvent): Boolean {
        if (!swipeEnabled) {
            if (event.actionMasked == MotionEvent.ACTION_UP) {
                onTapWithoutDrag?.invoke()
                performClick()
            }
            return true
        }
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                activePointerId = event.getPointerId(0)
                lastX = event.x
                totalDragPx = 0f
                detentAccumRad = 0.0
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
                    totalDragPx += abs(dx)
                    val w = width.coerceAtLeast(1).toFloat()
                    // Full width drag = ~240 degrees (comfortable 360-degree turning)
                    val deltaRad = -(dx / w) * (1.33 * PI)
                    if (deltaRad != 0.0) {
                        visualPhase = (visualPhase + dx) % 44f
                        detentAccumRad += abs(deltaRad)
                        if (detentAccumRad >= Math.toRadians(30.0)) {
                            detentAccumRad %= Math.toRadians(30.0)
                            onDetentTick?.invoke()
                        }
                        onTurnRadians?.invoke(deltaRad)
                        invalidate()
                    }
                }
                return true
            }
            MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                activePointerId = MotionEvent.INVALID_POINTER_ID
                isPressed = false
                if (event.actionMasked == MotionEvent.ACTION_UP) {
                    if (totalDragPx < 14f) {
                        onTapWithoutDrag?.invoke()
                    }
                    performClick()
                }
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
        val step = 44f
        var x = visualPhase
        while (x < w) {
            if (x > 10f && x < w - 10f) {
                canvas.drawLine(x, h * 0.14f, x, h * 0.26f, tickPaint)
                canvas.drawLine(x, h * 0.74f, x, h * 0.86f, tickPaint)
            }
            x += step
        }
        if (headingText.isNotEmpty()) {
            headingPaint.textSize = (h * 0.21f).coerceIn(24f, 40f)
            canvas.drawText(headingText, w / 2f, h * 0.46f, headingPaint)
        }
        if (labelText.isNotEmpty()) {
            labelPaint.textSize = (h * 0.15f).coerceIn(20f, 32f)
            val y = if (headingText.isNotEmpty()) h * 0.67f else h * 0.55f
            canvas.drawText(labelText, w / 2f, y, labelPaint)
        }
    }
}
