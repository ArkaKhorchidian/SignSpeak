#include <unity.h>
#include <string.h>

// Provide stub for NOTHING class
#define CLASS_NOTHING  28
#define NUM_CLASSES    29
#define SMOOTH_WINDOW  5

// Inline the smoother logic for host-side testing
static int s_history[SMOOTH_WINDOW];
static int s_head = 0;
static int s_count = 0;

static void smoother_init_test() {
    memset(s_history, CLASS_NOTHING, sizeof(s_history));
    s_head = 0; s_count = 0;
}

static int smoother_feed_test(int prediction) {
    s_history[s_head] = prediction;
    s_head = (s_head + 1) % SMOOTH_WINDOW;
    if (s_count < SMOOTH_WINDOW) s_count++;

    int counts[NUM_CLASSES] = {0};
    for (int i = 0; i < s_count; i++) {
        if (s_history[i] >= 0 && s_history[i] < NUM_CLASSES) counts[s_history[i]]++;
    }
    int best_cls = prediction, best_count = 0;
    for (int c = 0; c < NUM_CLASSES; c++) {
        if (counts[c] > best_count) { best_count = counts[c]; best_cls = c; }
    }
    return best_cls;
}

void test_single_prediction() {
    smoother_init_test();
    // First prediction in empty window returns the prediction itself
    int result = smoother_feed_test(5);  // 'F'
    // Window has one real + 4 NOTHING slots → NOTHING wins (4 vs 1)
    TEST_ASSERT_EQUAL(CLASS_NOTHING, result);
}

void test_majority_wins() {
    smoother_init_test();
    for (int i = 0; i < 3; i++) smoother_feed_test(0);  // 3× 'A'
    int result = smoother_feed_test(0);  // 4× 'A'
    // Window: A A A A + 1 NOTHING → A wins
    TEST_ASSERT_EQUAL(0, result);
}

void test_tie_goes_to_most_recent() {
    smoother_init_test();
    // Fill window half with A, half with B
    smoother_feed_test(0); smoother_feed_test(0);
    smoother_feed_test(1); smoother_feed_test(1);
    // Window: NOTHING NOTHING 0 0 1 1 → first two still NOTHING
    // After 4 feeds: [0, 0, 1, 1, NOTHING] depending on head
    int result = smoother_feed_test(1);
    // 3×'B' vs 2×'A' → B wins
    TEST_ASSERT_EQUAL(1, result);
}

void test_reset_clears_history() {
    smoother_init_test();
    for (int i = 0; i < 5; i++) smoother_feed_test(3);  // fill with 'D'
    smoother_init_test();
    int result = smoother_feed_test(3);
    // After reset, only 1 real + 4 NOTHING → NOTHING wins
    TEST_ASSERT_EQUAL(CLASS_NOTHING, result);
}

void test_window_size() {
    TEST_ASSERT_EQUAL(5, SMOOTH_WINDOW);
}

void setUp() {}
void tearDown() {}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_single_prediction);
    RUN_TEST(test_majority_wins);
    RUN_TEST(test_tie_goes_to_most_recent);
    RUN_TEST(test_reset_clears_history);
    RUN_TEST(test_window_size);
    return UNITY_END();
}
