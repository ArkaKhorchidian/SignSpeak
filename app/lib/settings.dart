import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'ble_manager.dart';
import 'text_display.dart';

// =============================================================================
// AppSettings — persistent app preferences (in-memory for now)
// =============================================================================
class AppSettings extends ChangeNotifier {
  double _fontSize = 48.0;
  double get fontSize => _fontSize;

  set fontSize(double value) {
    _fontSize = value.clamp(24.0, 96.0);
    notifyListeners();
  }
}

// =============================================================================
// SettingsScreen
// =============================================================================
class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider(
      create: (_) => AppSettings(),
      child: const _SettingsBody(),
    );
  }
}

class _SettingsBody extends StatelessWidget {
  const _SettingsBody();

  @override
  Widget build(BuildContext context) {
    final ble = context.watch<BleManager>();
    final settings = context.watch<AppSettings>();

    return Scaffold(
      appBar: AppBar(
        title: const Text('Settings'),
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // --- Font size ---
          const Text('Display Font Size', style: TextStyle(fontWeight: FontWeight.w600)),
          const SizedBox(height: 4),
          Row(
            children: [
              const Text('A', style: TextStyle(fontSize: 16)),
              Expanded(
                child: Slider(
                  value: settings.fontSize,
                  min: 24,
                  max: 96,
                  divisions: 9,
                  label: '${settings.fontSize.round()}pt',
                  onChanged: (v) => settings.fontSize = v,
                ),
              ),
              const Text('A', style: TextStyle(fontSize: 32)),
            ],
          ),
          const SizedBox(height: 8),
          // Font size preview
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              border: Border.all(color: Colors.grey.shade300),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Center(
              child: Text(
                'HELLO',
                style: TextStyle(
                  fontSize: settings.fontSize,
                  fontWeight: FontWeight.bold,
                  letterSpacing: 4,
                ),
              ),
            ),
          ),

          const Divider(height: 32),

          // --- Connection ---
          const Text('Connection', style: TextStyle(fontWeight: FontWeight.w600)),
          const SizedBox(height: 8),
          ListTile(
            contentPadding: EdgeInsets.zero,
            leading: Icon(
              ble.connectionState == BleConnectionState.connected
                  ? Icons.bluetooth_connected
                  : Icons.bluetooth_disabled,
              color: ble.connectionState == BleConnectionState.connected
                  ? Colors.blue
                  : Colors.grey,
            ),
            title: Text(ble.statusMessage),
            trailing: ble.connectionState == BleConnectionState.connected
                ? OutlinedButton(
                    onPressed: () async {
                      await ble.disconnect();
                      if (context.mounted) {
                        Navigator.of(context).popUntil((r) => r.isFirst);
                      }
                    },
                    child: const Text('Disconnect'),
                  )
                : ElevatedButton(
                    onPressed: () => Navigator.of(context).popUntil((r) => r.isFirst),
                    child: const Text('Scan'),
                  ),
          ),

          const Divider(height: 32),

          // --- About ---
          const Text('About', style: TextStyle(fontWeight: FontWeight.w600)),
          const SizedBox(height: 8),
          const ListTile(
            contentPadding: EdgeInsets.zero,
            title: Text('SignSpeak'),
            subtitle: Text(
              'Real-time ASL fingerspelling on ESP32S3\n'
              'Columbia University — Peter Sayegh & Arka Khorchidian',
            ),
          ),
          const ListTile(
            contentPadding: EdgeInsets.zero,
            title: Text('BLE Service UUID'),
            subtitle: Text('4fafc201-1fb5-459e-8fcc-c5c9c331914b'),
          ),
        ],
      ),
    );
  }
}
