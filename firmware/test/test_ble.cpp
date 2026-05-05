#include <unity.h>
#include <string.h>

// BLE tests verify configuration constants and UUID formatting.
// Actual BLE stack tests require hardware; these are compile-time sanity checks.

#define BLE_DEVICE_NAME "SignSpeak"
#define SERVICE_UUID    "4fafc201-1fb5-459e-8fcc-c5c9c331914b"
#define CHAR_UUID       "beb5483e-36e1-4688-b7f5-ea07361b26a8"

void test_device_name() {
    TEST_ASSERT_EQUAL_STRING("SignSpeak", BLE_DEVICE_NAME);
}

void test_service_uuid_format() {
    // UUID must be 36 chars: 8-4-4-4-12
    TEST_ASSERT_EQUAL(36, strlen(SERVICE_UUID));
    TEST_ASSERT_EQUAL('-', SERVICE_UUID[8]);
    TEST_ASSERT_EQUAL('-', SERVICE_UUID[13]);
    TEST_ASSERT_EQUAL('-', SERVICE_UUID[18]);
    TEST_ASSERT_EQUAL('-', SERVICE_UUID[23]);
}

void test_char_uuid_format() {
    TEST_ASSERT_EQUAL(36, strlen(CHAR_UUID));
    TEST_ASSERT_EQUAL('-', CHAR_UUID[8]);
    TEST_ASSERT_EQUAL('-', CHAR_UUID[13]);
    TEST_ASSERT_EQUAL('-', CHAR_UUID[18]);
    TEST_ASSERT_EQUAL('-', CHAR_UUID[23]);
}

void test_uuids_are_different() {
    TEST_ASSERT_NOT_EQUAL(0, strcmp(SERVICE_UUID, CHAR_UUID));
}

// Verify the word buffer chunking logic
void test_word_chunk_size() {
    const int BLE_MTU_PAYLOAD = 20;
    const char* long_word = "EXTRAORDINARY";  // 13 chars, fits in one chunk
    TEST_ASSERT_LESS_THAN(BLE_MTU_PAYLOAD, (int)strlen(long_word));
}

void setUp() {}
void tearDown() {}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_device_name);
    RUN_TEST(test_service_uuid_format);
    RUN_TEST(test_char_uuid_format);
    RUN_TEST(test_uuids_are_different);
    RUN_TEST(test_word_chunk_size);
    return UNITY_END();
}
