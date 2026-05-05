import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'ble_manager.dart';
import 'text_display.dart';
import 'settings.dart';

void main() {
  runApp(
    ChangeNotifierProvider(
      create: (_) => BleManager(),
      child: const SignSpeakApp(),
    ),
  );
}

class SignSpeakApp extends StatelessWidget {
  const SignSpeakApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'SignSpeak',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF1565C0),
          brightness: Brightness.light,
        ),
        useMaterial3: true,
      ),
      darkTheme: ThemeData(
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF1565C0),
          brightness: Brightness.dark,
        ),
        useMaterial3: true,
      ),
      home: const ScanScreen(),
    );
  }
}

// =============================================================================
// Scan Screen — discover and connect to SignSpeak device
// =============================================================================
class ScanScreen extends StatefulWidget {
  const ScanScreen({super.key});

  @override
  State<ScanScreen> createState() => _ScanScreenState();
}

class _ScanScreenState extends State<ScanScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<BleManager>().requestPermissions();
    });
  }

  @override
  Widget build(BuildContext context) {
    final ble = context.watch<BleManager>();

    return Scaffold(
      appBar: AppBar(
        title: const Text('SignSpeak'),
        actions: [
          IconButton(
            icon: const Icon(Icons.settings),
            onPressed: () => Navigator.push(
              context,
              MaterialPageRoute(builder: (_) => const SettingsScreen()),
            ),
          ),
        ],
      ),
      body: Column(
        children: [
          // Status bar
          Container(
            width: double.infinity,
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            color: ble.connectionState == BleConnectionState.connected
                ? Colors.green.shade100
                : Colors.grey.shade100,
            child: Text(
              ble.statusMessage,
              style: TextStyle(
                color: ble.connectionState == BleConnectionState.connected
                    ? Colors.green.shade800
                    : Colors.grey.shade700,
                fontWeight: FontWeight.w500,
              ),
            ),
          ),
          // Device list
          Expanded(
            child: ble.discoveredDevices.isEmpty
                ? Center(
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Icon(Icons.bluetooth_searching,
                            size: 64, color: Colors.grey.shade400),
                        const SizedBox(height: 16),
                        Text(
                          ble.isScanning
                              ? 'Scanning for SignSpeak devices...'
                              : 'No devices found. Tap Scan to search.',
                          style: Theme.of(context).textTheme.bodyLarge,
                          textAlign: TextAlign.center,
                        ),
                        if (ble.isScanning) ...[
                          const SizedBox(height: 16),
                          const CircularProgressIndicator(),
                        ],
                      ],
                    ),
                  )
                : ListView.builder(
                    itemCount: ble.discoveredDevices.length,
                    itemBuilder: (context, index) {
                      final device = ble.discoveredDevices[index];
                      return ListTile(
                        leading: const Icon(Icons.bluetooth),
                        title: Text(device.name.isEmpty ? 'Unknown Device' : device.name),
                        subtitle: Text(device.id),
                        trailing: ElevatedButton(
                          onPressed: () async {
                            await ble.connectToDevice(device);
                            if (ble.connectionState == BleConnectionState.connected && context.mounted) {
                              Navigator.pushReplacement(
                                context,
                                MaterialPageRoute(builder: (_) => const DisplayScreen()),
                              );
                            }
                          },
                          child: const Text('Connect'),
                        ),
                      );
                    },
                  ),
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: ble.isScanning ? ble.stopScan : ble.startScan,
        icon: Icon(ble.isScanning ? Icons.stop : Icons.search),
        label: Text(ble.isScanning ? 'Stop' : 'Scan'),
      ),
    );
  }
}
