#pragma once
#include <driver/gpio.h>

/**
 * imu_wake.h — MPU6050 wake-on-motion for power management
 *
 * The IMU is used exclusively as a wake-on-motion trigger.
 * Its accelerometer data is NOT fed into the model.
 *
 * When the system has been idle (NOTHING class for IDLE_TIMEOUT_FRAMES frames
 * AND no motion for SLEEP_TIMEOUT_MS ms), it enters ESP32 light sleep.
 * The MPU6050 interrupt wakes the system on any motion above threshold.
 */

/**
 * Initialize MPU6050 and configure wake-on-motion mode.
 * @return true on success
 */
bool imu_init();

/**
 * Attach ISR to the IMU interrupt GPIO and enable interrupt.
 * @param pin  GPIO pin connected to MPU6050 INT output
 */
void imu_enable_interrupt(gpio_num_t pin);

/**
 * Check and clear the motion-detected interrupt flag.
 * @return true if motion was detected since the last call
 */
bool imu_motion_detected();

/**
 * Put MPU6050 into low-power wake-on-motion mode and
 * enter ESP32 light sleep. Returns when motion wakes the system.
 */
void imu_enter_sleep();
