#include "display.h"
#include "config.h"
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

static Adafruit_SSD1306 s_display(OLED_WIDTH, OLED_HEIGHT, &Wire, -1);

void display_init() {
    // Try both common SSD1306 I2C addresses
    bool ok = s_display.begin(SSD1306_SWITCHCAPVCC, 0x3C);
    if (!ok) {
        Serial.println("[Display] 0x3C failed, trying 0x3D...");
        ok = s_display.begin(SSD1306_SWITCHCAPVCC, 0x3D);
    }
    if (!ok) {
        Serial.println("[Display] SSD1306 not found on 0x3C or 0x3D. Check wiring.");
        return;
    }
    s_display.ssd1306_command(0x81); s_display.ssd1306_command(0xFF); // max contrast
    s_display.fillScreen(SSD1306_WHITE);
    s_display.display();
    delay(500);
    s_display.clearDisplay();
    s_display.setTextColor(SSD1306_WHITE);
    s_display.display();
    Serial.println("[Display] SSD1306 initialized");
}

void display_splash(const char* text) {
    s_display.clearDisplay();
    s_display.setTextSize(2);
    s_display.setTextColor(SSD1306_WHITE);

    // Center horizontally
    int16_t x1, y1;
    uint16_t w, h;
    s_display.getTextBounds(text, 0, 0, &x1, &y1, &w, &h);
    int cx = max(0, (OLED_WIDTH - (int)w) / 2);
    int cy = (OLED_HEIGHT - (int)h) / 2;

    s_display.setCursor(cx, cy);
    s_display.print(text);
    s_display.display();
}

void display_update(char current_letter, const char* word_buffer, float confidence) {
    s_display.clearDisplay();

    // --- Top half: large letter + confidence ---
    s_display.setTextSize(4);
    char letter_str[2] = {current_letter, '\0'};
    // Center the letter
    int16_t x1, y1;
    uint16_t lw, lh;
    s_display.getTextBounds(letter_str, 0, 0, &x1, &y1, &lw, &lh);
    int lx = (OLED_WIDTH / 2 - 30) - (int)lw / 2;  // left portion
    s_display.setCursor(max(0, lx), 0);
    s_display.print(letter_str);

    // Confidence percentage (smaller font, right side)
    s_display.setTextSize(1);
    char conf_str[8];
    snprintf(conf_str, sizeof(conf_str), "%3d%%", (int)(confidence * 100));
    s_display.setCursor(OLED_WIDTH - 28, 4);
    s_display.print(conf_str);

    // Divider line
    s_display.drawFastHLine(0, 32, OLED_WIDTH, SSD1306_WHITE);

    // --- Bottom half: word buffer ---
    s_display.setTextSize(1);
    s_display.setCursor(0, 36);

    // Show last 21 characters of the word buffer (wrap to display width)
    const char* buf = word_buffer;
    int len = strlen(buf);
    const int max_chars = 21;  // 128 px / 6 px per char
    if (len > max_chars) {
        buf += (len - max_chars);  // scroll to end
    }
    s_display.print(buf);

    s_display.display();
}
