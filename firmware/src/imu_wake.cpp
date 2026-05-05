#include "imu_wake.h"
#include "config.h"
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include "esp_sleep.h"

static Adafruit_MPU6050 s_mpu;
static volatile bool    s_motion_flag = false;

// =============================================================================
// ISR — called on MPU6050 INT pin falling edge
// =============================================================================
static void IRAM_ATTR imu_isr() {
    s_motion_flag = true;
}

bool imu_init() {
    if (!s_mpu.begin(0x68, &Wire)) {
        Serial.println("[IMU] MPU6050 not found. Continuing without IMU.");
        return false;
    }

    s_mpu.setAccelerometerRange(MPU6050_RANGE_2_G);
    s_mpu.setGyroRange(MPU6050_RANGE_250_DEG);
    s_mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);

    // Configure motion detection interrupt
    // Wake on motion threshold: ~2g ≈ register value 10 (each step ~18 mg)
    s_mpu.setMotionDetectionThreshold(10);
    s_mpu.setMotionDetectionDuration(1);   // 1 ms duration
    s_mpu.setInterruptPinLatch(true);      // Latch interrupt until cleared
    s_mpu.setInterruptPinPolarity(false);  // Active LOW
    s_mpu.setMotionInterrupt(true);

    Serial.println("[IMU] MPU6050 initialized, wake-on-motion threshold: 2g");
    return true;
}

void imu_enable_interrupt(gpio_num_t pin) {
    pinMode((uint8_t)pin, INPUT_PULLUP);
    attachInterrupt(digitalPinToInterrupt((uint8_t)pin), imu_isr, FALLING);
    Serial.printf("[IMU] Interrupt attached to GPIO %d\n", (int)pin);
}

bool imu_motion_detected() {
    if (s_motion_flag) {
        s_motion_flag = false;
        // Clear MPU6050 interrupt status register
        s_mpu.getMotionInterruptStatus();
        return true;
    }
    return false;
}

void imu_enter_sleep() {
    Serial.println("[IMU] Entering light sleep. Waiting for motion ...");
    Serial.flush();

    // Configure ESP32 to wake on IMU interrupt pin (active LOW)
    esp_sleep_enable_ext0_wakeup((gpio_num_t)IMU_INT_PIN, 0);  // wake on LOW

    // Put MPU6050 into cycle mode (low-power wake-on-motion)
    // This reduces MPU current to ~8 µA vs ~3.9 mA in normal mode
    // Note: Adafruit library doesn't expose setCycleMode directly,
    // so write the register manually.
    // PWR_MGMT_1: CYCLE=1, SLEEP=0, TEMP_DIS=1 → 0x28
    Wire.beginTransmission(0x68);
    Wire.write(0x6B);  // PWR_MGMT_1
    Wire.write(0x28);  // CYCLE + TEMP_DIS
    Wire.endTransmission();

    // PWR_MGMT_2: LP_WAKE_CTRL = 1.25 Hz, disable gyro → 0xC7
    Wire.beginTransmission(0x68);
    Wire.write(0x6C);  // PWR_MGMT_2
    Wire.write(0xC7);
    Wire.endTransmission();

    esp_light_sleep_start();

    // After waking, re-initialize MPU6050 to normal mode
    Serial.println("[IMU] Woke from light sleep.");
    s_motion_flag = false;
    imu_init();
}
