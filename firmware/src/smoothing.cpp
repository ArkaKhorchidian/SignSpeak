#include "smoothing.h"
#include "config.h"
#include <string.h>

static int s_history[SMOOTH_WINDOW];
static int s_head = 0;
static int s_count = 0;

void smoother_init() {
    memset(s_history, CLASS_NOTHING, sizeof(s_history));
    s_head  = 0;
    s_count = 0;
}

int smoother_feed(int prediction) {
    // Push into circular buffer
    s_history[s_head] = prediction;
    s_head = (s_head + 1) % SMOOTH_WINDOW;
    if (s_count < SMOOTH_WINDOW) s_count++;

    // Count occurrences of each class in the window
    int counts[NUM_CLASSES] = {0};
    for (int i = 0; i < s_count; i++) {
        int cls = s_history[i];
        if (cls >= 0 && cls < NUM_CLASSES) counts[cls]++;
    }

    // Find the mode
    int best_cls   = prediction;  // tie-break: most recent
    int best_count = 0;
    for (int c = 0; c < NUM_CLASSES; c++) {
        if (counts[c] > best_count) {
            best_count = counts[c];
            best_cls   = c;
        }
    }
    return best_cls;
}

void smoother_reset() {
    memset(s_history, CLASS_NOTHING, sizeof(s_history));
    s_head  = 0;
    s_count = 0;
}
