#pragma once

#include "esp_camera.h"

/**
 * camera.h — OV2640 initialization and frame capture
 *
 * Configures the OV2640 for 96×96 grayscale at 15 fps using
 * the esp_camera driver (included in ESP32 Arduino core).
 *
 * Pin mapping is fixed for the Seeed XIAO ESP32S3 Sense board.
 */

/**
 * Initialize the OV2640 camera.
 * Must be called once in setup() before any frame capture.
 * @return true on success, false on failure
 */
bool camera_init();

/**
 * Capture a single frame.
 * Caller must call camera_release() when done with the framebuffer.
 * @return pointer to framebuffer, or nullptr on failure
 */
camera_fb_t* camera_capture();

/**
 * Release a framebuffer back to the driver.
 * @param fb framebuffer returned by camera_capture()
 */
void camera_release(camera_fb_t* fb);
