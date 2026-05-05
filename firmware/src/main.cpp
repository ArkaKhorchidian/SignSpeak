#include <Arduino.h>
#include <Wire.h>

#include "config.h"
#include "camera.h"
#include "preprocessing.h"
#include "model.h"
#include "smoothing.h"
#include "display.h"
#include "ble_comm.h"
#include "imu_wake.h"

// =============================================================================
// Word buffer
// =============================================================================
static char s_word_buf[WORD_BUFFER_SIZE + 1] = {0};
static int  s_word_len = 0;

static void word_append(char c) {
    if (s_word_len < WORD_BUFFER_SIZE) {
        s_word_buf[s_word_len++] = c;
        s_word_buf[s_word_len] = '\0';
    }
}

static void word_delete() {
    if (s_word_len > 0) {
        s_word_buf[--s_word_len] = '\0';
    }
}

static void word_commit_and_clear() {
    if (s_word_len > 0) {
        ble_send_word(s_word_buf);
        s_word_len = 0;
        s_word_buf[0] = '\0';
    }
}

// =============================================================================
// Setup
// =============================================================================
void setup() {
    Serial.begin(115200);
    delay(2000);
    Serial.println("\n\n=== SignSpeak v1.0 ===");

    // 1. I2C (shared bus for OLED + IMU)
    Wire.begin(I2C_SDA, I2C_SCL);

    // 2. OLED splash
    display_init();
    display_splash("SignSpeak");
    delay(1000);

    // 4. IMU (interrupt disabled — GPIO3 used for confidence LED)
    display_splash("Init IMU...");
    imu_init();
    Wire.begin(I2C_SDA, I2C_SCL);  // reset I2C bus in case IMU left it in bad state

    // 4. Camera
    display_splash("Init Cam...");
    if (!camera_init()) {
        display_splash("Cam FAIL!");
        Serial.println("Camera init failed! Halting.");
        while (true) delay(1000);
    }

    // 5. Preprocessing buffers
    if (!preprocess_init()) {
        display_splash("Mem FAIL!");
        Serial.println("PSRAM allocation failed! Halting.");
        while (true) delay(1000);
    }

    // 6. Capture background reference
    display_splash("Clear hand!\nThen press");
    Serial.println("Clear hand from frame. Press BOOT button or wait 3s ...");
    delay(3000);
    {
        camera_fb_t* fb = camera_capture();
        if (fb) {
            preprocess_capture_background(fb);
            camera_release(fb);
        }
    }

    // 7. TFLite model
    display_splash("Init AI...");
    if (!model_init()) {
        display_splash("Model FAIL");
        Serial.println("Model init failed! Halting.");
        while (true) delay(1000);
    }

    // 8. BLE
    display_splash("Init BLE...");
    ble_init(BLE_DEVICE_NAME);

    // 9. Temporal smoother
    smoother_init();

    // 10. Confidence indicator pins — blink test on boot
    pinMode(CONF_PIN_HIGH, OUTPUT);
    pinMode(CONF_PIN_MED,  OUTPUT);
    pinMode(CONF_PIN_LOW,  OUTPUT);
    Serial.printf("[LED] Pins configured: HIGH=GPIO%d MED=GPIO%d LOW=GPIO%d\n",
                  CONF_PIN_HIGH, CONF_PIN_MED, CONF_PIN_LOW);
    for (int i = 0; i < 3; i++) {
        digitalWrite(CONF_PIN_HIGH, HIGH);
        digitalWrite(CONF_PIN_MED,  HIGH);
        digitalWrite(CONF_PIN_LOW,  HIGH);
        Serial.println("[LED] ON");
        delay(300);
        digitalWrite(CONF_PIN_HIGH, LOW);
        digitalWrite(CONF_PIN_MED,  LOW);
        digitalWrite(CONF_PIN_LOW,  LOW);
        Serial.println("[LED] OFF");
        delay(300);
    }

    // 11. Ready
    display_splash("Ready!");
    Serial.println("SignSpeak ready. Starting inference loop.");
    delay(500);
}

// =============================================================================
// Loop
// =============================================================================
static int  s_prev_smoothed    = CLASS_NOTHING;
static int  s_nothing_streak   = 0;
static uint32_t s_last_motion_ms = 0;
static bool s_view_mode = false;  // stream raw frames when true
static int  s_view_frame_count = 0;  // throttle inference in view mode

// Run inference every Nth frame in view mode (stream all frames at camera rate)
#define VIEW_INFER_EVERY 5

static void handle_serial_commands() {
    while (Serial.available()) {
        char cmd = Serial.read();
        if (cmd == 'v' || cmd == 'V') {
            s_view_mode = !s_view_mode;
            Serial.printf("[Main] View mode %s\n", s_view_mode ? "ON" : "OFF");
        } else if (cmd == 'b' || cmd == 'B') {
            camera_fb_t* bg_fb = camera_capture();
            if (bg_fb) {
                preprocess_capture_background(bg_fb);
                camera_release(bg_fb);
                smoother_reset();
                Serial.println("[Main] Background recaptured.");
            }
        } else if (cmd == 'c' || cmd == 'C') {
            // Capture one preprocessed frame for fine-tuning data collection
            camera_fb_t* cap_fb = camera_capture();
            if (cap_fb) {
                static uint8_t cap_buf[INPUT_WIDTH * INPUT_HEIGHT];
                preprocess_extract_hand(cap_fb, cap_buf);
                camera_release(cap_fb);
                Serial.println("FRAME_START");
                Serial.write(cap_buf, INPUT_WIDTH * INPUT_HEIGHT);
                Serial.println("FRAME_END");
            } else {
                Serial.println("CAPTURE_FAIL");
            }
        }
    }
}

