import 'dart:async';
import 'dart:typed_data';

import 'package:flutter/foundation.dart';
import 'package:flutter_reactive_ble/flutter_reactive_ble.dart';
import 'package:permission_handler/permission_handler.dart';

// =============================================================================
// UUIDs (must match firmware ble_comm.cpp)
// =============================================================================
const String kServiceUuid = '4fafc201-1fb5-459e-8fcc-c5c9c331914b';
const String kCharUuid    = 'beb5483e-36e1-4688-b7f5-ea07361b26a8';

final Uuid serviceUuid = Uuid.parse(kServiceUuid);
final Uuid charUuid    = Uuid.parse(kCharUuid);

enum BleConnectionState { disconnected, scanning, connecting, connected }

// Simple model for a discovered BLE device
class BleDeviceInfo {
  final String id;
  final String name;
  BleDeviceInfo({required this.id, required this.name});
}

// =============================================================================
// BleManager — handles scanning, connection, and character streaming
// =============================================================================
class BleManager extends ChangeNotifier {
  final FlutterReactiveBle _ble = FlutterReactiveBle();

  BleConnectionState _connectionState = BleConnectionState.disconnected;
  BleConnectionState get connectionState => _connectionState;

  bool get isScanning => _connectionState == BleConnectionState.scanning;

  final List<BleDeviceInfo> _discoveredDevices = [];
  List<BleDeviceInfo> get discoveredDevices => List.unmodifiable(_discoveredDevices);

  String _statusMessage = 'Tap Scan to discover SignSpeak devices.';
  String get statusMessage => _statusMessage;

  // Character stream for the display screen
  final StreamController<String> _charStreamController =
      StreamController<String>.broadcast();
  Stream<String> get characterStream => _charStreamController.stream;

  StreamSubscription<DiscoveredDevice>? _scanSubscription;
  StreamSubscription<ConnectionStateUpdate>? _connectionSubscription;
  StreamSubscription<List<int>>? _notifSubscription;

  String? _connectedDeviceId;

  // =============================================================================
  // Permissions
  // =============================================================================
  Future<void> requestPermissions() async {
    await [
      Permission.bluetooth,
      Permission.bluetoothScan,
      Permission.bluetoothConnect,
      Permission.location,
    ].request();
  }

  // =============================================================================
  // Scanning
  // =============================================================================
  void startScan() {
    if (_connectionState == BleConnectionState.scanning) return;
    _discoveredDevices.clear();
    _connectionState = BleConnectionState.scanning;
    _statusMessage = 'Scanning...';
    notifyListeners();

    final seen = <String>{};
    _scanSubscription = _ble
        .scanForDevices(
          withServices: [serviceUuid],
          scanMode: ScanMode.lowLatency,
        )
        .listen(
          (device) {
            if (!seen.contains(device.id)) {
              seen.add(device.id);
              _discoveredDevices.add(
                BleDeviceInfo(id: device.id, name: device.name),
              );
              notifyListeners();
            }
          },
          onError: (e) {
            _statusMessage = 'Scan error: $e';
            _connectionState = BleConnectionState.disconnected;
            notifyListeners();
          },
        );

    // Auto-stop after 15 seconds
    Future.delayed(const Duration(seconds: 15), stopScan);
  }

  void stopScan() {
    _scanSubscription?.cancel();
    _scanSubscription = null;
    if (_connectionState == BleConnectionState.scanning) {
      _connectionState = BleConnectionState.disconnected;
      _statusMessage = 'Scan stopped. ${_discoveredDevices.length} device(s) found.';
      notifyListeners();
    }
  }

  // =============================================================================
  // Connection
  // =============================================================================
  Future<void> connectToDevice(BleDeviceInfo device) async {
    stopScan();
    _connectionState = BleConnectionState.connecting;
    _statusMessage = 'Connecting to ${device.name}...';
    notifyListeners();

    _connectionSubscription = _ble
        .connectToDevice(
          id: device.id,
          servicesWithCharacteristicsToDiscover: {
            serviceUuid: [charUuid],
          },
          connectionTimeout: const Duration(seconds: 10),
        )
        .listen(
          (update) {
            if (update.connectionState == DeviceConnectionState.connected) {
              _connectedDeviceId = device.id;
              _connectionState = BleConnectionState.connected;
              _statusMessage = 'Connected to ${device.name}';
              notifyListeners();
              _subscribeToNotifications(device.id);
            } else if (update.connectionState ==
                DeviceConnectionState.disconnected) {
              _onDisconnected();
            }
          },
          onError: (e) {
            _statusMessage = 'Connection error: $e';
            _connectionState = BleConnectionState.disconnected;
            notifyListeners();
          },
        );
  }

  void _subscribeToNotifications(String deviceId) {
    final characteristic = QualifiedCharacteristic(
      serviceId: serviceUuid,
      characteristicId: charUuid,
      deviceId: deviceId,
    );

    _notifSubscription = _ble
        .subscribeToCharacteristic(characteristic)
        .listen(
          (data) => _handleIncomingData(Uint8List.fromList(data)),
          onError: (e) => debugPrint('[BLE] Notification error: $e'),
        );
  }

  void _handleIncomingData(Uint8List data) {
    // Data arrives as UTF-8 bytes — could be a single char or a word chunk
    final text = String.fromCharCodes(data);
    _charStreamController.add(text);
  }

  void _onDisconnected() {
    _notifSubscription?.cancel();
    _notifSubscription = null;
    _connectedDeviceId = null;
    _connectionState = BleConnectionState.disconnected;
    _statusMessage = 'Disconnected. Tap Scan to reconnect.';
    notifyListeners();
  }

  Future<void> disconnect() async {
    _connectionSubscription?.cancel();
    _connectionSubscription = null;
    _onDisconnected();
  }

  @override
  void dispose() {
    _scanSubscription?.cancel();
    _connectionSubscription?.cancel();
    _notifSubscription?.cancel();
    _charStreamController.close();
    super.dispose();
  }
}
