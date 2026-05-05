#include "preprocessing.h"
#include "config.h"
#include <Arduino.h>
#include <string.h>
#include <stdlib.h>

// Internal buffers allocated in PSRAM
static uint8_t* s_bg_frame   = nullptr;
static uint8_t* s_diff_frame = nullptr;
static int s_last_hand_area  = 0;
static int s_last_roi_x = 0, s_last_roi_y = 0, s_last_roi_w = 0, s_last_roi_h = 0;

// Max ROI as fraction of frame (prevents whole-frame false detections)
#define MAX_ROI_FRAC 0.80f

bool preprocess_init() {
    s_bg_frame = (uint8_t*)ps_malloc(INPUT_WIDTH * INPUT_HEIGHT);
    s_diff_frame = (uint8_t*)ps_malloc(INPUT_WIDTH * INPUT_HEIGHT);
    if (!s_bg_frame || !s_diff_frame) {
        Serial.println("[Preprocess] PSRAM allocation failed!");
        return false;
    }
    memset(s_bg_frame, 128, INPUT_WIDTH * INPUT_HEIGHT);
    memset(s_diff_frame, 0, INPUT_WIDTH * INPUT_HEIGHT);
    Serial.println("[Preprocess] Buffers allocated in PSRAM");
    return true;
}

void preprocess_capture_background(const camera_fb_t* fb) {
    if (!fb || !s_bg_frame) return;
    memcpy(s_bg_frame, fb->buf, INPUT_WIDTH * INPUT_HEIGHT);
    Serial.println("[Preprocess] Background reference captured");
}

// Nearest-neighbor crop+resize
static void crop_resize(const uint8_t* src, int src_w, int src_h,
                         int roi_x, int roi_y, int roi_w, int roi_h,
                         uint8_t* dst, int dst_w, int dst_h) {
    for (int dy = 0; dy < dst_h; dy++) {
        for (int dx = 0; dx < dst_w; dx++) {
            int sx = roi_x + (dx * roi_w) / dst_w;
            int sy = roi_y + (dy * roi_h) / dst_h;
            sx = (sx < src_w) ? sx : src_w - 1;
            sy = (sy < src_h) ? sy : src_h - 1;
            dst[dy * dst_w + dx] = src[sy * src_w + sx];
        }
    }
}

// Histogram equalization to normalize contrast (makes dark-bg images
// look closer to the bright-bg Kaggle training data)
static void equalize_histogram(uint8_t* img, int n) {
    uint32_t hist[256] = {0};
    for (int i = 0; i < n; i++) hist[img[i]]++;

    // Build CDF
    uint32_t cdf[256];
    cdf[0] = hist[0];
    for (int i = 1; i < 256; i++) cdf[i] = cdf[i-1] + hist[i];

    uint32_t cdf_min = 0;
    for (int i = 0; i < 256; i++) { if (cdf[i]) { cdf_min = cdf[i]; break; } }

    // Map pixels
    for (int i = 0; i < n; i++) {
        uint32_t c = cdf[img[i]];
        img[i] = (uint8_t)(((c - cdf_min) * 255) / (n - cdf_min + 1));
    }
}

bool preprocess_extract_hand(const camera_fb_t* fb, uint8_t* output) {
    if (!fb || !s_bg_frame || !s_diff_frame || !output) return false;

    const uint8_t* frame = fb->buf;
    const int W = INPUT_WIDTH, H = INPUT_HEIGHT;

    // 1. Background subtraction
    int foreground_count = 0;
    int min_x = W, min_y = H, max_x = 0, max_y = 0;

    for (int y = 0; y < H; y++) {
        for (int x = 0; x < W; x++) {
            int idx = y * W + x;
            int diff = abs((int)frame[idx] - (int)s_bg_frame[idx]);
            uint8_t fg = (diff >= BG_THRESHOLD) ? 255 : 0;
            s_diff_frame[idx] = fg;
            if (fg) {
                foreground_count++;
                if (x < min_x) min_x = x;
                if (x > max_x) max_x = x;
                if (y < min_y) min_y = y;
                if (y > max_y) max_y = y;
            }
        }
    }

    s_last_hand_area = foreground_count;

    if (foreground_count < MIN_HAND_AREA) {
        memset(output, 128, W * H);
        return false;
    }

    // 2. Padding around bounding box
    int pad = W / 10;
    int roi_x = max(0, min_x - pad);
    int roi_y = max(0, min_y - pad);
    int roi_w = min(W - roi_x, (max_x - min_x) + 1 + 2 * pad);
    int roi_h = min(H - roi_y, (max_y - min_y) + 1 + 2 * pad);

    // 3. Cap ROI size — if detection covers most of the frame (shadow/noise),
    //    fall back to a centered square at MAX_ROI_FRAC of the frame
    int max_dim = (int)(W * MAX_ROI_FRAC);
    if (roi_w > max_dim || roi_h > max_dim) {
        int side = max_dim;
        roi_x = (W - side) / 2;
        roi_y = (H - side) / 2;
        roi_w = side;
        roi_h = side;
    }

    // 4. Make ROI square
    if (roi_w > roi_h) {
        int d = roi_w - roi_h;
        roi_y = max(0, roi_y - d / 2);
        roi_h = min(H - roi_y, roi_w);
    } else if (roi_h > roi_w) {
        int d = roi_h - roi_w;
        roi_x = max(0, roi_x - d / 2);
        roi_w = min(W - roi_x, roi_h);
    }

    s_last_roi_x = roi_x; s_last_roi_y = roi_y;
    s_last_roi_w = roi_w; s_last_roi_h = roi_h;

    // 5. Crop + resize
    crop_resize(frame, W, H, roi_x, roi_y, roi_w, roi_h, output, W, H);

    // 6. Histogram equalization — normalizes contrast so dark-background
    //    camera images match the bright-background training distribution
    equalize_histogram(output, W * H);

    return true;
}

int preprocess_last_hand_area() {
    return s_last_hand_area;
}

void preprocess_last_roi(int* x, int* y, int* w, int* h) {
    if (x) *x = s_last_roi_x;
    if (y) *y = s_last_roi_y;
    if (w) *w = s_last_roi_w;
    if (h) *h = s_last_roi_h;
}
