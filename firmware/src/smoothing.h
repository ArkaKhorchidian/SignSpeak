#pragma once
#include <stdint.h>

/**
 * smoothing.h — Temporal majority-vote smoother
 *
 * Keeps a circular buffer of the last SMOOTH_WINDOW predictions and
 * returns the mode. On ties, the most recent prediction wins.
 * Suppresses single-frame flicker without adding perceptible latency.
 */

/** Initialize the smoother (zero the history buffer). */
void smoother_init();

/**
 * Feed a new raw prediction and get the smoothed output.
 * @param prediction  Raw class index from model_predict() (0–28)
 * @return            Smoothed class index (mode of last SMOOTH_WINDOW frames)
 */
int smoother_feed(int prediction);

/**
 * Reset the history buffer (e.g., on wake from sleep or user reset).
 */
void smoother_reset();
