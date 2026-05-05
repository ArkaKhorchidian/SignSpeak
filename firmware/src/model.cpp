#include "model.h"
#include "model_data.h"
#include "config.h"
#include <Arduino.h>

// TensorFlow Lite Micro headers
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_log.h"
#include "tensorflow/lite/schema/schema_generated.h"

// =============================================================================
// Globals
// =============================================================================
static uint8_t*                           s_tensor_arena   = nullptr;
static const tflite::Model*               s_model          = nullptr;
// Conv2D, DepthwiseConv2D, AveragePool2D, FullyConnected, Reshape, Mean, Pad = 7 ops
static tflite::MicroMutableOpResolver<7>  s_resolver;
static tflite::MicroInterpreter*          s_interpreter    = nullptr;
static TfLiteTensor*                      s_input          = nullptr;
static TfLiteTensor*                      s_output         = nullptr;
static uint32_t                           s_last_infer_ms  = 0;

bool model_init() {
    // Allocate tensor arena in PSRAM
    s_tensor_arena = (uint8_t*)ps_malloc(TENSOR_ARENA_SIZE);
    if (!s_tensor_arena) {
        Serial.println("[Model] Failed to allocate tensor arena in PSRAM!");
        return false;
    }

    // Load model from flash
    s_model = tflite::GetModel(signspeak_model_data);
    if (s_model->version() != TFLITE_SCHEMA_VERSION) {
        Serial.printf("[Model] Schema mismatch: %d vs %d\n",
                      s_model->version(), TFLITE_SCHEMA_VERSION);
        return false;
    }

    // Register only the ops our model uses
    s_resolver.AddConv2D();
    s_resolver.AddDepthwiseConv2D();
    s_resolver.AddAveragePool2D();
    s_resolver.AddFullyConnected();
    s_resolver.AddReshape();
    s_resolver.AddMean();
    s_resolver.AddPad();

    // Create interpreter
    static tflite::MicroInterpreter static_interpreter(
        s_model, s_resolver, s_tensor_arena, TENSOR_ARENA_SIZE
    );
    s_interpreter = &static_interpreter;

    if (s_interpreter->AllocateTensors() != kTfLiteOk) {
        Serial.println("[Model] AllocateTensors() failed!");
        return false;
    }

    s_input  = s_interpreter->input(0);
    s_output = s_interpreter->output(0);

    // Validate shapes — onnx2tf outputs NHWC: [1, H, W, 1]
    if (s_input->dims->size != 4 ||
        s_input->dims->data[1] != INPUT_HEIGHT ||
        s_input->dims->data[2] != INPUT_WIDTH ||
        s_input->dims->data[3] != 1) {
        Serial.printf("[Model] Unexpected input shape: [%d,%d,%d,%d]\n",
            s_input->dims->data[0], s_input->dims->data[1],
            s_input->dims->data[2], s_input->dims->data[3]);
        return false;
    }
    if (s_output->dims->data[1] != NUM_CLASSES) {
        Serial.printf("[Model] Unexpected output classes: %d\n", s_output->dims->data[1]);
        return false;
    }

    Serial.printf("[Model] Loaded: %u KB arena, input INT8 [1,1,%d,%d], output [1,%d]\n",
                  TENSOR_ARENA_SIZE / 1024, INPUT_HEIGHT, INPUT_WIDTH, NUM_CLASSES);
    return true;
}

int model_predict(const uint8_t* input_96x96, float* confidence) {
    if (!s_interpreter || !input_96x96) return -1;

    // Model uses float32 I/O — normalize pixels to [-1, 1] (matches training)
    float* in_data    = s_input->data.f;
    const int n_pixels = INPUT_WIDTH * INPUT_HEIGHT;

    for (int i = 0; i < n_pixels; i++) {
        float normalized = (float)input_96x96[i] / 255.0f;
        in_data[i] = (normalized - 0.5f) / 0.5f;  // → [-1, 1]
    }

    // Run inference
    uint32_t t0 = millis();
    if (s_interpreter->Invoke() != kTfLiteOk) {
        Serial.println("[Model] Invoke() failed!");
        return -1;
    }
    s_last_infer_ms = millis() - t0;

    // Read float32 output logits
    float* out_data = s_output->data.f;

    // Temperature scaling (T=0.5): sharpens softmax so correct predictions
    // display meaningfully high confidence rather than low flat probabilities
    const float inv_temp = 2.0f;
    float logits[NUM_CLASSES];
    float max_logit = -1e9f;
    for (int i = 0; i < NUM_CLASSES; i++) {
        logits[i] = out_data[i] * inv_temp;
        if (logits[i] > max_logit) max_logit = logits[i];
    }

    // Softmax (numerically stable)
    float sum = 0.0f;
    float probs[NUM_CLASSES];
    for (int i = 0; i < NUM_CLASSES; i++) {
        probs[i] = expf(logits[i] - max_logit);
        sum += probs[i];
    }

    int best = 0;
    float best_prob = 0.0f;
    for (int i = 0; i < NUM_CLASSES; i++) {
        probs[i] /= sum;
        if (probs[i] > best_prob) {
            best_prob = probs[i];
            best = i;
        }
    }

    if (confidence) *confidence = best_prob;
    return best;
}

uint32_t model_last_inference_ms() {
    return s_last_infer_ms;
}
