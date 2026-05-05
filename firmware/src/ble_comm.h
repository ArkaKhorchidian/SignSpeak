#pragma once

/**
 * ble_comm.h — BLE GATT server for streaming recognized characters
 *
 * Uses NimBLE-Arduino stack (lighter than Bluedroid, better for ESP32S3).
 *
 * Service UUID:    4fafc201-1fb5-459e-8fcc-c5c9c331914b
 * Char UUID:       beb5483e-36e1-4688-b7f5-ea07361b26a8
 * Properties:      NOTIFY + READ
 *
 * Connected Flutter app subscribes to notifications and receives
 * single UTF-8 characters (or complete words on SPACE).
 */

/**
 * Initialize BLE GATT server and start advertising.
 * @param device_name  BLE device name visible during scanning
 */
void ble_init(const char* device_name);

/**
 * Send a single recognized character to the connected client.
 * No-op if no client is connected.
 * @param c  Character to send (UTF-8, single byte)
 */
void ble_send_char(char c);

/**
 * Send a complete word string to the connected client.
 * @param word  Null-terminated string
 */
void ble_send_word(const char* word);

/**
 * @return true if a BLE client is currently connected
 */
bool ble_is_connected();
