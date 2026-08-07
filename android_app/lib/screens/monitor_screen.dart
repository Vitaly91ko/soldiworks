import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../services/ws_service.dart';

class MonitorScreen extends StatelessWidget {
  const MonitorScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Consumer<WsService>(
      builder: (_, ws, __) {
        final frame = ws.latestFrame;
        return Stack(
          children: [
            frame != null
                ? InteractiveViewer(
                    child: Image.memory(frame, fit: BoxFit.contain,
                        gaplessPlayback: true),
                  )
                : const Center(
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.computer_outlined, size: 80,
                            color: Colors.grey),
                        SizedBox(height: 16),
                        Text('Waiting for screen stream…',
                            style: TextStyle(color: Colors.grey)),
                      ],
                    ),
                  ),
            Positioned(
              bottom: 16,
              right: 16,
              child: FloatingActionButton.extended(
                onPressed: () => ws.stopTask(),
                icon: const Icon(Icons.stop),
                label: const Text('Stop'),
                backgroundColor: Colors.red,
                foregroundColor: Colors.white,
              ),
            ),
          ],
        );
      },
    );
  }
}
