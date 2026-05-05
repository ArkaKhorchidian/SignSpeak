#pragma once

/**
 * display.h — SSD1306 OLED driver wrapper
 *
 * Layout:
 *   Top half (32px): current predicted letter (large font) + confidence %
 *   Bottom half (32px): word buffer in 12px font (scrolls if >21 chars)
 */

/** Initialize the SSD1306 via I2C. Call once in setup(). */
void display_init();

/** Show centered splash text (used for boot messages). */
void display_splash(const char* text);

/**
 * Update the display with current recognition state.
 * @param current_letter  Current smoothed prediction (single char, e.g. 'A')
 * @param word_buffer     Null-terminated string of accumulated letters
 * @param confidence      Model confidence [0, 1]
 */
void display_update(char current_letter, const char* word_buffer, float confidence);