static void stream_frame(const camera_fb_t* raw_fb, int pred, float conf) {
    int rx, ry, rw, rh;
    preprocess_last_roi(&rx, &ry, &rw, &rh);
    // Format: >>>FRAME,<pred>,<conf>,<roi_x>,<roi_y>,<roi_w>,<roi_h>\n<9216 raw bytes>\n
    Serial.printf(">>>FRAME,%d,%.4f,%d,%d,%d,%d\n", pred, conf, rx, ry, rw, rh);
    Serial.write(raw_fb->buf, INPUT_WIDTH * INPUT_HEIGHT);
    Serial.write('\n');
}

void loop() {
    uint32_t t_frame_start = millis();

    // --- 0. Serial commands ---
    handle_serial_commands();

    // --- 1. Button: recapture background ---
    if (digitalRead(RECAPTURE_BTN) == LOW) {
        display_splash("Recapture!");
        delay(1000);
        camera_fb_t* fb = camera_capture();
        if (fb) {
            preprocess_capture_background(fb);
            camera_release(fb);
            smoother_reset();
            Serial.println("[Main] Background recaptured.");
        }
    }

    // --- 2. Capture frame ---
    camera_fb_t* fb = camera_capture();
    if (!fb) {
        Serial.println("[Main] Frame capture failed, skipping.");
        delay(10);
        return;
    }

    // --- 3. Preprocess: background subtraction + ROI ---
    static uint8_t s_model_input[INPUT_WIDTH * INPUT_HEIGHT];
    static uint8_t s_raw_frame[INPUT_WIDTH * INPUT_HEIGHT];
    memcpy(s_raw_frame, fb->buf, INPUT_WIDTH * INPUT_HEIGHT);
    bool hand_detected = preprocess_extract_hand(fb, s_model_input);
    camera_release(fb);

    static int   s_last_raw_pred = CLASS_NOTHING;
    static float s_last_conf     = 1.0f;

    int raw_prediction;
    float confidence;

    // In view mode throttle inference to every VIEW_INFER_EVERY frames so the
    // camera feed streams at camera rate rather than inference rate.
    bool run_infer = !s_view_mode || (++s_view_frame_count % VIEW_INFER_EVERY == 0);

    if (!hand_detected) {
        raw_prediction = CLASS_NOTHING;
        confidence = 1.0f;
        s_last_raw_pred = raw_prediction;
        s_last_conf     = confidence;
    } else if (run_infer) {
        // --- 4. Run inference ---
        raw_prediction = model_predict(s_model_input, &confidence);
        if (raw_prediction < 0) raw_prediction = CLASS_NOTHING;
        s_last_raw_pred = raw_prediction;
        s_last_conf     = confidence;
    } else {
        raw_prediction = s_last_raw_pred;
        confidence     = s_last_conf;
    }

    // --- 5. Temporal smoothing ---
    int smoothed = smoother_feed(raw_prediction);

    // --- 6. Track idle for sleep ---
    if (smoothed == CLASS_NOTHING) {
        s_nothing_streak++;
    } else {
        s_nothing_streak = 0;
        s_last_motion_ms = millis();
        imu_motion_detected();  // clear IMU flag too
    }

    // Sleep disabled during development — re-enable when IMU wakeup is verified
    (void)s_last_motion_ms;

    // --- 7. Word buffer logic (act on transitions) ---
    if (smoothed != s_prev_smoothed) {
        if (smoothed == CLASS_NOTHING) {
            // Idle — do nothing
        } else if (smoothed == CLASS_DELETE) {
            word_delete();
            ble_send_char('\b');
        } else if (smoothed == CLASS_SPACE) {
            word_commit_and_clear();
            word_append(' ');  // keep space in buffer for display
        } else {
            // A–Z
            char letter = CLASS_LABELS[smoothed];
            word_append(letter);
            ble_send_char(letter);
        }
        s_prev_smoothed = smoothed;
    }

    // --- 8. Confidence indicator pins (matches GUI thresholds) ---
    digitalWrite(CONF_PIN_HIGH, confidence >= 0.75f                        ? HIGH : LOW);
    digitalWrite(CONF_PIN_MED,  confidence >= 0.50f && confidence < 0.75f  ? HIGH : LOW);
    digitalWrite(CONF_PIN_LOW,  confidence  < 0.50f                        ? HIGH : LOW);

    // --- 9. Update display ---
    char display_char = (smoothed < NUM_CLASSES) ? CLASS_LABELS[smoothed] : '_';
    display_update(display_char, s_word_buf, confidence);

    // --- 10. Stream frame if view mode enabled ---
    if (s_view_mode) {
        // Wrap raw frame in a temporary struct for streaming
        camera_fb_t raw_fb_wrap = {};
        raw_fb_wrap.buf = s_raw_frame;
        raw_fb_wrap.len = INPUT_WIDTH * INPUT_HEIGHT;
        stream_frame(&raw_fb_wrap, smoothed, confidence);
    }

    // --- 11. Serial debug (suppressed in view mode to reduce serial traffic) ---
    if (!s_view_mode) {
        uint32_t frame_ms = millis() - t_frame_start;
        Serial.printf("[Main] pred=%c(%d) conf=%.2f infer=%ums total=%ums area=%d ble=%s\n",
                      display_char, smoothed, confidence,
                      model_last_inference_ms(), frame_ms,
                      preprocess_last_hand_area(),
                      ble_is_connected() ? "Y" : "N");
    }
}
