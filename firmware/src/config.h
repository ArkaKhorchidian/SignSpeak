#pragma once

// =============================================================================
// Pin Definitions — Seeed Studio XIAO ESP32S3 Sense
// =============================================================================

// I2C (shared bus for OLED + IMU)
#define I2C_SDA       5
#define I2C_SCL       6

// IMU interrupt pin
#define IMU_INT_PIN   3

// Confidence indicator pins
#define CONF_PIN_HIGH   1   // D0/GPIO1: active at >= 90% confidence
#define CONF_PIN_MED    2   // D1/GPIO2: active at >= 75% confidence
#define CONF_PIN_LOW    3   // D2/GPIO3: active at >= 50% confidence

// Button for manual background recapture (use built-in BOOT button)
#define RECAPTURE_BTN 0

// =============================================================================
// Camera (OV2640 — onboard on XIAO ESP32S3 Sense)
// =============================================================================
#define CAMERA_FPS    15

// =============================================================================
// Preprocessing
// =============================================================================
#define INPUT_WIDTH       96
#define INPUT_HEIGHT      96
#define CAPTURE_WIDTH     96     // Downscale at capture: QQVGA-level
#define CAPTURE_HEIGHT    96
#define BG_THRESHOLD      45     // Background subtraction binary threshold (0-255)
#define MIN_HAND_AREA     300    // Min foreground pixels to count as hand present

// =============================================================================
// Model
// =============================================================================
#define NUM_CLASSES           29
#define TENSOR_ARENA_SIZE     (400 * 1024)  // 400 KB, in PSRAM
#define INFERENCE_TIMEOUT_MS  100           // Skip frame if inference takes longer

// =============================================================================
// Temporal Smoothing
// =============================================================================
#define SMOOTH_WINDOW     5

// =============================================================================
// Power Management
// =============================================================================
#define IDLE_TIMEOUT_FRAMES   30   // Frames of NOTHING before considering sleep
#define SLEEP_TIMEOUT_MS      2000 // Additional ms idle after NOTHING streak

// =============================================================================
// Display
// =============================================================================
#define OLED_WIDTH    128
#define OLED_HEIGHT   64
#define OLED_ADDR     0x3C

// =============================================================================
// BLE
// =============================================================================
#define BLE_DEVICE_NAME "SignSpeak"
// Service UUID:  4fafc201-1fb5-459e-8fcc-c5c9c331914b
// Char UUID:     beb5483e-36e1-4688-b7f5-ea07361b26a8

// =============================================================================
// Class Labels (index → character)
// =============================================================================
// 0-25: A-Z, 26: DELETE (backspace), 27: NOTHING (idle), 28: SPACE
//
// This MUST match the model's output order.  Training uses torchvision
// ImageFolder, which numbers classes by sorted directory name:
// "A".."Z", "del", "nothing", "space".
static const char CLASS_LABELS[NUM_CLASSES] = {
    'A','B','C','D','E','F','G','H','I','J',
    'K','L','M','N','O','P','Q','R','S','T',
    'U','V','W','X','Y','Z',
    '\b',   // 26 = DELETE  ("del")
    '_',    // 27 = NOTHING ("nothing", displayed as underscore when idle)
    ' '     // 28 = SPACE   ("space")
};

#define CLASS_DELETE   26
#define CLASS_NOTHING  27
#define CLASS_SPACE    28

// =============================================================================
// Word Buffer
// =============================================================================
#define WORD_BUFFER_SIZE  64   // Max characters in current word
