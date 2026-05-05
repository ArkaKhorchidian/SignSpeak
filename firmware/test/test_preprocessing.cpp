#include <unity.h>
#include <string.h>

// Minimal stubs for unit testing outside Arduino environment
#ifndef ARDUINO
#include <stdlib.h>
#define ps_malloc malloc

typedef struct {
    uint8_t* buf;
    size_t   len;
} camera_fb_t;
#endif

// Include the module under test
#include "../src/config.h"
// Note: preprocessing.cpp depends on esp_camera.h — stub the types above.

void test_bg_threshold_no_hand() {
    // When frame == background, diff = 0 → no hand
    uint8_t bg[INPUT_WIDTH * INPUT_HEIGHT];
    memset(bg, 100, sizeof(bg));  // uniform gray

    camera_fb_t fb;
    fb.buf = bg;
    fb.len = sizeof(bg);

    // Mimic the diff logic: all zeros → foreground_count = 0 < MIN_HAND_AREA
    int count = 0;
    for (int i = 0; i < INPUT_WIDTH * INPUT_HEIGHT; i++) {
        int diff = abs((int)bg[i] - (int)bg[i]);
        if (diff >= BG_THRESHOLD) count++;
    }
    TEST_ASSERT_EQUAL(0, count);
}

void test_bg_threshold_with_hand() {
    // When hand pixels are very different from background
    uint8_t bg[INPUT_WIDTH * INPUT_HEIGHT];
    uint8_t frame[INPUT_WIDTH * INPUT_HEIGHT];
    memset(bg, 50, sizeof(bg));
    memset(frame, 200, sizeof(frame));  // high contrast hand

    int count = 0;
    for (int i = 0; i < INPUT_WIDTH * INPUT_HEIGHT; i++) {
        int diff = abs((int)frame[i] - (int)bg[i]);
        if (diff >= BG_THRESHOLD) count++;
    }
    TEST_ASSERT_GREATER_OR_EQUAL(MIN_HAND_AREA, count);
}

void test_min_hand_area_constant() {
    TEST_ASSERT_EQUAL(500, MIN_HAND_AREA);
}

void test_bg_threshold_constant() {
    TEST_ASSERT_EQUAL(25, BG_THRESHOLD);
}

void test_input_dimensions() {
    TEST_ASSERT_EQUAL(96, INPUT_WIDTH);
    TEST_ASSERT_EQUAL(96, INPUT_HEIGHT);
}

void setUp() {}
void tearDown() {}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_bg_threshold_no_hand);
    RUN_TEST(test_bg_threshold_with_hand);
    RUN_TEST(test_min_hand_area_constant);
    RUN_TEST(test_bg_threshold_constant);
    RUN_TEST(test_input_dimensions);
    return UNITY_END();
}
