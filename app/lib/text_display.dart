import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'ble_manager.dart';
import 'settings.dart';

// =============================================================================
// DisplayScreen — main recognition display
// =============================================================================
class DisplayScreen extends StatefulWidget {
  const DisplayScreen({super.key});

  @override
  State<DisplayScreen> createState() => _DisplayScreenState();
}

class _DisplayScreenState extends State<DisplayScreen> {
  final List<String> _wordHistory = [];
  String _currentWord = '';
  StreamSubscription<String>? _charSubscription;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final ble = context.read<BleManager>();
      _charSubscription = ble.characterStream.listen(_onCharReceived);
    });
  }

  @override
  void dispose() {
    _charSubscription?.cancel();
    super.dispose();
  }

  void _onCharReceived(String text) {
    setState(() {
      for (final codeUnit in text.codeUnits) {
        final ch = String.fromCharCode(codeUnit);
        if (ch == ' ') {
          // SPACE: commit current word to history
          if (_currentWord.isNotEmpty) {
            _wordHistory.insert(0, _currentWord.trim());
            if (_wordHistory.length > 50) _wordHistory.removeLast();
            _currentWord = '';
          }
        } else if (codeUnit == 8) {
          // DELETE (backspace)
          if (_currentWord.isNotEmpty) {
            _currentWord = _currentWord.substring(0, _currentWord.length - 1);
          }
        } else {
          // Regular letter
          _currentWord += ch.toUpperCase();
        }
      }
    });
  }

  void _clearHistory() {
    setState(() {
      _wordHistory.clear();
      _currentWord = '';
    });
  }

  @override
  Widget build(BuildContext context) {
    final ble = context.watch<BleManager>();
    final settings = context.watch<AppSettings>();

    return Scaffold(
      appBar: AppBar(
        title: const Text('SignSpeak'),
        actions: [
          // Connection indicator
          Padding(
            padding: const EdgeInsets.only(right: 8),
            child: Icon(
              ble.connectionState == BleConnectionState.connected
                  ? Icons.bluetooth_connected
                  : Icons.bluetooth_disabled,
              color: ble.connectionState == BleConnectionState.connected
                  ? Colors.blue
                  : Colors.grey,
            ),
          ),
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
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // --- Current word display ---
          Container(
            height: 160,
            margin: const EdgeInsets.all(16),
            padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
            decoration: BoxDecoration(
              color: Theme.of(context).colorScheme.primaryContainer,
              borderRadius: BorderRadius.circular(16),
              boxShadow: [
                BoxShadow(
                  color: Colors.black.withOpacity(0.1),
                  blurRadius: 8,
                  offset: const Offset(0, 2),
                ),
              ],
            ),
            child: Center(
              child: Text(
                _currentWord.isEmpty ? '...' : _currentWord,
                style: TextStyle(
                  fontSize: settings.fontSize,
                  fontWeight: FontWeight.bold,
                  color: Theme.of(context).colorScheme.onPrimaryContainer,
                  letterSpacing: 4,
                ),
                textAlign: TextAlign.center,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
              ),
            ),
          ),

          // --- Word history ---
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  'History',
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.w600,
                  ),
                ),
                TextButton.icon(
                  onPressed: _clearHistory,
                  icon: const Icon(Icons.clear_all, size: 18),
                  label: const Text('Clear'),
                ),
              ],
            ),
          ),
          Expanded(
            child: _wordHistory.isEmpty
                ? Center(
                    child: Text(
                      'Recognized words will appear here.',
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                        color: Colors.grey,
                      ),
                    ),
                  )
                : ListView.builder(
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    itemCount: _wordHistory.length,
                    itemBuilder: (context, index) {
                      return Card(
                        margin: const EdgeInsets.only(bottom: 6),
                        child: Padding(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 16, vertical: 10,
                          ),
                          child: Text(
                            _wordHistory[index],
                            style: TextStyle(
                              fontSize: settings.fontSize * 0.7,
                              letterSpacing: 2,
                            ),
                          ),
                        ),
                      );
                    },
                  ),
          ),

          // --- Connection status bar ---
          if (ble.connectionState != BleConnectionState.connected)
            Container(
              padding: const EdgeInsets.all(12),
              color: Colors.orange.shade100,
              child: Row(
                children: [
                  const Icon(Icons.warning_amber, color: Colors.orange),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      ble.statusMessage,
                      style: const TextStyle(color: Colors.orange),
                    ),
                  ),
                  TextButton(
                    onPressed: () => Navigator.pushReplacement(
                      context,
                      MaterialPageRoute(builder: (_) => const _ScanRedirect()),
                    ),
                    child: const Text('Reconnect'),
                  ),
                ],
              ),
            ),
        ],
      ),
    );
  }
}

// Simple redirect to scan screen
class _ScanRedirect extends StatelessWidget {
  const _ScanRedirect();
  @override
  Widget build(BuildContext context) {
    // Lazy import avoids circular dependency
    WidgetsBinding.instance.addPostFrameCallback((_) {
      Navigator.pushReplacementNamed(context, '/');
    });
    return const Scaffold(body: Center(child: CircularProgressIndicator()));
  }
}
