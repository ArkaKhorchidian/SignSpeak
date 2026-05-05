#include "camera.h"
#include "config.h"
#include <Arduino.h>

// =============================================================================
// XIAO ESP32S3 Sense OV2640 pin mapping
// Ref: https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/
// =============================================================================
#define CAM_PIN_PWDN    -1   // Not connected on XIAO ESP32S3 Sense
#define CAM_PIN_RESET   -1   // Software reset via I2C
#define CAM_PIN_XCLK    10
#define CAM_PIN_SIOD    40   // I2C SDA (camera internal bus)
#define CAM_PIN_SIOC    39   // I2C SCL (camera internal bus)
#define CAM_PIN_D7      48
#define CAM_PIN_D6      11
#define CAM_PIN_D5      12
#define CAM_PIN_D4      14
#define CAM_PIN_D3      16
#define CAM_PIN_D2      18
#define CAM_PIN_D1      17
#define CAM_PIN_D0      15
#define CAM_PIN_VSYNC   38
#define CAM_PIN_HREF    47
#define CAM_PIN_PCLK    13

bool camera_init() {
    camera_config_t config;
    config.ledc_channel = LEDC_CHANNEL_0;
    config.ledc_timer   = LEDC_TIMER_0;
    config.pin_d0       = CAM_PIN_D0;
    config.pin_d1       = CAM_PIN_D1;
    config.pin_d2       = CAM_PIN_D2;
    config.pin_d3       = CAM_PIN_D3;
    config.pin_d4       = CAM_PIN_D4;
    config.pin_d5       = CAM_PIN_D5;
    config.pin_d6       = CAM_PIN_D6;
    config.pin_d7       = CAM_PIN_D7;
    config.pin_xclk     = CAM_PIN_XCLK;
    config.pin_pclk     = CAM_PIN_PCLK;
    config.pin_vsync    = CAM_PIN_VSYNC;
    config.pin_href     = CAM_PIN_HREF;
    config.pin_sccb_sda = CAM_PIN_SIOD;
    config.pin_sccb_scl = CAM_PIN_SIOC;
    config.pin_pwdn     = CAM_PIN_PWDN;
    config.pin_reset    = CAM_PIN_RESET;

    config.xclk_freq_hz = 20000000;  // 20 MHz XCLK
    config.pixel_format = PIXFORMAT_GRAYSCALE;
    config.frame_size   = FRAMESIZE_96X96;   // 96×96 directly from sensor
    config.jpeg_quality = 10;
    config.fb_count     = 2;  // Double-buffer for continuous capture
    config.fb_location  = CAMERA_FB_IN_PSRAM;
    config.grab_mode    = CAMERA_GRAB_LATEST;

    esp_err_t err = esp_camera_init(&config);
    if (err != ESP_OK) {
        Serial.printf("[Camera] Init failed: 0x%x\n", err);
        return false;
    }

    // Sensor tweaks for better image quality
    sensor_t* s = esp_camera_sensor_get();
    s->set_brightness(s, 0);     // -2 to 2
    s->set_contrast(s, 0);       // -2 to 2
    s->set_saturation(s, 0);
    s->set_sharpness(s, 0);
    s->set_denoise(s, 1);
    s->set_gain_ctrl(s, 1);      // AGC on
    s->set_exposure_ctrl(s, 1);  // AEC on
    s->set_awb_gain(s, 1);

    Serial.println("[Camera] OV3660 initialized: 96x96 grayscale @ 15 fps");
    return true;
}

camera_fb_t* camera_capture() {
    camera_fb_t* fb = esp_camera_fb_get();
    if (!fb) {
        Serial.println("[Camera] Frame capture failed");
        return nullptr;
    }
    return fb;
}

void camera_release(camera_fb_t* fb) {
    if (fb) {
        esp_camera_fb_return(fb);
    }
}
