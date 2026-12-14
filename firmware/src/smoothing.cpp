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

    // Find the mode.  Walk the history from newest to oldest and only
    // replace the current best on a strictly larger count, so that among
    // tied classes the most recently seen one wins (scanning class indices
    // 0..NUM_CLASSES-1 would instead favour the lowest index, e.g. 'A').
    int best_cls   = prediction;
    int best_count = 0;
    int newest     = (s_head - 1 + SMOOTH_WINDOW) % SMOOTH_WINDOW;
    for (int k = 0; k < s_count; k++) {
        int cls = s_history[(newest - k + SMOOTH_WINDOW) % SMOOTH_WINDOW];
        if (cls >= 0 && cls < NUM_CLASSES && counts[cls] > best_count) {
            best_count = counts[cls];
            best_cls   = cls;
        }
    }
    return best_cls;
}

void smoother_reset() {
    memset(s_history, CLASS_NOTHING, sizeof(s_history));
    s_head  = 0;
    s_count = 0;
}
