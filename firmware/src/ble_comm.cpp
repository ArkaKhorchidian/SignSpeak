#include "ble_comm.h"
#include "config.h"
#include <Arduino.h>
#include <NimBLEDevice.h>

#define SERVICE_UUID  "4fafc201-1fb5-459e-8fcc-c5c9c331914b"
#define CHAR_UUID     "beb5483e-36e1-4688-b7f5-ea07361b26a8"

static NimBLEServer*         s_server  = nullptr;
static NimBLECharacteristic* s_char    = nullptr;
static bool                  s_connected = false;

// =============================================================================
// Server callbacks
// =============================================================================
class ServerCallbacks : public NimBLEServerCallbacks {
    void onConnect(NimBLEServer* server, ble_gap_conn_desc* desc) override {
        s_connected = true;
        Serial.printf("[BLE] Client connected: %s\n",
                      NimBLEAddress(desc->peer_ota_addr).toString().c_str());
        // Request larger MTU for potential word streaming
        server->updateConnParams(desc->conn_handle, 12, 12, 0, 100);
    }

    void onDisconnect(NimBLEServer* server) override {
        s_connected = false;
        Serial.println("[BLE] Client disconnected. Restarting advertising.");
        NimBLEDevice::startAdvertising();
    }
};

void ble_init(const char* device_name) {
    NimBLEDevice::init(device_name);
    NimBLEDevice::setMTU(23);  // default MTU; 20 bytes payload sufficient for single chars

    s_server = NimBLEDevice::createServer();
    s_server->setCallbacks(new ServerCallbacks());
    s_server->advertiseOnDisconnect(false);  // we handle it manually

    NimBLEService* service = s_server->createService(SERVICE_UUID);

    s_char = service->createCharacteristic(
        CHAR_UUID,
        NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::NOTIFY
    );
    s_char->setValue("");

    service->start();

    NimBLEAdvertising* advertising = NimBLEDevice::getAdvertising();
    advertising->addServiceUUID(SERVICE_UUID);
    advertising->setScanResponse(true);
    advertising->setMinPreferred(0x06);  // Min connection interval
    advertising->setMaxPreferred(0x12);
    NimBLEDevice::startAdvertising();

    Serial.printf("[BLE] Advertising as '%s'\n", device_name);
    Serial.printf("[BLE] Service: %s\n", SERVICE_UUID);
}

void ble_send_char(char c) {
    if (!s_connected || !s_char) return;
    s_char->setValue((uint8_t*)&c, 1);
    s_char->notify();
}

void ble_send_word(const char* word) {
    if (!s_connected || !s_char || !word) return;
    // Split into 20-byte chunks if needed (default BLE MTU)
    size_t len = strlen(word);
    size_t offset = 0;
    while (offset < len) {
        size_t chunk = min((size_t)20, len - offset);
        s_char->setValue((uint8_t*)(word + offset), chunk);
        s_char->notify();
        offset += chunk;
        if (offset < len) delay(10);  // small gap between chunks
    }
}

bool ble_is_connected() {
    return s_connected;
}
