package org.saltyui.lights;

import android.app.Activity;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Typeface;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.accessibility.AccessibilityNodeInfo;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;

public final class Lights extends Activity {
    static { System.loadLibrary("lights"); }

    private static native int step(ByteBuffer output, int state, int kind, int key,
                                   float x, float y, float width, float height, float scale);
    private Surface surface;

    @Override protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        surface = new Surface(this);
        if (saved != null) surface.state = saved.getInt("lights");
        setContentView(surface);
    }

    @Override protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        out.putInt("lights", surface.state);
    }

    private static final class Surface extends View {
        private final ByteBuffer data = ByteBuffer.allocateDirect(2856).order(ByteOrder.LITTLE_ENDIAN);
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private int state;
        private final float density;

        Surface(Context context) {
            super(context);
            density = context.getResources().getDisplayMetrics().density;
            setFocusable(true);
            setClickable(true);
        }

        private String text(int start, int limit) {
            int length = 0;
            while (length < limit && data.get(start + length) != 0) length++;
            byte[] bytes = new byte[length];
            data.position(start);
            data.get(bytes);
            return new String(bytes, StandardCharsets.UTF_8);
        }

        private void send(int kind, int key, float x, float y) {
            if (getWidth() <= 0 || getHeight() <= 0) return;
            int old = data.getInt(20);
            state = step(data, state, kind, key, x / density, y / density,
                         getWidth() / density, getHeight() / density, density);
            if (state == -1) throw new IllegalStateException("BLOOD rejected frame");
            if (getContentDescription() == null || data.getInt(20) != old) {
                setContentDescription(text(40, 96) + ", " + text(136, 96));
            }
            invalidate();
        }

        @Override protected void onSizeChanged(int w, int h, int oldW, int oldH) {
            super.onSizeChanged(w, h, oldW, oldH);
            send(16, 0, 0, 0);
        }

        @Override public boolean onTouchEvent(MotionEvent event) {
            switch (event.getActionMasked()) {
                case MotionEvent.ACTION_DOWN: send(3, 1, event.getX(), event.getY()); break;
                case MotionEvent.ACTION_MOVE: send(5, 1, event.getX(), event.getY()); break;
                case MotionEvent.ACTION_UP: send(4, 1, event.getX(), event.getY()); break;
                case MotionEvent.ACTION_CANCEL:
                case MotionEvent.ACTION_POINTER_DOWN: send(16, 0, 0, 0); break;
                default: break;
            }
            return true;
        }

        @Override public void onInitializeAccessibilityNodeInfo(AccessibilityNodeInfo info) {
            super.onInitializeAccessibilityNodeInfo(info);
            info.setClassName("android.widget.Switch");
            info.setCheckable(true);
            info.setChecked((data.getInt(20) & 4) != 0);
        }

        @Override public boolean performClick() {
            send(14, (int)data.getLong(8), 0, 0);
            super.performClick();
            return true;
        }

        @Override public boolean onKeyDown(int key, KeyEvent event) {
            if (key == KeyEvent.KEYCODE_SPACE || key == KeyEvent.KEYCODE_ENTER ||
                key == KeyEvent.KEYCODE_DPAD_CENTER) {
                if (event.getRepeatCount() == 0) performClick();
                return true;
            }
            return super.onKeyDown(key, event);
        }

        private static int argb(int rgba) { return Integer.rotateRight(rgba, 8); }

        @Override protected void onDraw(Canvas canvas) {
            canvas.drawColor(argb(data.getInt(0)));
            canvas.save();
            canvas.scale(density, density);
            for (int i = 0; i < data.getInt(4); i++) {
                int at = 232 + i * 164;
                float x = data.getFloat(at + 8), y = data.getFloat(at + 12);
                float w = data.getFloat(at + 16), h = data.getFloat(at + 20);
                float size = data.getFloat(at + 24), stroke = data.getFloat(at + 28);
                paint.setColor(argb(data.getInt(at + 4)));
                paint.setStyle(stroke > 0 ? Paint.Style.STROKE : Paint.Style.FILL);
                paint.setStrokeWidth(stroke);
                switch (data.getInt(at)) {
                    case 1:
                        canvas.drawRoundRect(x, y, x + w, y + h, size, size, paint);
                        break;
                    case 2:
                        paint.setTypeface(Typeface.create(Typeface.DEFAULT, data.getInt(at + 32), false));
                        paint.setTextSize(size);
                        canvas.save();
                        canvas.clipRect(x, y, x + w, y + h);
                        canvas.drawText(text(at + 36, 128), x, y + (h - paint.ascent() - paint.descent()) / 2, paint);
                        canvas.restore();
                        break;
                    case 3: canvas.drawLine(x, y, w, h, paint); break;
                    case 4: canvas.save(); canvas.clipRect(x, y, x + w, y + h); break;
                    case 5: canvas.restore(); break;
                    default: throw new IllegalStateException("Unknown drawing command");
                }
            }
            canvas.restore();
        }
    }
}
