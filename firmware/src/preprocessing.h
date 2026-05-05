#pragma once

#include "esp_camera.h"
#include <stdint.h>
#include <stdbool.h>

/**
 * preprocessing.h — Image pipeline: background subtraction + hand ROI extraction
 *
 * Flow:
 *   1. Camera delivers 96×96 grayscale framebuffer
 *   2. compute_background_diff() subtracts reference frame
 *   3. find_hand_roi() locates bounding box of foreground blob
 *   4. crop_and_resize() crops ROI and writes to model input buffer
 */

/**
 * Allocate internal buffers in PSRAM.
 * Call once in setup() before any preprocessing.
 * @return true on success
 */
bool preprocess_init();

/**
 * Capture the current frame as the background reference.
 * Call once at boot after prompting user to clear hand from frame,
 * and again whenever the button is pressed.
 * @param fb current camera framebuffer (96×96 grayscale)
 */
void preprocess_capture_background(const camera_fb_t* fb);

/**
 * Extract and preprocess a hand ROI from the camera frame.
 *
 * Steps:
 *   1. Compute absolute difference from background reference
 *   2. Binary threshold at BG_THRESHOLD
 *   3. Find bounding box of thresholded pixels
 *   4. If foreground area < MIN_HAND_AREA → classify as NOTHING (return false)
 *   5. Crop to bounding box, resize to INPUT_WIDTH × INPUT_HEIGHT
 *   6. Write normalized uint8 pixels to output_96x96
 *
 * @param fb       Current camera framebuffer (96×96 grayscale)
 * @param output   Output buffer: INPUT_WIDTH*INPUT_HEIGHT bytes (caller-allocated)
 * @return true if a hand was detected; false if only background
 */
bool preprocess_extract_hand(const camera_fb_t* fb, uint8_t* output);

/**
 * Return the area (pixel count) of the foreground blob from the last call
 * to preprocess_extract_hand(). Useful for debug output.
 */
int preprocess_last_hand_area();

/**
 * Return the ROI bounding box from the last call to preprocess_extract_hand().
 * All values are in 96×96 pixel coordinates.
 */
void preprocess_last_roi(int* x, int* y, int* w, int* h);
