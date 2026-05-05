Import("env")
import os

libdeps = os.path.join(env["PROJECT_DIR"], ".pio", "libdeps", env["PIOENV"])
tflite_dir = os.path.join(libdeps, "esp-tflite-micro")

env.Append(CPPPATH=[
    tflite_dir,
    os.path.join(tflite_dir, "third_party", "flatbuffers", "include"),
    os.path.join(tflite_dir, "third_party", "gemmlowp"),
    os.path.join(tflite_dir, "third_party", "ruy"),
])
