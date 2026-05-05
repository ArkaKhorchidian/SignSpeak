#pragma once

#include <stdint.h>
#include <stdbool.h>

/**
 * model.h — TFLite Micro interpreter wrapper
 *
 * Loads the model from the embedded C array (model_data.h),
 * allocates the tensor arena in PSRAM, and runs INT8 inference.
 */

/**
 * Initialize the TFLite Micro interpreter.
 * Loads model_data, allocates tensor arena (TENSOR_ARENA_SIZE in PSRAM).
 * Must be called once in setup() before model_predict().
 * @return true on success
 */
bool model_init();

/**
 * Run inference on a 96×96 grayscale image.
 *
 * Quantizes the input pixels, invokes the interpreter, and returns
 * the predicted class index and confidence.
 *
 * @param input_96x96  Raw uint8 pixels [0, 255], row-major, 96×96
 * @param confidence   Output: softmax probability of winning class [0, 1]
 * @return             Predicted class index (0–28), or -1 on error
 */
int model_predict(const uint8_t* input_96x96, float* confidence);

/**
 * Return inference time from the last call to model_predict() in milliseconds.
 */
uint32_t model_last_inference_ms();
