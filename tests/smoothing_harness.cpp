// Host harness: feeds predictions given on argv to the firmware smoother
// and prints each smoothed output.
#include <cstdio>
#include <cstdlib>
#include "smoothing.h"

int main(int argc, char** argv) {
    smoother_init();
    for (int i = 1; i < argc; i++) {
        std::printf("%d\n", smoother_feed(std::atoi(argv[i])));
    }
    return 0;
}
